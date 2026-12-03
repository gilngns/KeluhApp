# Windows PowerShell: jalankan backend (port 8000) + layanan suara (port 8100, bila terpasang) + frontend (port 3000).
# Pertama kali:  .\dev.ps1 setup     Setelah itu:  .\dev.ps1
# Uji PWA (service worker hanya aktif di build produksi):  .\dev.ps1 pwa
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
    -FilePath "$PSScriptRoot\backend\.venv\Scripts\uvicorn.exe" -ArgumentList "app.main:app", "--reload", "--port", "8000", "--env-file", ".env", "--no-access-log"

# Layanan suara (port 8100, opsional): venv Python 3.12 + torch, lihat tts\README.md. Tanpa ini pesan tampil sebagai teks.
# Venv/model lama di folder lab dipakai bila tts\.venv atau tts\model belum ada.
$tts = $null
$ttsPy = @("$PSScriptRoot\tts\.venv\Scripts\python.exe", "$PSScriptRoot\backend\data\tts-lab\.venv\Scripts\python.exe") |
    Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not (Test-Path "$PSScriptRoot\tts\model\f5_tts_indo_v2.pt") -and (Test-Path "$PSScriptRoot\backend\data\tts-lab\model\f5_tts_indo_v2.pt")) {
    $env:ECHO_TTS_MODEL_DIR = "$PSScriptRoot\backend\data\tts-lab\model"
}
if ($ttsPy) {
    $tts = Start-Process -PassThru -NoNewWindow -WorkingDirectory "$PSScriptRoot\tts" -FilePath $ttsPy `
        -ArgumentList "-m", "uvicorn", "server:app", "--host", "127.0.0.1", "--port", "8100", "--no-access-log"
} else {
    Write-Host "Layanan suara tidak dijalankan (tts\.venv belum ada). Pesan untukmu tampil sebagai teks saja."
}
try {
    Push-Location frontend
    if ($Mode -eq "pwa") {
        # Build statis seperti di VPS, lalu sajikan out/ di port 3000 (localhost = konteks aman, SW & mikrofon jalan)
        $env:NEXT_PUBLIC_API_BASE = "http://localhost:8000"
        npm run build
        Remove-Item Env:NEXT_PUBLIC_API_BASE
        Write-Host "`nPWA siap di http://localhost:3000  (Ctrl+C untuk berhenti)`n"
        & "$PSScriptRoot\backend\.venv\Scripts\python.exe" -m http.server 3000 --bind 127.0.0.1 --directory out
    } else {
        npm run dev
    }
} finally {
    Pop-Location
    # /T: ikut matikan proses anak uvicorn --reload agar port 8000 benar-benar bebas
    taskkill /PID $api.Id /T /F 2>$null | Out-Null
    if ($tts) { taskkill /PID $tts.Id /T /F 2>$null | Out-Null }
}
