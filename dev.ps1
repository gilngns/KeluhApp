# Windows PowerShell: jalankan backend (port 8000) + frontend (port 3000).
# Pertama kali:  .\dev.ps1 setup     Setelah itu:  .\dev.ps1
# Jika muncul error "running scripts is disabled":  Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
param([string]$Mode = "run")
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

if ($Mode -eq "setup") {
    python -m venv backend\.venv
    backend\.venv\Scripts\pip.exe install -r backend\requirements-dev.txt
    if (-not (Test-Path backend\.env)) { Copy-Item backend\.env.example backend\.env }
    Push-Location frontend; npm install; Pop-Location
    Push-Location backend; .\.venv\Scripts\python.exe -m scripts.doctor; Pop-Location
    exit 0
}

if (-not (Test-Path backend\.venv\Scripts\uvicorn.exe)) { Write-Host "Jalankan dulu: .\dev.ps1 setup"; exit 1 }

$api = Start-Process -PassThru -NoNewWindow -WorkingDirectory "$PSScriptRoot\backend" `
    -FilePath "$PSScriptRoot\backend\.venv\Scripts\uvicorn.exe" -ArgumentList "app.main:app", "--reload", "--port", "8000", "--env-file", ".env"
try {
    Push-Location frontend
    npm run dev
} finally {
    Pop-Location
    # /T: ikut matikan proses anak uvicorn --reload agar port 8000 benar-benar bebas
    taskkill /PID $api.Id /T /F 2>$null | Out-Null
}
