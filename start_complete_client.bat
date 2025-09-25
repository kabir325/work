@echo off
REM Complete AI Load Balancer Client Startup Script
REM Run this on Windows laptops to connect to the Raspberry Pi server

setlocal enabledelayedexpansion
cd /d "%~dp0"

echo ================================
echo 🚀 AI Load Balancer Client - Complete Setup
echo ================================
echo This script will:
echo 1. 🐍 Setup Python environment and dependencies
echo 2. 🔧 Copy gRPC files and setup client
echo 3. 🐳 Check Docker Desktop availability
echo 4. 🖥️ Detect system specifications
echo 5. 🤖 Connect to AI Load Balancer Server
echo.

REM Get server IP from command line argument or prompt
set SERVER_IP=%1
if "%SERVER_IP%"=="" (
    set /p SERVER_IP="Enter Raspberry Pi IP address (default: 192.168.1.100): "
    if "!SERVER_IP!"=="" set SERVER_IP=192.168.1.100
)

echo 🎯 Target Server: %SERVER_IP%:50051
echo.

REM Step 1: Python Environment Setup
echo 📋 Step 1: Setting up Python environment
echo ----------------------------------------

REM Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Python is not installed or not in PATH
    echo Please install Python 3.8+ first
    echo Download from: https://www.python.org/downloads/
    pause
    exit /b 1
)

for /f "tokens=2" %%i in ('python --version 2^>^&1') do set PYTHON_VERSION=%%i
echo ✅ Python %PYTHON_VERSION% detected

REM Create virtual environment if it doesn't exist
if not exist "venv" (
    echo ⚠️ Creating Python virtual environment...
    python -m venv venv
    echo ✅ Virtual environment created
) else (
    echo ✅ Virtual environment already exists
)

REM Activate virtual environment
call venv\Scripts\activate.bat
echo ✅ Virtual environment activated

REM Upgrade pip
python -m pip install --upgrade pip >nul 2>&1

REM Install required packages
echo ⚠️ Installing Python dependencies...
python -m pip install grpcio>=1.50.0 grpcio-tools>=1.50.0 protobuf>=4.21.0 psutil>=5.9.0 docker>=6.0.0 requests>=2.28.0 numpy>=1.21.0 pillow>=9.0.0 >nul 2>&1
if errorlevel 1 (
    echo ❌ Failed to install some dependencies
    echo Continuing anyway...
) else (
    echo ✅ Python dependencies installed
)

REM Step 2: Setup gRPC files
echo.
echo 📋 Step 2: Setting up gRPC files
echo --------------------------------

REM Check if gRPC files exist, if not try to copy from LB directory
if not exist "load_balancer_pb2.py" (
    echo ⚠️ gRPC files not found, attempting to copy from LB directory...
    if exist "..\LB\load_balancer_pb2.py" (
        copy "..\LB\load_balancer_pb2.py" . >nul 2>&1
        copy "..\LB\load_balancer_pb2_grpc.py" . >nul 2>&1
        echo ✅ gRPC files copied from LB directory
    ) else (
        echo ❌ gRPC files not found in LB directory
        echo Please run the server setup first to generate gRPC files
        pause
        exit /b 1
    )
) else (
    echo ✅ gRPC files already present
)

REM Verify gRPC files
if exist "load_balancer_pb2.py" if exist "load_balancer_pb2_grpc.py" (
    echo ✅ gRPC files verified: load_balancer_pb2.py, load_balancer_pb2_grpc.py
) else (
    echo ❌ gRPC files missing or incomplete
    pause
    exit /b 1
)

REM Step 3: Check Docker Desktop
echo.
echo 📋 Step 3: Checking Docker Desktop
echo ----------------------------------

docker --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Docker Desktop not found
    echo.
    echo 💡 To enable AI model deployment, please install Docker Desktop:
    echo    https://www.docker.com/products/docker-desktop
    echo.
    echo ⚠️ Continuing without Docker - some features will be limited
    set DOCKER_AVAILABLE=false
) else (
    docker ps >nul 2>&1
    if errorlevel 1 (
        echo ⚠️ Docker Desktop is installed but not running
        echo Please start Docker Desktop for full AI model support
        set DOCKER_AVAILABLE=false
    ) else (
        echo ✅ Docker Desktop is running and accessible
        set DOCKER_AVAILABLE=true
    )
)

REM Step 4: System Detection
echo.
echo 📋 Step 4: Detecting system specifications
echo ------------------------------------------

REM Get CPU info
for /f "tokens=2 delims==" %%i in ('wmic cpu get NumberOfCores /value ^| find "="') do set CPU_CORES=%%i
for /f "tokens=2 delims==" %%i in ('wmic cpu get MaxClockSpeed /value ^| find "="') do set CPU_SPEED=%%i
set /a CPU_SPEED_GHZ=%CPU_SPEED%/1000

REM Get RAM info
for /f "tokens=2 delims==" %%i in ('wmic computersystem get TotalPhysicalMemory /value ^| find "="') do set RAM_BYTES=%%i
set /a RAM_GB=%RAM_BYTES%/1073741824

REM Get GPU info
for /f "tokens=2 delims==" %%i in ('wmic path win32_VideoController get Name /value ^| find "=" ^| find /v "Name="') do set GPU_NAME=%%i

echo ✅ System Specifications:
echo    🖥️ CPU: %CPU_CORES% cores @ %CPU_SPEED_GHZ% GHz
echo    💾 RAM: %RAM_GB% GB
echo    🎮 GPU: %GPU_NAME%
echo    🐳 Docker: %DOCKER_AVAILABLE%

REM Step 5: Test connection to server
echo.
echo 📋 Step 5: Testing connection to server
echo ---------------------------------------

echo ⚠️ Testing connection to %SERVER_IP%:50051...

REM Create a simple connection test
echo import sys > test_connection_temp.py
echo import grpc >> test_connection_temp.py
echo import load_balancer_pb2 >> test_connection_temp.py
echo import load_balancer_pb2_grpc >> test_connection_temp.py
echo try: >> test_connection_temp.py
echo     channel = grpc.insecure_channel('%SERVER_IP%:50051') >> test_connection_temp.py
echo     stub = load_balancer_pb2_grpc.LoadBalancerStub(channel) >> test_connection_temp.py
echo     response = stub.HealthCheck(load_balancer_pb2.Empty(), timeout=5) >> test_connection_temp.py
echo     if response.healthy: >> test_connection_temp.py
echo         print('CONNECTION_SUCCESS') >> test_connection_temp.py
echo     else: >> test_connection_temp.py
echo         print('SERVER_UNHEALTHY') >> test_connection_temp.py
echo except Exception as e: >> test_connection_temp.py
echo     print(f'CONNECTION_FAILED: {e}') >> test_connection_temp.py

python test_connection_temp.py > connection_result.txt 2>&1
set /p CONNECTION_RESULT=<connection_result.txt
del test_connection_temp.py connection_result.txt

if "!CONNECTION_RESULT:~0,18!"=="CONNECTION_SUCCESS" (
    echo ✅ Successfully connected to AI Load Balancer server
) else (
    echo ❌ Failed to connect to server: !CONNECTION_RESULT!
    echo.
    echo 🔧 Troubleshooting:
    echo    1. Make sure the Raspberry Pi server is running
    echo    2. Check the IP address: %SERVER_IP%
    echo    3. Ensure both devices are on the same network
    echo    4. Try: ping %SERVER_IP%
    echo.
    set /p CONTINUE="Continue anyway? (y/n): "
    if /i not "!CONTINUE!"=="y" (
        echo Exiting...
        pause
        exit /b 1
    )
)

REM Step 6: Start the client
echo.
echo 📋 Step 6: Starting AI Load Balancer Client
echo -------------------------------------------

REM Check if client file exists
if not exist "ai_load_balancer_client.py" (
    echo ❌ ai_load_balancer_client.py not found
    pause
    exit /b 1
)

echo ✅ Starting AI client connecting to %SERVER_IP%:50051...
echo.
echo ================================
echo Client Status
echo ================================
echo 🖥️ Client System: %COMPUTERNAME%
echo 🎯 Server: %SERVER_IP%:50051
echo 💻 CPU: %CPU_CORES% cores @ %CPU_SPEED_GHZ% GHz
echo 💾 RAM: %RAM_GB% GB
echo 🎮 GPU: %GPU_NAME%
echo 🐳 Docker: %DOCKER_AVAILABLE%
echo.
echo 🤖 Ready for AI model deployment and inference
echo 🛑 Press Ctrl+C to disconnect
echo.

REM Start the client (this will run indefinitely)
python ai_load_balancer_client.py --server %SERVER_IP%:50051

REM Cleanup
echo.
echo 🛑 Disconnecting from AI Load Balancer...
call venv\Scripts\deactivate.bat
pause