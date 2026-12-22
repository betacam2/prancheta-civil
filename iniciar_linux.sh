#!/usr/bin/env bash
# Prancheta Civil 3.0 (Metodologia PRISMA) — Inicializador Local Linux (127.0.0.1:8765)
# Uso estritamente nao-comercial (PolyForm-Noncommercial-1.0.0 / CC-BY-NC-ND-4.0).
set -euo pipefail

cd "$(dirname "$0")"

echo "===================================================================="
echo "  PRANCHETA CIVIL 3.0 - Inicializador Linux (127.0.0.1:8765)"
echo "===================================================================="

PY_CMD=""
for cand in python3.12 python3.11 python3.10 python3; do
  if command -v "$cand" >/dev/null 2>&1; then
    if "$cand" -c "import sys; raise SystemExit(0 if (3, 10) <= sys.version_info[:2] <= (3, 12) else 1)" >/dev/null 2>&1; then
      PY_CMD="$cand"
      break
    fi
  fi
done

if [ -z "$PY_CMD" ]; then
  echo "[ERRO] Instale Python 3.10, 3.11 ou 3.12 (ex.: 'sudo apt install python3.12 python3.12-venv')."
  echo "       Nota: Python 3.13+ ainda nao e suportado pelo rapidocr-onnxruntime==1.4.4."
  exit 1
fi

if [ ! -f ".venv/.instalado_ok" ]; then
  if [ ! -x ".venv/bin/python" ]; then
    echo "[1/2] Criando ambiente virtual local ($PY_CMD)..."
    if ! "$PY_CMD" -m venv .venv; then
      echo "[ERRO] Modulo venv ausente. Em Ubuntu/Debian, instale: sudo apt install python3-venv"
      exit 1
    fi
  fi
  echo "[2/2] Instalando dependencias fechadas (RapidOCR + pypdf)..."
  ".venv/bin/python" -m pip install --upgrade pip
  ".venv/bin/python" -m pip install -r requirements.txt
  echo "ok" > ".venv/.instalado_ok"
fi

echo "[OK] Iniciando servidor estritamente local em http://127.0.0.1:8765 ..."
exec ".venv/bin/python" -u app.py --open-browser
