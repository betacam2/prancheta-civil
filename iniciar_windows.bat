@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

echo ====================================================================
echo   PRANCHETA CIVIL - Inicializador Windows 11 (127.0.0.1:8765)
echo ====================================================================

:: Seleciona Python 3.12, 3.11 ou 3.10 (rapidocr-onnxruntime==1.4.4 exige < 3.13)
set "PY_CMD="
py -3.12 --version >nul 2>nul && set "PY_CMD=py -3.12"
if not defined PY_CMD (
    py -3.11 --version >nul 2>nul && set "PY_CMD=py -3.11"
)
if not defined PY_CMD (
    py -3.10 --version >nul 2>nul && set "PY_CMD=py -3.10"
)
if not defined PY_CMD (
    python -c "import sys; raise SystemExit(0 if (3,10) <= sys.version_info[:2] <= (3,12) else 1)" >nul 2>nul && set "PY_CMD=python"
)

if not defined PY_CMD (
    echo [ERRO] Instale Python 3.10, 3.11 ou 3.12 em python.org ^(marque "Add Python to PATH"^).
    echo        Nota: Python 3.13+ ainda nao e suportado pelo rapidocr-onnxruntime==1.4.4.
    pause
    exit /b 1
)

:: Cria .venv e instala pacotes fechados (usa marcador .instalado_ok para recuperar falhas parciais)
if not exist ".venv\.instalado_ok" (
    if not exist ".venv\Scripts\python.exe" (
        echo [1/2] Criando ambiente virtual local ^(%PY_CMD%^)...
        %PY_CMD% -m venv .venv
        if %ERRORLEVEL% NEQ 0 (
            echo [ERRO] Falha ao criar .venv.
            pause
            exit /b 1
        )
    )
    echo [2/2] Instalando dependencias fechadas ^(RapidOCR + pypdf^)...
    ".venv\Scripts\python.exe" -m pip install --upgrade pip
    if %ERRORLEVEL% NEQ 0 (
        echo [ERRO] Falha ao atualizar pip na .venv.
        pause
        exit /b 1
    )
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
    if %ERRORLEVEL% NEQ 0 (
        echo [ERRO] Falha ao instalar pacotes do requirements.txt.
        pause
        exit /b 1
    )
    echo ok > ".venv\.instalado_ok"
)

echo [OK] Iniciando servidor local em http://127.0.0.1:8765 ^(navegador abrira apos o bind^)...
".venv\Scripts\python.exe" -u app.py --open-browser
pause
