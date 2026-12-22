"""
SUB-ROTINA DE VISÃO COMPUTACIONAL & OCR MULTIPLATAFORMA: `ocr_lousa.py`
=======================================================================
Extrai texto, equações manuscritas/impressas e coordenadas espaciais (pins) de
fotos da lousa do professor (`.jpg`, `.png`, `.jpeg`, `.webp`, `.bmp`, `.tiff`, `.heic`).

Hardening Aplicado (IMP-002 / Pré-VM):
- Motor Padrão Universal: `RapidOCR` (PP-OCRv4 em ONNX Runtime CPU).
- `vision_ocr.swift` restrito exclusivamente ao macOS opcional com fallback para RapidOCR.
- Proteção P0-3 contra bombas de imagem: teto `MAX_IMAGE_PIXELS` (25 MP), validação real de
  cabeçalho (`Image.verify()`), redução automática para máx. 2200 px no maior lado e
  serialização com semáforo (`_OCR_SEMAFORO`) + lock de inicialização (`_OCR_INIT_LOCK`).
- Proteção P1-5 / P2-6: cota de disco em `lousas/` e gravação em disco SOMENTE após OCR válido
  (zero arquivos órfãos em caso de erro 400).
"""

import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from rotinas.banco_dados import obter_diretorio_dados
from rotinas.leitor_arquivos import limpar_texto_academico

BASE_DIR = Path(__file__).resolve().parent.parent
SWIFT_SRC = BASE_DIR / "rotinas" / "vision_ocr.swift"
BIN_DIR = BASE_DIR / "rotinas" / "bin"
VISION_BIN = BIN_DIR / "vision_ocr"

EXTENSOES_IMAGEM_PERMITIDAS = {"png", "jpg", "jpeg", "heic", "webp", "bmp", "tiff"}

MAX_UPLOAD_IMAGEM_BYTES = 18 * 1024 * 1024
MAX_IMAGE_PIXELS = int(os.environ.get("PRANCHETA_MAX_IMAGE_PIXELS", "25000000"))  # 25 MP
MAX_DIMENSAO_OCR = int(os.environ.get("PRANCHETA_MAX_OCR_DIM", "2200"))
MAX_DIMENSAO_DISCO = int(os.environ.get("PRANCHETA_MAX_DISCO_DIM", "1800"))
JPEG_QUALIDADE_DISCO = int(os.environ.get("PRANCHETA_JPEG_QUALITY", "80"))
MAX_LOUSAS_STORAGE_BYTES = int(os.environ.get("PRANCHETA_MAX_LOUSAS_MB", "500")) * 1024 * 1024
MIN_FREE_DISK_BYTES = 50 * 1024 * 1024  # 50 MB livres mínimos


def obter_limite_buffer_fotos() -> int:
    """Retorna o teto rotativo de fotos no buffer (`0` = ilimitado no PC local; ex.: `25` na VM)."""
    try:
        return max(0, int(os.environ.get("PRANCHETA_MAX_FOTOS_BUFFER", "0").strip() or "0"))
    except ValueError:
        return 0


def obter_status_buffer_fotos() -> Dict[str, Any]:
    """Calcula quantas fotos existem hoje em `lousas/`, o espaço ocupado e o teto do buffer."""
    lousas_dir = obter_diretorio_lousas()
    usadas = 0
    total_bytes = 0
    if lousas_dir.exists():
        for arq in lousas_dir.iterdir():
            if arq.is_file():
                usadas += 1
                try:
                    total_bytes += arq.stat().st_size
                except OSError:
                    pass
    limite = obter_limite_buffer_fotos()
    return {
        "ativo": limite > 0,
        "limite": limite,
        "usadas": usadas,
        "espaco_mb": round(total_bytes / (1024 * 1024), 2),
    }


def _otimizar_imagem_para_disco(bytes_originais: bytes, ext_original: str) -> Tuple[bytes, str]:
    """
    Compacta a foto da lousa para JPEG otimizado (máx 1800 px, qualidade 80%) antes de gravar,
    reduzindo fotos de ~4 MB do celular para ~250–400 KB na VM sem perder legibilidade.
    """
    try:
        from PIL import Image, ImageOps  # type: ignore

        Image.MAX_IMAGE_PIXELS = MAX_IMAGE_PIXELS
        with Image.open(io.BytesIO(bytes_originais)) as img:
            img = ImageOps.exif_transpose(img)
            if img.mode not in ("RGB", "L"):
                img = img.convert("RGB")
            elif img.mode == "L":
                img = img.convert("RGB")
            w, h = img.size
            maior = max(w, h)
            if maior > MAX_DIMENSAO_DISCO:
                escala = MAX_DIMENSAO_DISCO / float(maior)
                img = img.resize(
                    (max(1, int(w * escala)), max(1, int(h * escala))),
                    Image.Resampling.LANCZOS,
                )
            buf = io.BytesIO()
            img.save(buf, format="JPEG", quality=JPEG_QUALIDADE_DISCO, optimize=True)
            compactado = buf.getvalue()
            if compactado:
                return compactado, "jpg"
    except Exception:
        pass
    return bytes_originais, ext_original

_RAPID_OCR_INSTANCE: Optional[Any] = None
_OCR_INIT_LOCK = threading.Lock()
_OCR_SEMAFORO = threading.BoundedSemaphore(
    max(1, int(os.environ.get("PRANCHETA_OCR_CONCURRENCY", "1")))
)


def obter_diretorio_lousas() -> Path:
    """Retorna o diretório ativo de imagens de lousa (`<PRANCHETA_DADOS_DIR>/lousas`)."""
    return obter_diretorio_dados() / "lousas"


def eh_macos() -> bool:
    """Verifica se o sistema operacional atual é macOS."""
    return sys.platform == "darwin"


def garantir_binario_ocr() -> Path:
    """
    Compila o binário opcional Apple Vision SOMENTE em macOS quando `swiftc` existe.
    Nunca é chamado em Windows/Linux nem no fluxo padrão RapidOCR.
    """
    if not eh_macos():
        raise RuntimeError("vision_ocr.swift é restrito ao macOS (use RapidOCR padrão).")
    if not shutil.which("swiftc"):
        raise RuntimeError("Compilador swiftc não encontrado no macOS.")

    BIN_DIR.mkdir(parents=True, exist_ok=True)
    precisa_compilar = (
        not VISION_BIN.exists()
        or SWIFT_SRC.stat().st_mtime > VISION_BIN.stat().st_mtime
    )
    if precisa_compilar and SWIFT_SRC.exists():
        proc = subprocess.run(
            ["swiftc", "-O", str(SWIFT_SRC), "-o", str(VISION_BIN)],
            capture_output=True,
            text=True,
            timeout=60,
        )
        if proc.returncode != 0:
            raise RuntimeError(f"Falha ao compilar motor opcional Apple Vision: {proc.stderr}")
    return VISION_BIN


def normalizar_notacao_engenharia(texto: str) -> str:
    """Padroniza notações escritas à mão na lousa para símbolos técnicos legíveis."""
    substituicoes = [
        (r"\bkN\s*/\s*m3\b", "kN/m³"),
        (r"\bkN\s*/\s*m2\b", "kN/m²"),
        (r"\bkgf\s*/\s*cm2\b", "kgf/cm²"),
        (r"\bm3\s*/\s*s\b", "m³/s"),
        (r"\bsigma'\b", "σ'"),
        (r"\bsigma\b", "σ"),
        (r"\btau_r\b", "τ_r"),
        (r"\btau\b", "τ"),
        (r"\bphi'\b", "φ'"),
        (r"\bphi\b", "φ"),
        (r"\bgama_sat\b", "γ_sat"),
        (r"\bgama_w\b", "γ_w"),
        (r"\bgama\b", "γ"),
    ]
    out = texto
    for padrao, alvo in substituicoes:
        out = re.sub(padrao, alvo, out, flags=re.IGNORECASE)
    return limpar_texto_academico(out)


def _obter_rapidocr() -> Any:
    """Inicializa instância única do RapidOCR protegida por Lock (P2-7)."""
    global _RAPID_OCR_INSTANCE
    if _RAPID_OCR_INSTANCE is None:
        with _OCR_INIT_LOCK:
            if _RAPID_OCR_INSTANCE is None:
                from rapidocr_onnxruntime import RapidOCR  # type: ignore

                _RAPID_OCR_INSTANCE = RapidOCR()
    return _RAPID_OCR_INSTANCE


def _validar_e_preparar_imagem(conteudo_bytes: bytes) -> Tuple[Any, int, int]:
    """
    Valida cabeçalho real da imagem, barra imagens acima de `MAX_IMAGE_PIXELS` (P0-3)
    sem explodir RAM e redimensiona o maior lado para `MAX_DIMENSAO_OCR`.
    """
    from PIL import Image, ImageEnhance, ImageOps  # type: ignore

    Image.MAX_IMAGE_PIXELS = MAX_IMAGE_PIXELS

    # 1. Verifica integridade estrutural e dimensões antes de decodificar pixels
    try:
        with Image.open(io.BytesIO(conteudo_bytes)) as img_check:
            largura_orig, altura_orig = img_check.size
            if largura_orig <= 0 or altura_orig <= 0:
                raise ValueError("Dimensões de imagem inválidas.")
            total_pixels = largura_orig * altura_orig
            if total_pixels > MAX_IMAGE_PIXELS:
                mp = round(total_pixels / 1_000_000, 1)
                limite_mp = round(MAX_IMAGE_PIXELS / 1_000_000, 1)
                raise ValueError(
                    f"A imagem possui {mp} MP ({largura_orig}×{altura_orig}), acima do limite "
                    f"de segurança de {limite_mp} MP. Reduza a resolução antes de enviar."
                )
            img_check.verify()
    except Image.DecompressionBombError as bomb_err:
        raise ValueError(
            "Imagem rejeitada: resolução excede o limite de segurança de memória (25 MP)."
        ) from bomb_err
    except ValueError:
        raise
    except Exception as erro_cabecalho:
        raise ValueError(
            "Arquivo de imagem inválido ou corrompido. Envie uma foto válida em PNG, JPG ou WEBP."
        ) from erro_cabecalho

    # 2. Decodifica, corrige rotação EXIF de celular e reduz escala se necessário
    with Image.open(io.BytesIO(conteudo_bytes)) as img_aberta:
        img_corrigida = ImageOps.exif_transpose(img_aberta)
        img_rgb = img_corrigida.convert("RGB")
        if max(img_rgb.size) > MAX_DIMENSAO_OCR:
            resample = getattr(Image, "Resampling", Image).LANCZOS
            img_rgb.thumbnail((MAX_DIMENSAO_OCR, MAX_DIMENSAO_OCR), resample)

        largura, altura = img_rgb.size
        img_proc = ImageEnhance.Contrast(img_rgb).enhance(1.18)
        img_proc = ImageEnhance.Sharpness(img_proc).enhance(1.35)

        import numpy as np  # type: ignore

        arr = np.array(img_proc)

    return arr, largura, altura


def segmentar_quadros_multicolunas_ocr(
    linhas_brutas: List[Dict[str, Any]],
) -> Tuple[List[Dict[str, Any]], str, int]:
    """
    Segmentação horizontal determinística por vales de projeção X (BUG-16):
    - Constrói histograma de ocupação horizontal (100 bins de 1% da largura) das caixas OCR
      com `y >= 12%` (evitando que eventual faixa estreita no topo mascare a moldura vertical).
    - Detecta vales vazios nítidos (`hist[b] == 0` por `>= 3` bins contínuos em `x ∈ [15%, 85%]`)
      que separem colunas reais (`>= 2` linhas por coluna, distância `>= 16%` entre divisórias, até 4 quadros).
    - Quando `total_quadros == 1`, preserva ordenação original `(round(y / 3.0), x)` sem prefixos.
    - Quando `total_quadros >= 2`, ordena Quadro 1 (topo->base) -> Quadro 2 -> ... -> Quadro N
      sem misturar colunas horizontalmente e insere cabeçalhos `[Quadro 1]`, `[Quadro 2]`...
    """
    if not linhas_brutas:
        return [], "", 1

    # Garante x_min_pct / x_max_pct em todas as linhas (inclusive entradas sintéticas de teste)
    preparadas: List[Dict[str, Any]] = []
    for item in linhas_brutas:
        copia = dict(item)
        x_c = float(copia.get("x", 50.0))
        y_c = float(copia.get("y", 50.0))
        if "x_min_pct" not in copia or "x_max_pct" not in copia:
            meia = min(13.0, max(2.5, len(str(copia.get("texto") or "")) * 0.35))
            copia["x_min_pct"] = round(max(0.0, x_c - meia), 2)
            copia["x_max_pct"] = round(min(100.0, x_c + meia), 2)
        copia["x"] = round(x_c, 1)
        copia["y"] = round(y_c, 1)
        preparadas.append(copia)

    if len(preparadas) < 4:
        ordenadas_simples = sorted(preparadas, key=lambda l: (round(l["y"] / 3.0), l["x"]))
        return ordenadas_simples, "\n".join(l["texto"] for l in ordenadas_simples), 1

    hist = [0] * 100
    caixas_corpo = [l for l in preparadas if float(l["y"]) >= 12.0]
    fonte_base = caixas_corpo if len(caixas_corpo) >= 4 else preparadas
    # IMP-019: ignora caixas largas de cabeçalho (> 45% da largura) no histograma X,
    # preservando integralmente seu texto na saída final.
    caixas_estreitas = [
        l
        for l in fonte_base
        if (float(l["x_max_pct"]) - float(l["x_min_pct"])) <= 45.0
    ]
    if len(caixas_estreitas) < 4:
        caixas_estreitas = [
            l
            for l in preparadas
            if (float(l["x_max_pct"]) - float(l["x_min_pct"])) <= 45.0
        ]
    if len(caixas_estreitas) < 4:
        ordenadas_larga = sorted(preparadas, key=lambda l: (round(l["y"] / 3.0), l["x"]))
        return ordenadas_larga, "\n".join(l["texto"] for l in ordenadas_larga), 1

    for l in caixas_estreitas:
        b_ini = max(0, min(99, int(float(l["x_min_pct"]))))
        b_fim = max(b_ini, min(99, int(float(l["x_max_pct"]))))
        for b in range(b_ini, b_fim + 1):
            hist[b] += 1

    # Localiza vales contínuos em [15, 85] com ocupação <= 1 caixa (largura >= 3 bins),
    # priorizando vales puros de ocupação média 0 antes de ocupação <= 1.
    vales_candidatos: List[Tuple[float, int, float]] = []
    for teto_ocup in (0, 1):
        b = 15
        while b <= 85:
            if hist[b] <= teto_ocup:
                ini = b
                soma_ocup = 0
                while b <= 85 and hist[b] <= teto_ocup:
                    soma_ocup += hist[b]
                    b += 1
                fim = b - 1
                largura_vale = fim - ini + 1
                if largura_vale >= 3:
                    centro = (ini + fim + 1) / 2.0
                    ocup_media = round(soma_ocup / float(largura_vale), 4)
                    vales_candidatos.append((ocup_media, largura_vale, centro))
            else:
                b += 1

    # Prioriza ocupação média 0 antes de <= 1, depois maior largura e separação >= 16%
    vales_ordenados = sorted(vales_candidatos, key=lambda v: (0 if v[0] == 0.0 else 1, v[0], -v[1], v[2]))
    cortes_escolhidos: List[float] = []
    for _, _, centro in vales_ordenados:
        if all(abs(centro - c) >= 16.0 for c in cortes_escolhidos):
            cortes_escolhidos.append(centro)
        if len(cortes_escolhidos) == 3:
            break
    cortes_escolhidos.sort()

    # Valida que cada coluna resultante possua conteúdo real de coluna (>= 2 caixas estreitas)
    while cortes_escolhidos:
        limites = [0.0] + cortes_escolhidos + [100.1]
        contagens = [0] * (len(limites) - 1)
        for l in caixas_estreitas:
            xc = float(l["x"])
            for idx_col in range(len(contagens)):
                if limites[idx_col] <= xc < limites[idx_col + 1]:
                    contagens[idx_col] += 1
                    break
        if all(c >= 2 for c in contagens):
            break
        # Remove o corte que gerou a coluna mais vazia
        idx_menor = min(range(len(contagens)), key=lambda i: contagens[i])
        idx_remover = min(idx_menor, len(cortes_escolhidos) - 1)
        cortes_escolhidos.pop(idx_remover)

    if not cortes_escolhidos:
        ordenadas_unica = sorted(preparadas, key=lambda l: (round(l["y"] / 3.0), l["x"]))
        return ordenadas_unica, "\n".join(l["texto"] for l in ordenadas_unica), 1

    limites_finais = [0.0] + cortes_escolhidos + [100.1]
    num_quadros = len(limites_finais) - 1
    colunas: List[List[Dict[str, Any]]] = [[] for _ in range(num_quadros)]
    for l in preparadas:
        xc = float(l["x"])
        for idx_col in range(num_quadros):
            if limites_finais[idx_col] <= xc < limites_finais[idx_col + 1]:
                l["quadro"] = idx_col + 1
                colunas[idx_col].append(l)
                break

    linhas_ordenadas: List[Dict[str, Any]] = []
    blocos_quadros: List[str] = []
    for idx_col, col in enumerate(colunas, start=1):
        col.sort(key=lambda item: (round(item["y"] / 2.5), item["x"]))
        linhas_ordenadas.extend(col)
        texto_col = "\n".join(item["texto"] for item in col if str(item.get("texto") or "").strip())
        if texto_col:
            blocos_quadros.append(f"[Quadro {idx_col}]\n{texto_col}")

    return linhas_ordenadas, "\n\n".join(blocos_quadros), num_quadros


def _executar_rapidocr_bytes(conteudo_bytes: bytes) -> Dict[str, Any]:
    """Executa RapidOCR sobre os bytes validados em memória sob semáforo de concorrência."""
    arr, largura, altura = _validar_e_preparar_imagem(conteudo_bytes)
    motor_ocr = _obter_rapidocr()

    with _OCR_SEMAFORO:
        resultado, _ = motor_ocr(arr)

    if not resultado:
        return {
            "ok": False,
            "texto_completo": "",
            "confianca_media": 0.0,
            "total_linhas": 0,
            "total_quadros": 0,
            "motor": "RapidOCR (PP-OCRv4 ONNX)",
            "linhas": [],
            "erro": "Nenhum texto legível detectado na imagem.",
        }

    linhas_brutas = []
    larg_f = float(max(1, largura))
    alt_f = float(max(1, altura))
    for box, txt, score in resultado:
        txt_str = str(txt).strip()
        if not txt_str:
            continue
        xs = [float(p[0]) for p in box]
        ys = [float(p[1]) for p in box]
        mid_x = ((sum(xs) / 4.0) / larg_f) * 100.0
        mid_y = ((sum(ys) / 4.0) / alt_f) * 100.0
        linhas_brutas.append(
            {
                "texto": txt_str,
                "confianca": float(score),
                "x": round(mid_x, 1),
                "y": round(mid_y, 1),
                "x_min_pct": round((min(xs) / larg_f) * 100.0, 2),
                "x_max_pct": round((max(xs) / larg_f) * 100.0, 2),
            }
        )

    linhas_ordenadas, texto_completo, total_quadros = segmentar_quadros_multicolunas_ocr(linhas_brutas)
    media_conf = (
        round((sum(l["confianca"] for l in linhas_ordenadas) / len(linhas_ordenadas)) * 100.0, 1)
        if linhas_ordenadas
        else 0.0
    )

    return {
        "ok": True,
        "texto_completo": texto_completo,
        "confianca_media": media_conf,
        "total_linhas": len(linhas_ordenadas),
        "total_quadros": total_quadros,
        "motor": "RapidOCR (PP-OCRv4 ONNX + Realce Óptico)",
        "linhas": linhas_ordenadas,
        "erro": None,
    }


def _executar_apple_vision_opcional_mac(conteudo_bytes: bytes, ext: str) -> Optional[Dict[str, Any]]:
    """Executa o motor opcional Apple Vision apenas em macOS usando arquivo temporário limpo."""
    if not eh_macos():
        return None
    # Valida cabeçalho e teto de pixels antes de passar ao Vision
    _validar_e_preparar_imagem(conteudo_bytes)
    try:
        binario = garantir_binario_ocr()
        if not binario.exists():
            return None
        with tempfile.NamedTemporaryFile(suffix=f".{ext}", delete=True) as tmp:
            tmp.write(conteudo_bytes)
            tmp.flush()
            with _OCR_SEMAFORO:
                proc = subprocess.run(
                    [str(binario), tmp.name],
                    capture_output=True,
                    text=True,
                    timeout=25,
                )
        if proc.returncode != 0 or not proc.stdout.strip():
            return None
        dados = json.loads(proc.stdout.strip())
        if dados.get("ok") and dados.get("linhas"):
            return dados
        return None
    except ValueError:
        raise
    except Exception:
        return None


def _verificar_cota_disco_lousas(lousas_dir: Path, bytes_novos: int) -> None:
    """Garante espaço livre mínimo e cota máxima da pasta `dados/lousas/` (P1-5)."""
    lousas_dir.mkdir(parents=True, exist_ok=True)
    uso_disco = shutil.disk_usage(str(lousas_dir))
    if uso_disco.free < (bytes_novos + MIN_FREE_DISK_BYTES):
        raise ValueError("Espaço livre em disco insuficiente para armazenar nova foto de lousa.")

    ocupado = sum(f.stat().st_size for f in lousas_dir.iterdir() if f.is_file())
    if (ocupado + bytes_novos) > MAX_LOUSAS_STORAGE_BYTES:
        limite_mb = MAX_LOUSAS_STORAGE_BYTES // (1024 * 1024)
        raise ValueError(
            f"A biblioteca de fotos atingiu a cota de {limite_mb} MB. "
            "Exclua estudos antigos de lousa antes de enviar novas fotos."
        )


def _selecionar_pins_da_lousa(linhas: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Escolhe até 3 regiões-chave na foto da lousa para ancorar os Pins Visuais ① ② ③."""
    if not linhas:
        return []

    pins: List[Dict[str, Any]] = []
    usados = set()

    for idx, l in enumerate(linhas):
        if len(l["texto"]) >= 12:
            pins.append({"numero": 1, "rotulo": "Dados & Esquema", **l})
            usados.add(idx)
            break

    for idx, l in enumerate(linhas):
        if idx in usados:
            continue
        if "=" in l["texto"] or any(u in l["texto"].lower() for u in ("kpa", "mpa", "kn")):
            pins.append({"numero": 2, "rotulo": "Equação no Quadro", **l})
            usados.add(idx)
            break

    for idx in range(len(linhas) - 1, -1, -1):
        if idx in usados:
            continue
        l = linhas[idx]
        t_low = l["texto"].lower()
        if (
            any(k in t_low for k in ("prova", "p1", "atencao", "atenção", "cuidado", "nbr", "rompe"))
            or len(l["texto"]) >= 18
        ):
            pins.append({"numero": 3, "rotulo": "Destaque / P1", **l})
            usados.add(idx)
            break

    for i, p in enumerate(pins, start=1):
        p["numero"] = i
    return pins


def salvar_e_processar_foto_lousa(
    nome_original: str,
    conteudo_bytes: bytes,
    motor_preferido: Optional[str] = None,
) -> Dict[str, Any]:
    """
    SUB-ROTINA COMPLETA DE INGESTÃO DE LOUSA (Padrão: RapidOCR em todos os sistemas):
    1. Valida extensão, tamanho, integridade da imagem e teto de pixels (25 MP) em memória.
    2. Executa OCR (RapidOCR padrão universal; Apple Vision só opcional no Mac com fallback).
    3. Somente APÓS sucesso no OCR e cota verificada, persiste a foto em `<DADOS>/lousas/`.
    """
    ext = nome_original.lower().rsplit(".", 1)[-1] if "." in nome_original else "png"
    if ext not in EXTENSOES_IMAGEM_PERMITIDAS:
        raise ValueError(
            f"Formato de imagem '.{ext}' não suportado. Envie PNG, JPG, JPEG ou WEBP."
        )

    if len(conteudo_bytes) > MAX_UPLOAD_IMAGEM_BYTES:
        raise ValueError("A foto enviada excede o limite de 18 MB.")

    bytes_finais = conteudo_bytes
    ext_final = ext

    # Conversão opcional de HEIC em memória/tempfile restrita ao macOS (zero órfãos em lousas/)
    if ext == "heic" and eh_macos() and shutil.which("sips"):
        with tempfile.TemporaryDirectory() as tmpdir:
            in_heic = Path(tmpdir) / "in.heic"
            out_png = Path(tmpdir) / "out.png"
            in_heic.write_bytes(conteudo_bytes)
            proc_sips = subprocess.run(
                ["sips", "-s", "format", "png", str(in_heic), "--out", str(out_png)],
                capture_output=True,
                timeout=15,
            )
            if proc_sips.returncode == 0 and out_png.exists():
                bytes_finais = out_png.read_bytes()
                ext_final = "png"

    escolha_motor = (
        motor_preferido or os.environ.get("PRANCHETA_OCR_ENGINE", "rapidocr")
    ).strip().lower()

    dados_ocr: Optional[Dict[str, Any]] = None
    if escolha_motor == "apple_vision" and eh_macos():
        dados_ocr = _executar_apple_vision_opcional_mac(bytes_finais, ext_final)

    if not dados_ocr:
        dados_ocr = _executar_rapidocr_bytes(bytes_finais)

    if not dados_ocr.get("ok"):
        raise ValueError(dados_ocr.get("erro") or "Falha no reconhecimento óptico da lousa.")

    texto_normalizado = normalizar_notacao_engenharia(dados_ocr.get("texto_completo", ""))
    if len(texto_normalizado) < 20:
        raise ValueError(
            "O OCR encontrou pouco texto legível nesta imagem. Tente uma foto mais nítida ou iluminada da lousa."
        )

    # Só grava no disco DEPOIS que o OCR teve sucesso completo (zero arquivos órfãos!)
    # Compacta em JPEG otimizado (máx 1800 px) para economizar disco e banda na VM
    bytes_disco, ext_disco = _otimizar_imagem_para_disco(bytes_finais, ext_final)
    lousas_dir = obter_diretorio_lousas()
    _verificar_cota_disco_lousas(lousas_dir, len(bytes_disco))

    slug_limpo = re.sub(r"[^a-zA-Z0-9_-]", "_", Path(nome_original).stem)[:36] or "lousa"
    nome_salvo = f"{slug_limpo}_{uuid.uuid4().hex[:8]}.{ext_disco}"
    caminho_salvo = lousas_dir / nome_salvo
    caminho_salvo.write_bytes(bytes_disco)

    linhas = dados_ocr.get("linhas", [])
    for l in linhas:
        l["texto"] = normalizar_notacao_engenharia(l.get("texto", ""))

    pins = _selecionar_pins_da_lousa(linhas)

    return {
        "texto": texto_normalizado,
        "confianca_media": float(dados_ocr.get("confianca_media", 0.0)),
        "total_linhas": int(dados_ocr.get("total_linhas", len(linhas))),
        "total_quadros": int(dados_ocr.get("total_quadros", 1) or 1),
        "motor": str(dados_ocr.get("motor", "RapidOCR (PP-OCRv4 ONNX)")),
        "arquivo_salvo": nome_salvo,
        "url_imagem": f"/lousas/{nome_salvo}",
        "pins": pins,
    }
