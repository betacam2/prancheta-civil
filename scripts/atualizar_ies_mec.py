#!/usr/bin/env python3
"""
ATUALIZADOR SEMESTRAL DE IES MEC/INEP (`IMP-015b`): `scripts/atualizar_ies_mec.py`
==================================================================================
Licença: Modelo B — 100% Não-Comercial (PolyForm-Noncommercial-1.0.0 + CC-BY-NC-ND-4.0).

CLI standalone em stdlib pura (NUNCA importada por `app.py`) para sincronizar
semestralmente (`15/jan` e `15/jul`) o cache local `ies_brasil_cache.json` dentro
de `PRANCHETA_DADOS_DIR` a partir de CSV/JSON de Dados Abertos do MEC/INEP.

Exemplos:
    .venv/bin/python scripts/atualizar_ies_mec.py --from-file /caminho/cursos_mec.csv
    .venv/bin/python scripts/atualizar_ies_mec.py --url https://dadosabertos.mec.gov.br/...
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import os
import ssl
import sys
import tempfile
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from rotinas.catalogos.ies_brasil import (  # noqa: E402
    UFS_BRASIL,
    validar_registro_ies,
)

MAPA_CATEGORIA_MEC = {
    "1": "Pública Federal",
    "2": "Pública Estadual",
    "3": "Pública Municipal",
    "4": "Privada",
    "5": "Privada",
    "7": "Pública Municipal",
}


def _normalizar_categoria(bruto: str) -> str:
    val = str(bruto or "").strip()
    if val in MAPA_CATEGORIA_MEC:
        return MAPA_CATEGORIA_MEC[val]
    low = val.lower()
    if "federal" in low:
        return "Pública Federal"
    if "estadual" in low:
        return "Pública Estadual"
    if "municipal" in low:
        return "Pública Municipal"
    return "Privada"


def _obter_campo(row: Dict[str, Any], chaves: Tuple[str, ...]) -> str:
    mapa_upper = {str(k or "").strip().upper().lstrip("\ufeff"): v for k, v in row.items()}
    for ch in chaves:
        if ch in mapa_upper and mapa_upper[ch] is not None:
            return str(mapa_upper[ch]).strip()
    return ""


def extrair_ies_de_csv(conteudo_bytes: bytes) -> List[Dict[str, Any]]:
    """Filtra cursos de Engenharia Civil em CSV de Dados Abertos MEC/INEP e agrega unidades por IES."""
    try:
        texto = conteudo_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        texto = conteudo_bytes.decode("latin-1")

    amostra = texto[:4096]
    delimitador = ";" if amostra.count(";") >= amostra.count(",") else ","
    leitor = csv.DictReader(io.StringIO(texto), delimiter=delimitador)

    agregado: Dict[Tuple[str, str], Dict[str, Any]] = {}
    for row in leitor:
        curso = _obter_campo(row, ("NO_CURSO", "NOME_CURSO", "CURSO", "DENOMINACAO_CURSO"))
        if "engenharia civil" not in curso.lower():
            continue

        nome_ies = _obter_campo(row, ("NO_IES", "NOME_IES", "INSTITUICAO", "NOME"))
        sigla_ies = _obter_campo(row, ("SG_IES", "SIGLA_IES", "SIGLA"))
        uf = _obter_campo(row, ("SG_UF_IES", "SG_UF_CURSO", "SG_UF", "UF")).upper()
        cat_raw = _obter_campo(
            row,
            ("TP_CATEGORIA_ADMINISTRATIVA", "DS_CATEGORIA_ADMINISTRATIVA", "CATEGORIA"),
        )
        unidade = _obter_campo(
            row,
            ("NO_MUNICIPIO_CURSO", "NO_MUNICIPIO_IES", "NO_MUNICIPIO", "MUNICIPIO", "UNIDADE", "CAMPUS"),
        )

        if not sigla_ies and nome_ies:
            palavras = [p for p in nome_ies.split() if len(p) > 2]
            sigla_ies = "".join(p[0].upper() for p in palavras[:6]) or nome_ies[:12].upper()
        if uf not in UFS_BRASIL or not nome_ies:
            continue

        chave = (uf, sigla_ies.upper())
        if chave not in agregado:
            agregado[chave] = {
                "sigla": sigla_ies,
                "nome": nome_ies,
                "uf": uf,
                "categoria": _normalizar_categoria(cat_raw),
                "unidades": [],
            }
        unid_limpa = unidade or uf
        if unid_limpa.lower() not in {u.lower() for u in agregado[chave]["unidades"]}:
            agregado[chave]["unidades"].append(unid_limpa)

    validados: List[Dict[str, Any]] = []
    for item in agregado.values():
        v = validar_registro_ies(item)
        if v:
            validados.append(v)
    return sorted(validados, key=lambda x: (x["uf"], x["sigla"].upper()))


def extrair_ies_de_json(conteudo_bytes: bytes) -> List[Dict[str, Any]]:
    """Valida e normaliza payload JSON de IES de Engenharia Civil."""
    bruto = json.loads(conteudo_bytes.decode("utf-8-sig"))
    lista = bruto.get("ies") if isinstance(bruto, dict) else bruto
    if not isinstance(lista, list):
        raise ValueError("O arquivo JSON deve conter uma lista de IES ou chave 'ies'.")

    validados: List[Dict[str, Any]] = []
    for item in lista:
        if isinstance(item, dict) and "curso" in item:
            if "engenharia civil" not in str(item.get("curso") or "").lower():
                continue
        v = validar_registro_ies(item)
        if v:
            validados.append(v)
    return sorted(validados, key=lambda x: (x["uf"], x["sigla"].upper()))


def carregar_fonte_bruta(
    from_file: Optional[str] = None,
    url: Optional[str] = None,
    timeout: int = 20,
) -> Tuple[bytes, str]:
    if from_file:
        arq = Path(from_file).resolve()
        if not arq.is_file():
            raise FileNotFoundError(f"Arquivo de origem não encontrado: {arq}")
        return arq.read_bytes(), arq.suffix.lower()

    url_efetiva = (url or os.environ.get("PRANCHETA_MEC_IES_URL", "")).strip()
    if not url_efetiva:
        raise ValueError("Informe --from-file <ARQUIVO> ou --url <HTTPS_URL> (ou PRANCHETA_MEC_IES_URL).")

    parsed = urllib.parse.urlparse(url_efetiva)
    if parsed.scheme.lower() != "https":
        raise ValueError("Apenas URLs HTTPS oficiais são permitidas para atualização remota.")

    ctx = ssl.create_default_context()
    req = urllib.request.Request(
        url_efetiva,
        headers={"User-Agent": "PranchetaCivil-IESSync/3.0"},
    )
    with urllib.request.urlopen(req, timeout=max(3, int(timeout)), context=ctx) as resp:
        dados = resp.read(25 * 1024 * 1024)
        ctype = (resp.headers.get("Content-Type") or "").lower()
    ext = ".json" if ("json" in ctype or parsed.path.lower().endswith(".json")) else ".csv"
    return dados, ext


def atualizar_cache_ies(
    from_file: Optional[str] = None,
    url: Optional[str] = None,
    dados_dir: Optional[Path] = None,
    timeout: int = 20,
) -> Dict[str, Any]:
    """Processa a fonte MEC/INEP, valida o schema e grava atomicamente `ies_brasil_cache.json`."""
    bruto, ext = carregar_fonte_bruta(from_file=from_file, url=url, timeout=timeout)
    if ext == ".json" or bruto.lstrip().startswith((b"{", b"[")):
        registros = extrair_ies_de_json(bruto)
    else:
        registros = extrair_ies_de_csv(bruto)

    if not registros:
        raise ValueError("Nenhuma IES válida de Engenharia Civil encontrada na fonte informada.")

    dir_alvo = (
        Path(dados_dir).resolve()
        if dados_dir
        else Path(os.environ.get("PRANCHETA_DADOS_DIR", "").strip() or (BASE_DIR / "dados")).resolve()
    )
    dir_alvo.mkdir(parents=True, exist_ok=True)
    destino = dir_alvo / "ies_brasil_cache.json"

    pacote = {
        "schema": "prancheta.ies_brasil.v1",
        "atualizado_em": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "total_ies": len(registros),
        "ies": registros,
    }

    fd, tmp_nome = tempfile.mkstemp(prefix=".ies_cache_", suffix=".tmp", dir=str(dir_alvo))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(pacote, fh, ensure_ascii=False, indent=2)
            fh.write("\n")
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_nome, str(destino))
    except Exception:
        try:
            os.unlink(tmp_nome)
        except OSError:
            pass
        raise

    return {
        "ok": True,
        "arquivo": str(destino),
        "total_ies": len(registros),
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Atualiza atomicamente o cache local de IES de Engenharia Civil (MEC/INEP)."
    )
    parser.add_argument("--from-file", help="Caminho para CSV ou JSON local do MEC/INEP.")
    parser.add_argument("--url", help="URL HTTPS de Dados Abertos MEC/INEP.")
    parser.add_argument("--dados-dir", help="Diretório de dados (padrão: PRANCHETA_DADOS_DIR ou ./dados).")
    parser.add_argument("--timeout", type=int, default=20, help="Timeout HTTP em segundos (padrão: 20).")
    parser.add_argument(
        "--skip-if-unconfigured",
        action="store_true",
        help="Encerra com código 0 sem erro caso nem --from-file, --url ou PRANCHETA_MEC_IES_URL estejam definidos.",
    )
    args = parser.parse_args(argv)

    if (
        args.skip_if_unconfigured
        and not args.from_file
        and not args.url
        and not os.environ.get("PRANCHETA_MEC_IES_URL", "").strip()
    ):
        print("[SKIP] PRANCHETA_MEC_IES_URL não configurada; mantendo catálogo base offline das 27 UFs.")
        return 0

    res = atualizar_cache_ies(
        from_file=args.from_file,
        url=args.url,
        dados_dir=Path(args.dados_dir) if args.dados_dir else None,
        timeout=args.timeout,
    )
    print(f"[OK] Cache IES atualizado: {res['arquivo']} ({res['total_ies']} instituições)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
