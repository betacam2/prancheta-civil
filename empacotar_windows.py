"""
EMPACOTADOR LIMPO MULTIPLATAFORMA (WINDOWS 10 / 11, MACOS & LINUX): `empacotar_windows.py`
==========================================================================================
Gera pacotes `.zip` limpos prontos para execução local standalone em Windows 10 / 11
(padrão) ou macOS / Linux (`--macos-linux`), incluindo o pacote jurídico Modelo B
(`LICENSE`, `THIRD_PARTY_NOTICES.md`, `PRIVACY.md`), `MANUAL_INSTALACAO.pdf`,
inicializadores locais e `COMMIT.txt` para rastreabilidade exata de hash,
excluindo banco SQLite, fotos de lousa salvas, `.venv`, fontes Swift de dev
e artefatos internos de governança.

Uso:
    Windows 10 / 11: .venv\\Scripts\\python.exe empacotar_windows.py
    macOS / Linux:   .venv/bin/python empacotar_windows.py --macos-linux
"""

from __future__ import annotations

import argparse
import subprocess
import time
import zipfile
from pathlib import Path
from typing import Optional

BASE_DIR = Path(__file__).resolve().parent
DIST_DIR = BASE_DIR / "dist"
ZIP_DESTINO_PADRAO = DIST_DIR / "prancheta-civil-windows11-imp002.zip"
ZIP_DESTINO_MACOS_LINUX = DIST_DIR / "prancheta-civil-macos-linux.zip"

PASTAS_EXCLUIDAS = {
    ".git",
    ".githooks",
    ".sdd",
    "_sdd",
    "scripts",
    ".venv",
    "__pycache__",
    "dist",
    "bin",       # exclui rotinas/bin/
    "lousas",    # exclui dados/lousas/
    "dados",     # banco e fotos são criados limpos no destino
    "deploy",    # templates systemd de servidor não vão no pacote desktop do aluno
}

ARQUIVOS_EXCLUIDOS_EXATOS = {
    "AGENTS.md",
    "mockup.html",
    "vision_ocr.swift",
    "gerar_lousa_png.swift",
    "test_governanca_sdd.py",
}

ARQUIVOS_EXCLUIDOS_PREFIXOS = (
    ".DS_Store",
    ".env",
    "ACESSO_",
    "estudos_civil.db",
)

EXTENSOES_EXECUTAVEIS_POSIX = (".command", ".sh")


def _obter_hash_git() -> str:
    try:
        proc = subprocess.run(
            ["git", "-C", str(BASE_DIR), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            return proc.stdout.strip()
    except Exception:
        pass
    return "sem-hash-git"


def deve_excluir(caminho_rel: Path, modo_macos_linux: bool = False) -> bool:
    partes = set(caminho_rel.parts)
    if partes.intersection(PASTAS_EXCLUIDAS):
        return True
    nome = caminho_rel.name
    if nome in ARQUIVOS_EXCLUIDOS_EXATOS:
        return True
    if modo_macos_linux and nome in {"iniciar_windows.bat", "iniciar_windows.ps1"}:
        return True
    if nome.endswith((".pyc", ".pyo", ".swift")):
        return True
    for pref in ARQUIVOS_EXCLUIDOS_PREFIXOS:
        if nome == pref or nome.startswith(pref):
            return True
    return False


def _gravar_item_zip_preservando_exec(zf: zipfile.ZipFile, item: Path, arcname: str) -> None:
    st = item.stat()
    dt = time.localtime(st.st_mtime)[:6]
    zinfo = zipfile.ZipInfo(filename=arcname, date_time=dt)
    zinfo.compress_type = zipfile.ZIP_DEFLATED
    if item.name.endswith(EXTENSOES_EXECUTAVEIS_POSIX):
        zinfo.create_system = 3  # Unix
        zinfo.external_attr = 0o100755 << 16
    else:
        zinfo.create_system = 3
        zinfo.external_attr = 0o100644 << 16
    zf.writestr(zinfo, item.read_bytes())


def gerar_pacote_limpo(
    destino_zip: Optional[Path] = None,
    modo_macos_linux: bool = False,
) -> Path:
    padrao = ZIP_DESTINO_MACOS_LINUX if modo_macos_linux else ZIP_DESTINO_PADRAO
    alvo = (destino_zip or padrao).resolve()
    alvo.parent.mkdir(parents=True, exist_ok=True)
    arquivos_incluidos = []
    commit_hash = _obter_hash_git()

    with zipfile.ZipFile(alvo, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for item in sorted(BASE_DIR.rglob("*")):
            if not item.is_file():
                continue
            rel = item.relative_to(BASE_DIR)
            if deve_excluir(rel, modo_macos_linux=modo_macos_linux) or item.resolve() == alvo:
                continue
            arcname = str(Path("prancheta-civil") / rel).replace("\\", "/")
            _gravar_item_zip_preservando_exec(zf, item, arcname)
            arquivos_incluidos.append(arcname)

        # P2-9: rastreabilidade do hash dentro do pacote zip
        zf.writestr("prancheta-civil/COMMIT.txt", f"{commit_hash}\n")
        arquivos_incluidos.append("prancheta-civil/COMMIT.txt")

    rotulo = "macOS / Linux" if modo_macos_linux else "Windows 10 / 11"
    print(f"[OK] Pacote {rotulo} gerado: {alvo} (commit {commit_hash[:8]})")
    print(f"[OK] Total de arquivos incluídos: {len(arquivos_incluidos)}")
    return alvo


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Gera pacote .zip standalone do Prancheta Civil (Windows 10 / 11 ou macOS / Linux)."
    )
    parser.add_argument(
        "--macos-linux",
        action="store_true",
        help="Gera pacote otimizado para macOS e Linux (preservando permissões chmod +x em iniciar_mac.command e iniciar_linux.sh).",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Caminho opcional do arquivo .zip de saída.",
    )
    args = parser.parse_args(argv)
    gerar_pacote_limpo(destino_zip=args.output, modo_macos_linux=bool(args.macos_linux))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
