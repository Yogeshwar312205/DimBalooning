# DimBalooning - Start All Services Script
# This PowerShell script starts all three services in separate windows

Write-Host "🚀 Starting DimBalooning Services..." -ForegroundColor Cyan
Write-Host "================================================" -ForegroundColor Cyan
Write-Host ""

# Get the project root directory
$projectRoot = $PSScriptRoot

# Check if directories exist
$pdfServicePath = Join-Path $projectRoot "pdf-service"
$backendPath = Join-Path $projectRoot "backend"
$frontendPath = Join-Path $projectRoot "frontend"

if (-not (Test-Path $pdfServicePath)) {
    Write-Host "❌ ERROR: pdf-service directory not found!" -ForegroundColor Red
    exit 1
}

if (-not (Test-Path $backendPath)) {
    Write-Host "❌ ERROR: backend directory not found!" -ForegroundColor Red
    exit 1
}

if (-not (Test-Path $frontendPath)) {
    Write-Host "❌ ERROR: frontend directory not found!" -ForegroundColor Red
    exit 1
}

Write-Host "✅ All service directories found" -ForegroundColor Green
Write-Host ""

# Start PDF Service (Port 8000)
Write-Host "📄 Starting PDF Service (Port 8000)..." -ForegroundColor Yellow
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$pdfServicePath'; Write-Host '🐍 PDF Service Terminal' -ForegroundColor Cyan; Write-Host 'Starting PDF Service...' -ForegroundColor Yellow; venv\Scripts\activate; uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload"

Start-Sleep -Seconds 2

# Start Backend API (Port 5000)
Write-Host "🔧 Starting Backend API (Port 5000)..." -ForegroundColor Yellow
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$backendPath'; Write-Host '⚙️  Backend API Terminal' -ForegroundColor Cyan; Write-Host 'Starting Backend API...' -ForegroundColor Yellow; npm run dev"

Start-Sleep -Seconds 3

# Start Frontend (Port 3000)
Write-Host "🎨 Starting Frontend (Port 3000)..." -ForegroundColor Yellow
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$frontendPath'; Write-Host '🌐 Frontend Terminal' -ForegroundColor Cyan; Write-Host 'Starting Frontend...' -ForegroundColor Yellow; npm run dev"

Write-Host ""
Write-Host "================================================" -ForegroundColor Cyan
Write-Host "✅ All services are starting!" -ForegroundColor Green
Write-Host ""
Write-Host "📌 Service URLs:" -ForegroundColor Cyan
Write-Host "   Frontend:    http://localhost:3000" -ForegroundColor White
Write-Host "   Backend API: http://localhost:5000" -ForegroundColor White
Write-Host "   PDF Service: http://localhost:8000" -ForegroundColor White
Write-Host ""
Write-Host "⏳ Please wait 10-15 seconds for all services to start..." -ForegroundColor Yellow
Write-Host ""
Write-Host "🌐 Opening browser in 12 seconds..." -ForegroundColor Cyan

Start-Sleep -Seconds 12

# Open browser
Start-Process "http://localhost:3000"

Write-Host ""
Write-Host "✅ Browser opened! Check the three terminal windows." -ForegroundColor Green
Write-Host ""
Write-Host "🛑 To stop services: Close the three terminal windows or press Ctrl+C in each." -ForegroundColor Yellow
Write-Host ""
Write-Host "Press any key to close this window..." -ForegroundColor Gray
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")
