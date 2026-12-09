param([string]$Mode = "run")
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

if ($Mode -eq "setup") {
    $kurang = @()
    foreach ($p in @(@("python", "Python 3.11+ (python.org)"), @("node", "Node.js 20+ (nodejs.org)"), @("ffmpeg", "FFmpeg (winget install ffmpeg)"))) {
        if (-not (Get-Command $p[0] -ErrorAction SilentlyContinue)) { $kurang += $p[1] }
    }
    if ($kurang.Count -gt 0) { Write-Host "Pasang dulu: $($kurang -join ', ')"; exit 1 }
    python -m venv backend\.venv
    backend\.venv\Scripts\pip.exe install -r backend\requirements-dev.txt
    if (-not (Test-Path backend\.env)) { Copy-Item backend\.env.example backend\.env }
    Push-Location frontend; npm install; Pop-Location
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

$api = Start-Process -PassThru -NoNewWindow -WorkingDirectory "$PSScriptRoot\backend" `
    -FilePath "$PSScriptRoot\backend\.venv\Scripts\uvicorn.exe" -ArgumentList "app.main:app", "--port", "8000", "--env-file", ".env", "--no-access-log"

try {
    Push-Location frontend
    if ($Mode -eq "pwa") {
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
    taskkill /PID $api.Id /T /F 2>$null | Out-Null
}
