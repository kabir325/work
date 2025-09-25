#!/bin/bash
# Complete AI Load Balancer Client Startup Script
# Run this on Linux/Mac laptops to connect to the Raspberry Pi server

set -e  # Exit on any error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

print_header() {
    echo -e "${BLUE}================================${NC}"
    echo -e "${BLUE}🚀 $1${NC}"
    echo -e "${BLUE}================================${NC}"
}

print_success() {
    echo -e "${GREEN}✅ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠️ $1${NC}"
}

print_error() {
    echo -e "${RED}❌ $1${NC}"
}

print_step() {
    echo -e "${BLUE}📋 Step $1: $2${NC}"
}

# Get script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

print_header "AI Load Balancer Client - Complete Setup"
echo "This script will:"
echo "1. 🐍 Setup Python environment and dependencies"
echo "2. 🔧 Copy gRPC files and setup client"
echo "3. 🐳 Check Docker availability"
echo "4. 🖥️ Detect system specifications"
echo "5. 🤖 Connect to AI Load Balancer Server"
echo ""

# Get server IP from command line argument or prompt
SERVER_IP="$1"
if [ -z "$SERVER_IP" ]; then
    read -p "Enter Raspberry Pi IP address (default: 192.168.1.100): " SERVER_IP
    if [ -z "$SERVER_IP" ]; then
        SERVER_IP="192.168.1.100"
    fi
fi

echo -e "${BLUE}🎯 Target Server: $SERVER_IP:50051${NC}"
echo ""

# Step 1: Python Environment Setup
print_step "1" "Setting up Python environment"

# Check Python version
if ! command -v python3 &> /dev/null; then
    print_error "Python 3 is not installed. Please install Python 3.8+ first."
    exit 1
fi

PYTHON_VERSION=$(python3 -c 'import sys; print(".".join(map(str, sys.version_info[:2])))')
print_success "Python $PYTHON_VERSION detected"

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    print_warning "Creating Python virtual environment..."
    python3 -m venv venv
    print_success "Virtual environment created"
else
    print_success "Virtual environment already exists"
fi

# Activate virtual environment
source venv/bin/activate
print_success "Virtual environment activated"

# Upgrade pip
pip install --upgrade pip > /dev/null 2>&1

# Install required packages
print_warning "Installing Python dependencies..."
pip install grpcio>=1.50.0 grpcio-tools>=1.50.0 protobuf>=4.21.0 psutil>=5.9.0 docker>=6.0.0 requests>=2.28.0 numpy>=1.21.0 pillow>=9.0.0 > /dev/null 2>&1
print_success "Python dependencies installed"

# Step 2: Setup gRPC files
print_step "2" "Setting up gRPC files"

# Check if gRPC files exist, if not try to copy from LB directory
if [ ! -f "load_balancer_pb2.py" ]; then
    print_warning "gRPC files not found, attempting to copy from LB directory..."
    if [ -f "../LB/load_balancer_pb2.py" ]; then
        cp ../LB/load_balancer_pb2.py .
        cp ../LB/load_balancer_pb2_grpc.py .
        print_success "gRPC files copied from LB directory"
    else
        print_error "gRPC files not found in LB directory"
        print_error "Please run the server setup first to generate gRPC files"
        exit 1
    fi
else
    print_success "gRPC files already present"
fi

# Verify gRPC files
if [ -f "load_balancer_pb2.py" ] && [ -f "load_balancer_pb2_grpc.py" ]; then
    print_success "gRPC files verified: load_balancer_pb2.py, load_balancer_pb2_grpc.py"
else
    print_error "gRPC files missing or incomplete"
    exit 1
fi

# Step 3: Check Docker
print_step "3" "Checking Docker availability"

if command -v docker &> /dev/null; then
    if docker ps &> /dev/null; then
        print_success "Docker is running and accessible"
        DOCKER_AVAILABLE="true"
    else
        print_warning "Docker is installed but not running or not accessible"
        print_warning "Please start Docker for full AI model support"
        DOCKER_AVAILABLE="false"
    fi
else
    print_error "Docker not found"
    echo ""
    echo -e "${YELLOW}💡 To enable AI model deployment, please install Docker:${NC}"
    if [[ "$OSTYPE" == "darwin"* ]]; then
        echo -e "${YELLOW}   https://www.docker.com/products/docker-desktop${NC}"
    else
        echo -e "${YELLOW}   sudo apt-get install docker.io (Ubuntu/Debian)${NC}"
        echo -e "${YELLOW}   sudo yum install docker (CentOS/RHEL)${NC}"
    fi
    echo ""
    print_warning "Continuing without Docker - some features will be limited"
    DOCKER_AVAILABLE="false"
fi

# Step 4: System Detection
print_step "4" "Detecting system specifications"

# Get CPU info
if [[ "$OSTYPE" == "darwin"* ]]; then
    # macOS
    CPU_CORES=$(sysctl -n hw.ncpu)
    CPU_SPEED=$(sysctl -n hw.cpufrequency_max 2>/dev/null || echo "2000000000")
    CPU_SPEED_GHZ=$(echo "scale=2; $CPU_SPEED / 1000000000" | bc 2>/dev/null || echo "2.0")
    RAM_BYTES=$(sysctl -n hw.memsize)
    RAM_GB=$(echo "scale=0; $RAM_BYTES / 1073741824" | bc)
    GPU_NAME=$(system_profiler SPDisplaysDataType | grep "Chipset Model" | head -1 | cut -d: -f2 | xargs)
else
    # Linux
    CPU_CORES=$(nproc)
    CPU_SPEED=$(lscpu | grep "CPU MHz" | awk '{print $3}' | head -1)
    if [ -z "$CPU_SPEED" ]; then
        CPU_SPEED="2000"
    fi
    CPU_SPEED_GHZ=$(echo "scale=2; $CPU_SPEED / 1000" | bc 2>/dev/null || echo "2.0")
    RAM_KB=$(grep MemTotal /proc/meminfo | awk '{print $2}')
    RAM_GB=$(echo "scale=0; $RAM_KB / 1048576" | bc)
    GPU_NAME=$(lspci | grep -i vga | head -1 | cut -d: -f3 | xargs)
    if [ -z "$GPU_NAME" ]; then
        GPU_NAME="Unknown GPU"
    fi
fi

print_success "System Specifications:"
echo -e "${GREEN}   🖥️ CPU: $CPU_CORES cores @ ${CPU_SPEED_GHZ} GHz${NC}"
echo -e "${GREEN}   💾 RAM: $RAM_GB GB${NC}"
echo -e "${GREEN}   🎮 GPU: $GPU_NAME${NC}"
echo -e "${GREEN}   🐳 Docker: $DOCKER_AVAILABLE${NC}"

# Step 5: Test connection to server
print_step "5" "Testing connection to server"

print_warning "Testing connection to $SERVER_IP:50051..."

# Create a simple connection test
cat > test_connection_temp.py << EOF
import sys
import grpc
import load_balancer_pb2
import load_balancer_pb2_grpc

try:
    channel = grpc.insecure_channel('$SERVER_IP:50051')
    stub = load_balancer_pb2_grpc.LoadBalancerStub(channel)
    response = stub.HealthCheck(load_balancer_pb2.Empty(), timeout=5)
    if response.healthy:
        print('CONNECTION_SUCCESS')
    else:
        print('SERVER_UNHEALTHY')
except Exception as e:
    print(f'CONNECTION_FAILED: {e}')
EOF

CONNECTION_RESULT=$(python test_connection_temp.py 2>&1)
rm test_connection_temp.py

if [[ "$CONNECTION_RESULT" == "CONNECTION_SUCCESS" ]]; then
    print_success "Successfully connected to AI Load Balancer server"
else
    print_error "Failed to connect to server: $CONNECTION_RESULT"
    echo ""
    echo -e "${YELLOW}🔧 Troubleshooting:${NC}"
    echo -e "${YELLOW}   1. Make sure the Raspberry Pi server is running${NC}"
    echo -e "${YELLOW}   2. Check the IP address: $SERVER_IP${NC}"
    echo -e "${YELLOW}   3. Ensure both devices are on the same network${NC}"
    echo -e "${YELLOW}   4. Try: ping $SERVER_IP${NC}"
    echo ""
    read -p "Continue anyway? (y/n): " CONTINUE
    if [[ ! "$CONTINUE" =~ ^[Yy]$ ]]; then
        echo "Exiting..."
        exit 1
    fi
fi

# Step 6: Start the client
print_step "6" "Starting AI Load Balancer Client"

# Check if client file exists
if [ ! -f "ai_load_balancer_client.py" ]; then
    print_error "ai_load_balancer_client.py not found"
    exit 1
fi

print_success "Starting AI client connecting to $SERVER_IP:50051..."
echo ""
print_header "Client Status"
echo -e "${GREEN}🖥️ Client System: $(hostname)${NC}"
echo -e "${GREEN}🎯 Server: $SERVER_IP:50051${NC}"
echo -e "${GREEN}💻 CPU: $CPU_CORES cores @ ${CPU_SPEED_GHZ} GHz${NC}"
echo -e "${GREEN}💾 RAM: $RAM_GB GB${NC}"
echo -e "${GREEN}🎮 GPU: $GPU_NAME${NC}"
echo -e "${GREEN}🐳 Docker: $DOCKER_AVAILABLE${NC}"
echo ""
echo -e "${GREEN}🤖 Ready for AI model deployment and inference${NC}"
echo -e "${YELLOW}🛑 Press Ctrl+C to disconnect${NC}"
echo ""

# Start the client (this will run indefinitely)
python ai_load_balancer_client.py --server "$SERVER_IP:50051"

# Cleanup on exit
trap 'echo -e "\n${YELLOW}🛑 Disconnecting from AI Load Balancer...${NC}"; deactivate; exit 0' INT TERM