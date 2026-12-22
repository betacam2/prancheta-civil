# Executar no PowerShell com:
#   powershell -ExecutionPolicy Bypass -File .\iniciar_windows.ps1

$ErrorActionPreference = "Stop"
Set-Location -LiteralPath $PSScriptRoot

Write-Host "===================================================================="
Write-Host "  PRANCHETA CIVIL - Inicializador PowerShell Windows 11"
Write-Host "===================================================================="

$pyExe = $null
$pyArgs = @()

foreach ($ver in @("-3.12", "-3.11", "-3.10")) {
    if (Get-Command py -ErrorAction SilentlyContinue) {
        & py $ver --version *> $null
        if ($LASTEXITCODE -eq 0) {
            $pyExe = "py"
            $pyArgs = @($ver)
            break
        }
    }
}

if (-not $pyExe -and (Get-Command python -ErrorAction SilentlyContinue)) {
    & python -c "import sys; raise SystemExit(0 if (3,10) <= sys.version_info[:2] <= (3,12) else 1)" *> $null
    if ($LASTEXITCODE -eq 0) {
        $pyExe = "python"
        $pyArgs = @()
    }
}

if (-not $pyExe) {
    Write-Error "Python 3.10, 3.11 ou 3.12 nao encontrado. Instale Python 3.12 (python.org) com 'Add Python to PATH' (Python 3.13+ nao suportado pelo RapidOCR 1.4.4)."
    exit 1
}

$venvPython = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
$markerOk = Join-Path $PSScriptRoot ".venv\.instalado_ok"

if (-not (Test-Path -LiteralPath $markerOk)) {
    if (-not (Test-Path -LiteralPath $venvPython)) {
        Write-Host "[1/2] Criando ambiente virtual local (.venv)..."
        & $pyExe @pyArgs -m venv .venv
        if ($LASTEXITCODE -ne 0) { throw "Falha ao criar .venv." }
    }
    Write-Host "[2/2] Instalando dependencias fechadas (RapidOCR + pypdf)..."
    & $venvPython -m pip install --upgrade pip
    if ($LASTEXITCODE -ne 0) { throw "Falha ao atualizar pip." }

    & $venvPython -m pip install -r requirements.txt
    if ($LASTEXITCODE -ne 0) { throw "Falha ao instalar requirements.txt." }

    Set-Content -LiteralPath $markerOk -Value "ok" -Encoding UTF8
}

Write-Host "[OK] Iniciando servidor local em http://127.0.0.1:8765 (navegador abrira apos o bind)..."
& $venvPython -u app.py --open-browser
