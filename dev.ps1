# Windows PowerShell: jalankan backend (port 8000) + frontend (port 3000).
# Pertama kali:  .\dev.ps1 setup     Setelah itu:  .\dev.ps1
# Uji PWA (service worker hanya aktif di build produksi):  .\dev.ps1 pwa
# Jika muncul error "running scripts is disabled":  Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
param([string]$Mode = "run")
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

if ($Mode -eq "setup") {
    # Prasyarat: beri tahu yang kurang sekaligus, jangan gagal di tengah jalan
    $kurang = @()
    foreach ($p in @(@("python", "Python 3.11+ (python.org)"), @("node", "Node.js 20+ (nodejs.org)"), @("ffmpeg", "FFmpeg (winget install ffmpeg)"))) {
        if (-not (Get-Command $p[0] -ErrorAction SilentlyContinue)) { $kurang += $p[1] }
    }
    if ($kurang.Count -gt 0) { Write-Host "Pasang dulu: $($kurang -join ', ')"; exit 1 }
    python -m venv backend\.venv
    backend\.venv\Scripts\pip.exe install -r backend\requirements-dev.txt
    if (-not (Test-Path backend\.env)) { Copy-Item backend\.env.example backend\.env }
    Push-Location frontend; npm install; Pop-Location
    # Model bahasa (±5 GB, sekali saja). Tanpa Ollama aplikasi tetap jalan dengan detektor pola sederhana.
    if (Get-Command ollama -ErrorAction SilentlyContinue) {
        ollama pull qwen2.5:3b
        ollama pull gemma3:4b
    } else {
        Write-Host "Ollama belum terpasang (ollama.com). Setelah dipasang: ollama pull qwen2.5:3b; ollama pull gemma3:4b"
    }
    Push-Location backend; .\.venv\Scripts\python.exe -m scripts.doctor; Pop-Location
    exit 0
}

if (-not (Test-Path backend\.venv\Scripts\uvicorn.exe)) { Write-Host "Jalankan dulu: .\dev.ps1 setup"; exit 1 }

# Tanpa --reload: di Windows, muat ulang otomatis ikut mematikan seluruh skrip ini (frontend & backend) karena
# keduanya berbagi konsol. Setelah mengubah kode backend atau .env: Ctrl+C, lalu jalankan lagi.
$api = Start-Process -PassThru -NoNewWindow -WorkingDirectory "$PSScriptRoot\backend" `
    -FilePath "$PSScriptRoot\backend\.venv\Scripts\uvicorn.exe" -ArgumentList "app.main:app", "--port", "8000", "--env-file", ".env", "--no-access-log"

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
    # /T: ikut matikan proses anak uvicorn agar port 8000 benar-benar bebas
    taskkill /PID $api.Id /T /F 2>$null | Out-Null
}
