# DocuMind AI — One-Command Local Startup (Windows PowerShell)
$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$backendDir = Join-Path $root "backend"
$frontendDir = Join-Path $root "frontend"
$uvicorn = Join-Path $backendDir ".venv\Scripts\uvicorn.exe"

if (-not (Test-Path $uvicorn)) {
    Write-Host "Backend virtualenv not found. Run: cd backend; python -m venv .venv; .\.venv\Scripts\pip.exe install -r requirements.txt" -ForegroundColor Red
    exit 1
}

Write-Host "Starting DocuMind AI Backend (http://localhost:8000)..." -ForegroundColor Cyan
$backendProc = Start-Process -FilePath $uvicorn -ArgumentList "app.main:app --reload --port 8000" -WorkingDirectory $backendDir -PassThru

Write-Host "Starting DocuMind AI Frontend (http://localhost:5173)..." -ForegroundColor Green
try {
    Set-Location $frontendDir
    npm run dev
}
finally {
    if ($backendProc -and -not $backendProc.HasExited) {
        Write-Host "`nStopping Backend..." -ForegroundColor Yellow
        Stop-Process -Id $backendProc.Id -Force
    }
}
