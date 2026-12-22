"""
SUB-ROTINA DE ENTRADA DE DADOS (I/O): `leitor_arquivos.py`
==========================================================
Responsável exclusivamente por receber bytes brutos de um arquivo `.pdf` ou `.txt`
e devolver texto limpo, estruturado e pronto para a sub-rotina de análise.

Na programação clássica, separar a leitura física do arquivo (I/O) da regra de
negócio evita acoplamento: se amanhã quisermos ler `.docx`, alteramos só esta rotina!
"""

import io
import os
import re
import unicodedata
import zlib
from pathlib import Path
from typing import Dict

MAX_PAGINAS_PDF = int(os.environ.get("PRANCHETA_MAX_PDF_PAGES", "120"))

_MAPA_CJK_OCR_ENGENHARIA = (
    ("中'", "φ'"),
    ("中’", "φ'"),
    ("中＇", "φ'"),
    ("个", "↑"),
    ("米", "*"),
    ("一", "—"),
    ("＇", "'"),
    ("△", "Δ"),
    ("（", "("),
    ("）", ")"),
    ("＝", "="),
    ("＋", "+"),
    ("－", "-"),
    ("：", ":"),
    ("；", ";"),
)

_CABECALHOS_GENERICOS_IGNORADOS = {
    "prisma",
    "prancheta civil",
    "caderno de estudo",
    "caderno de estudo ativo",
    "engenharia civil",
    "resumo",
    "apostila",
    "aula",
    "lista",
    "quadro",
    "quadro 1",
    "quadro 2",
    "quadro 3",
    "quadro 4",
    "universidade",
    "faculdade",
}

_STEM_ARQUIVO_GENERICO_RE = re.compile(
    r"^(?:img|dsc|pxl|photo|foto|image|imagem|whatsapp[\s_-]*image|screenshot|captura|scan|doc|documento|arquivo|temp|novo|prisma|estudo|sem[\s_-]*titulo)[\W_\-\d]*$",
    re.IGNORECASE,
)


def sanitizar_artefatos_cjk_ocr(texto: str) -> str:
    """
    Normaliza ideogramas CJK e pontuações fullwidth frequentemente alucinados pelo
    PP-OCRv4 em fotos de lousa manuscrita e remove ideogramas CJK residuais (`\\u4e00-\\u9fff`).
    """
    if not texto:
        return ""
    out = str(texto)
    for orig, dest in _MAPA_CJK_OCR_ENGENHARIA:
        out = out.replace(orig, dest)
    out = re.sub(r"[\u4e00-\u9fff]+", " ", out)
    return out


def _linha_serve_como_titulo(linha: str) -> bool:
    limpa = re.sub(r"^\[Quadro\s*\d+\]\s*", "", str(linha or "").strip(), flags=re.IGNORECASE).strip(" -–—|:•*#")
    if len(limpa) < 5:
        return False
    sem_acentos = "".join(
        ch for ch in unicodedata.normalize("NFKD", limpa) if not unicodedata.combining(ch)
    ).lower()
    if sem_acentos in _CABECALHOS_GENERICOS_IGNORADOS:
        return False
    if sem_acentos.startswith("prancheta civil") or sem_acentos.startswith("disciplina:"):
        return False
    if re.match(r"^(?:p[aá]g(?:ina)?\.?\s*\d+|\d+[\W\d]*)$", limpa, flags=re.IGNORECASE):
        return False
    letras = re.findall(r"[A-Za-zÀ-ÖØ-öø-ÿ]", limpa)
    if len(letras) < 4:
        return False
    return True


def inferir_titulo_automatico_material(
    texto: str,
    arquivo_nome: str = "",
    tipo_fonte: str = "pdf_txt",
    disciplina_nome: str = "Engenharia Civil",
) -> str:
    """
    Infere um título limpo e semântico quando o estudante não preenche o campo Título:
    - Em fotos de lousa (`tipo_fonte == 'lousa'`), prioriza a 1ª linha útil do cabeçalho do Quadro 1.
    - Em PDF/TXT, combina o nome real do arquivo (quando descritivo) ou a 1ª linha útil do texto,
      ignorando cabeçalhos genéricos curtos como `'PRISMA'` ou nomes de câmera (`IMG_1234.jpg`).
    - Nunca retorna string vazia.
    """
    disc_limpa = str(disciplina_nome or "Engenharia Civil").strip() or "Engenharia Civil"
    linhas_candidatas = []
    for bruta in str(texto or "").splitlines():
        cand = re.sub(r"^\[Quadro\s*\d+\]\s*", "", bruta.strip(), flags=re.IGNORECASE).strip(" -–—|:•*#")
        if not _linha_serve_como_titulo(cand):
            continue
        linhas_candidatas.append(cand)

    primeira_util = ""
    if linhas_candidatas:
        # Prefere linha de cabeçalho conceitual (sem excesso de operadores '=' ou aviso administrativo)
        conceituais = [
            l
            for l in linhas_candidatas[:6]
            if "=" not in l and not re.match(r"^(?:aviso|atencao|atenção|entrega|monitoria)\b", l, flags=re.IGNORECASE)
        ]
        escolhida = conceituais[0] if conceituais else linhas_candidatas[0]
        if len(escolhida) > 68:
            escolhida = escolhida[:65].rsplit(" ", 1)[0].strip() + "..."
        primeira_util = escolhida

    stem_limpo = ""
    if arquivo_nome:
        stem_raw = Path(str(arquivo_nome)).stem
        if not _STEM_ARQUIVO_GENERICO_RE.match(stem_raw.strip()):
            candidato_arq = re.sub(r"[_\-]+", " ", stem_raw).strip()
            candidato_arq = re.sub(r"\s{2,}", " ", candidato_arq)
            if _linha_serve_como_titulo(candidato_arq):
                stem_limpo = candidato_arq.title() if candidato_arq.islower() or candidato_arq.isupper() else candidato_arq
                if len(stem_limpo) > 68:
                    stem_limpo = stem_limpo[:65].rsplit(" ", 1)[0].strip()

    if tipo_fonte == "lousa":
        if primeira_util:
            return primeira_util
        if stem_limpo:
            return f"Lousa — {stem_limpo}"
        return f"Lousa de {disc_limpa}"

    if stem_limpo:
        return stem_limpo
    if primeira_util:
        return primeira_util
    return f"Estudo de {disc_limpa}"


def limpar_texto_academico(texto: str) -> str:
    """
    Higieniza ruídos comuns de apostilas e PDFs acadêmicos:
    - Remove hifenização quebrada no fim de linha (ex: 'dimen-\\nsionamento')
    - Normaliza quebras de linha e espaços duplicados preservando parágrafos.
    """
    if not texto:
        return ""

    # Corrige quebras Windows/Mac antigas e artefatos CJK do OCR
    texto = texto.replace("\r\n", "\n").replace("\r", "\n")
    texto = sanitizar_artefatos_cjk_ocr(texto)

    # Junta palavras separadas por hífen na quebra de linha do PDF
    texto = re.sub(r"([a-zA-ZáéíóúâêôãõçÁÉÍÓÚÂÊÔÃÕÇ])-\n([a-zA-Záéíóúâêôãõç])", r"\1\2", texto)

    # Remove caracteres nulos ou de controle invisíveis
    texto = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", " ", texto)

    # Limpa espaços múltiplos na mesma linha
    linhas = [re.sub(r"[ \t]+", " ", linha).strip() for linha in texto.split("\n")]

    # Reconstrói preservando separação de parágrafos
    texto_limpo = "\n".join(linhas)
    texto_limpo = re.sub(r"\n{3,}", "\n\n", texto_limpo)
    return texto_limpo.strip()


def _extrair_pdf_fallback_nativo(conteudo_bytes: bytes) -> str:
    """
    Fallback defensivo em Python puro (usando `zlib`) caso o usuário execute o
    programa fora do ambiente virtual sem a biblioteca `pypdf`.
    """
    blocos_texto = []

    # Varre streams comprimidos (FlateDecode) e descomprimidos no PDF
    padrao_stream = re.compile(rb"stream[\r\n]+(.*?)[\r\n]+endstream", re.DOTALL)
    fontes_dados = [conteudo_bytes]

    for match in padrao_stream.finditer(conteudo_bytes):
        bruto = match.group(1)
        try:
            descomprimido = zlib.decompress(bruto)
            fontes_dados.append(descomprimido)
        except Exception:
            continue

    for dados in fontes_dados:
        # Operadores PDF de texto entre parênteses: (texto) Tj ou [(texto)] TJ
        for m in re.finditer(rb"\(([^()\\]*(?:\\.[^()\\]*)*)\)\s*Tj", dados):
            trecho = m.group(1).replace(rb"\(", b"(").replace(rb"\)", b")")
            blocos_texto.append(trecho.decode("latin-1", errors="ignore"))

        for m in re.finditer(rb"\[(.*?)\]\s*TJ", dados, re.DOTALL):
            interno = m.group(1)
            partes = re.findall(rb"\(([^()\\]*(?:\\.[^()\\]*)*)\)", interno)
            if partes:
                linha = "".join(
                    p.replace(rb"\(", b"(").replace(rb"\)", b")").decode("latin-1", errors="ignore")
                    for p in partes
                )
                blocos_texto.append(linha)

    return "\n".join(blocos_texto)


def extrair_texto_arquivo(nome_arquivo: str, conteudo_bytes: bytes) -> Dict[str, object]:
    """
    FUNÇÃO DE LEITURA DE ARQUIVO:
    Entrada: nome do arquivo (`.pdf` ou `.txt`) e seus bytes.
    Saída: dicionário com `texto`, `paginas` e `metodo`.
    """
    extensao = nome_arquivo.lower().rsplit(".", 1)[-1] if "." in nome_arquivo else "txt"

    if extensao in ("txt", "md", "csv"):
        try:
            texto_bruto = conteudo_bytes.decode("utf-8")
        except UnicodeDecodeError:
            texto_bruto = conteudo_bytes.decode("latin-1", errors="replace")

        texto = limpar_texto_academico(texto_bruto)
        return {
            "texto": texto,
            "paginas": 1,
            "metodo": "Leitura Direta TXT",
        }

    if extensao == "pdf":
        # Caminho principal: biblioteca pypdf
        try:
            from pypdf import PdfReader  # type: ignore

            leitor = PdfReader(io.BytesIO(conteudo_bytes))
            if len(leitor.pages) > MAX_PAGINAS_PDF:
                raise ValueError(
                    f"O PDF possui {len(leitor.pages)} páginas (limite de segurança: {MAX_PAGINAS_PDF} páginas). "
                    "Divida o capítulo ou cole a seção desejada."
                )
            paginas_extraidas = []
            for pagina in leitor.pages:
                txt_pag = pagina.extract_text() or ""
                if txt_pag.strip():
                    paginas_extraidas.append(txt_pag)

            texto = limpar_texto_academico("\n\n".join(paginas_extraidas))
            if texto:
                return {
                    "texto": texto,
                    "paginas": len(leitor.pages),
                    "metodo": f"Extrator PDF (pypdf - {len(leitor.pages)} pág.)",
                }
        except ImportError:
            pass
        except ValueError:
            raise
        except Exception as erro_pdf:
            # Tenta fallback antes de desistir
            texto_fb = limpar_texto_academico(_extrair_pdf_fallback_nativo(conteudo_bytes))
            if texto_fb:
                return {
                    "texto": texto_fb,
                    "paginas": 1,
                    "metodo": "Extrator PDF Nativo (Fallback)",
                }
            raise ValueError(f"Não foi possível ler o arquivo PDF: {erro_pdf}") from erro_pdf

        # Fallback caso pypdf não esteja ativo ou tenha retornado vazio
        texto_fallback = limpar_texto_academico(_extrair_pdf_fallback_nativo(conteudo_bytes))
        if not texto_fallback:
            raise ValueError(
                "O PDF enviado parece ser digitalizado como imagem (sem camada de texto selecionável). "
                "Experimente um PDF com texto ou cole o trecho diretamente."
            )
        return {
            "texto": texto_fallback,
            "paginas": 1,
            "metodo": "Extrator PDF Nativo",
        }

    raise ValueError(f"Formato '.{extensao}' não suportado. Envie um arquivo .pdf ou .txt.")
