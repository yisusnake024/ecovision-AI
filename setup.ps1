# EcoVision AI — configuración inicial
Set-Location $PSScriptRoot

$pyVersion = $null
if (Get-Command py -ErrorAction SilentlyContinue) {
    try { $pyVersion = & py -3.11 -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')" 2>$null } catch {}
}

if (-not (Test-Path venv)) {
    if ($pyVersion -eq "3.11") {
        Write-Host "Creando venv con Python 3.11 (recomendado)..." -ForegroundColor Cyan
        py -3.11 -m venv venv
    } else {
        Write-Host "Creando venv con Python por defecto..." -ForegroundColor Yellow
        if ($pyVersion) {
            Write-Host "  Tip: instala Python 3.11 para el stack TensorFlow 2.15 del plan." -ForegroundColor DarkYellow
        }
        python -m venv venv
    }
}

& .\venv\Scripts\Activate.ps1
$ver = python --version
Write-Host "Usando $ver" -ForegroundColor Green

python -m pip install --upgrade pip
pip install -r requirements.txt
pip install -r requirements-dev.txt

if (-not (Test-Path .env)) {
    Copy-Item .env.example .env
}

if (Get-Command npm -ErrorAction SilentlyContinue) {
    npm install
    npm run build:css
} else {
    Write-Host "Node.js no encontrado: Tailwind CDN seguira activo en la UI." -ForegroundColor Yellow
}

python -c "import tensorflow as tf; print('TensorFlow', tf.__version__)" 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "TensorFlow no importado — revisa la version de Python." -ForegroundColor Red
}

Write-Host "`nListo. Ejecuta: flask run --debug`n" -ForegroundColor Green
