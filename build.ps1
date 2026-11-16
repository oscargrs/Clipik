# Gera dist\Clipik.exe usando um ambiente virtual limpo (.venv).
# Uso:  powershell -ExecutionPolicy Bypass -File .\build.ps1
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

if (-not (Test-Path ".venv\Scripts\python.exe")) {
    Write-Host "Criando .venv..."
    python -m venv .venv
}

Write-Host "Atualizando dependências (inclui o yt-dlp mais recente)..."
& .venv\Scripts\python.exe -m pip install --quiet --upgrade pip
& .venv\Scripts\python.exe -m pip install --quiet --upgrade -r requirements.txt

Write-Host "Gerando o executável..."
& .venv\Scripts\pyinstaller.exe app.spec --noconfirm --clean

$exe = Get-Item "dist\Clipik.exe"
Write-Host ("Pronto: {0} ({1:N1} MB)" -f $exe.FullName, ($exe.Length / 1MB))
