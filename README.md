# AI Load Balancer Client (Windows Laptops)

## 💻 **Windows Client for AI Load Balancer**

This directory contains everything needed to run the AI Load Balancer client on Windows laptops.

### **Features**
- **Automatic System Detection**: Detects CPU, RAM, GPU specifications
- **Docker Integration**: Manages AI model containers locally
- **Performance Scoring**: Calculates AI-focused performance metrics
- **Real-time Communication**: Maintains connection with Raspberry Pi server
- **Model Execution**: Runs AI models assigned by the load balancer

---

## 🚀 **Quick Start**

### **Prerequisites**
- **Windows 10/11**
- **Python 3.8+** ([Download](https://www.python.org/downloads/))
- **Docker Desktop** ([Download](https://www.docker.com/products/docker-desktop)) - Optional but recommended

### **Step 1: Setup** (First time only)
```cmd
# Install Python dependencies
pip install -r requirements.txt
```

### **Step 2: Start Client**
```cmd
# Using batch file (replace with your Raspberry Pi IP)
start_client.bat 192.168.1.100

# Or using PowerShell
powershell -ExecutionPolicy Bypass -File start_client.ps1 -RpiIP 192.168.1.100

# Or directly with Python
python ai_load_balancer_client.py --server 192.168.1.100:50051
```

---

## 🖥️ **System Requirements**

### **Minimum Requirements**
- **CPU**: 4 cores, 2.0 GHz
- **RAM**: 8 GB
- **Storage**: 10 GB free space
- **Network**: Same network as Raspberry Pi

### **Recommended for AI Models**
- **CPU**: 8+ cores, 3.0+ GHz
- **RAM**: 16+ GB
- **GPU**: NVIDIA RTX series with 8+ GB VRAM
- **Storage**: 50+ GB free space (for model containers)

---

## 🤖 **Supported AI Models**

The client can run these agricultural AI models based on system capabilities:

### **Lightweight Models** (8GB+ RAM)
- **dhenu2-1b-instruct**: Agricultural advice and analysis
- **yolo-v8**: Crop monitoring and detection

### **Medium Models** (16GB+ RAM + GPU)
- **dhenu2-3b-instruct**: Advanced agricultural AI
- **Computer Vision**: Crop health assessment

### **Heavy Models** (24GB+ RAM + High-end GPU)
- **dhenu2-8b-instruct**: Expert agricultural analysis
- **llama-3.2-11b-vision**: Text + Image analysis

---

## 📁 **Directory Structure**

```
Client/
├── ai_load_balancer_client.py    # Main client application
├── load_balancer_pb2.py          # gRPC protocol (generated)
├── load_balancer_pb2_grpc.py     # gRPC client stub (generated)
├── requirements.txt              # Python dependencies
├── start_client.bat              # Windows batch startup
├── start_client.ps1              # PowerShell startup script
└── README.md                     # This file
```

---

## 🔧 **Configuration**

### **Default Settings**
- **Server Address**: `192.168.1.100:50051`
- **Client ID**: Auto-generated UUID
- **Docker**: Auto-detected
- **Performance Scoring**: Based on CPU, RAM, GPU

### **Command Line Options**
```cmd
python ai_load_balancer_client.py --help

Options:
  --server TEXT     AI Load Balancer server address (Raspberry Pi IP)
  --client-id TEXT  Client ID (default: auto-generated)
  --test           Run in test mode
```

---

## 🐛 **Troubleshooting**

### **Connection Issues**
```cmd
# Test connection to Raspberry Pi
ping 192.168.1.100

# Check if port 50051 is accessible
telnet 192.168.1.100 50051
```

### **Python Issues**
```cmd
# Check Python version
python --version

# Reinstall requirements
pip install --upgrade -r requirements.txt
```

### **Docker Issues**
```cmd
# Check Docker status
docker --version
docker ps

# Restart Docker Desktop if needed
```

### **Performance Issues**
- **Low Performance Score**: Upgrade RAM or add GPU
- **Models Not Deploying**: Check system requirements
- **Slow Response**: Check network connection to Pi

---

## 📊 **Monitoring**

### **Client Logs**
The client displays:
- System specifications detected
- Connection status to Raspberry Pi
- Model deployment notifications
- Task execution progress
- Performance metrics

### **Performance Metrics**
- **CPU Score**: Based on cores and frequency
- **RAM Score**: Normalized to 32GB
- **GPU Score**: Based on VRAM (heavily weighted for AI)
- **Docker Bonus**: 20% boost if Docker available

---

## 🔄 **Updates**

To update the client:
```cmd
# Get latest files from the project
# Restart the client
start_client.bat [RPI_IP]
```

---

## 💡 **Tips for Best Performance**

### **Hardware Optimization**
- **Close unnecessary applications** before starting
- **Ensure adequate cooling** for sustained AI workloads
- **Use SSD storage** for faster model loading
- **Connect via Ethernet** for stable network

### **Docker Optimization**
- **Allocate sufficient resources** to Docker Desktop
- **Enable GPU support** in Docker settings
- **Clean up unused containers** regularly: `docker system prune`

### **Network Optimization**
- **Use 5GHz WiFi** or Ethernet connection
- **Ensure stable connection** to Raspberry Pi
- **Check firewall settings** if connection fails

---

## 🆘 **Support**

### **Common Error Messages**

**"Failed to connect to AI Load Balancer"**
- Check Raspberry Pi IP address
- Ensure load balancer server is running
- Verify network connectivity

**"Docker not available"**
- Install Docker Desktop for Windows
- Start Docker Desktop service
- Check Docker settings

**"Model deployment failed"**
- Check system requirements for the model
- Ensure sufficient RAM/GPU memory
- Verify Docker is running

---

**This client is optimized for Windows laptops and provides seamless integration with the Raspberry Pi AI Load Balancer system.**