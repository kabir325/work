# AI Load Balancer Client Startup Script for Windows (PowerShell)
param(
    [string]$RpiIP = "192.168.1.100"
)

Write-Host "Starting AI Load Balancer Client for Windows..." -ForegroundColor Green
Write-Host "Connecting to AI Load Balancer at $RpiIP:50051" -ForegroundColor Cyan

# Check if Python is available
try {
    $pythonVersion = python --version 2>&1
    Write-Host "Python found: $pythonVersion" -ForegroundColor Green
} catch {
    Write-Host "Python not found! Please install Python 3.8 or higher." -ForegroundColor Red
    Read-Host "Press Enter to exit"
    exit 1
}

# Check if Docker Desktop is running
try {
    $dockerVersion = docker --version 2>&1
    Write-Host "Docker found: $dockerVersion" -ForegroundColor Green
} catch {
    Write-Host "Docker not found! Please install Docker Desktop for Windows." -ForegroundColor Yellow
    Write-Host "Download from: https://www.docker.com/products/docker-desktop" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "The client will still work without Docker, but some AI models may not be available." -ForegroundColor Yellow
    Write-Host ""
}

# Install requirements if needed
if (-not (Test-Path "requirements_installed.flag")) {
    Write-Host "Installing Python requirements..." -ForegroundColor Yellow
    try {
        pip install -r requirements.txt
        New-Item -ItemType File -Name "requirements_installed.flag" | Out-Null
        Write-Host "Requirements installed successfully" -ForegroundColor Green
    } catch {
        Write-Host "Failed to install requirements. Please check your Python installation." -ForegroundColor Red
        Read-Host "Press Enter to exit"
        exit 1
    }
}

# Start the client
Write-Host ""
Write-Host "Starting AI Load Balancer Client..." -ForegroundColor Green
Write-Host "Press Ctrl+C to stop the client" -ForegroundColor Yellow
Write-Host ""

try {
    python ai_load_balancer_client.py --server "$RpiIP:50051"
} catch {
    Write-Host "Client stopped with error: $_" -ForegroundColor Red
}

Write-Host ""
Write-Host "Client stopped." -ForegroundColor Yellow
Read-Host "Press Enter to exit"