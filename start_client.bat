@echo off
echo Starting AI Load Balancer Client for Windows...

REM Get Raspberry Pi IP address from command line argument
set RPI_IP=%1
if "%RPI_IP%"=="" set RPI_IP=192.168.1.100

echo Connecting to AI Load Balancer at %RPI_IP%:50051

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo Python not found! Please install Python 3.8 or higher.
    pause
    exit /b 1
)

REM Check if Docker Desktop is running
docker --version >nul 2>&1
if errorlevel 1 (
    echo Docker not found! Please install Docker Desktop for Windows.
    echo Download from: https://www.docker.com/products/docker-desktop
    echo.
    echo The client will still work without Docker, but some AI models may not be available.
    echo.
) else (
    echo Docker is available
    docker --version
)

REM Install requirements if needed
if not exist "requirements_installed.flag" (
    echo Installing Python requirements...
    pip install -r requirements.txt
    if errorlevel 1 (
        echo Failed to install requirements. Please check your Python installation.
        pause
        exit /b 1
    )
    echo. > requirements_installed.flag
)

REM Start the client
echo.
echo Starting AI Load Balancer Client...
echo Press Ctrl+C to stop the client
echo.

python ai_load_balancer_client.py --server %RPI_IP%:50051

echo.
echo Client stopped.
pause