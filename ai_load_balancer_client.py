#!/usr/bin/env python3
"""
AI Load Balancer Client for Windows Laptops
Handles AI model deployment and inference using Docker containers
"""

import grpc
import time
import threading
import psutil
import platform
import socket
import logging
import uuid
import json
import os
import sys
import subprocess
import docker
import requests
from typing import Dict, Any, Optional, List
import asyncio
from concurrent.futures import ThreadPoolExecutor

# Import generated gRPC files
import load_balancer_pb2
import load_balancer_pb2_grpc

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class DockerManager:
    """Manages Docker containers for AI models"""
    
    def __init__(self):
        self.client = None
        self.containers = {}  # container_name -> container_object
        self.model_endpoints = {}  # model_name -> endpoint_url
        self._init_docker()
    
    def _init_docker(self):
        """Initialize Docker client"""
        try:
            self.client = docker.from_env()
            # Test Docker connection
            self.client.ping()
            logger.info("✅ Docker client initialized successfully")
        except Exception as e:
            logger.error(f"❌ Failed to initialize Docker client: {e}")
            logger.error("Make sure Docker Desktop is installed and running")
            self.client = None
    
    def is_available(self) -> bool:
        """Check if Docker is available"""
        return self.client is not None
    
    def deploy_ai_model(self, model_name: str, deployment_request: dict) -> dict:
        """Deploy an AI model container"""
        if not self.client:
            return {
                "success": False,
                "message": "Docker not available"
            }
        
        try:
            container_name = deployment_request['container_name']
            docker_image = deployment_request['docker_image']
            
            logger.info(f"🤖 Deploying AI model: {model_name}")
            logger.info(f"🐳 Using Docker image: {docker_image}")
            
            # Pull the latest image
            logger.info(f"📥 Pulling Docker image: {docker_image}")
            try:
                self.client.images.pull(docker_image)
                logger.info("✅ Image pulled successfully")
            except Exception as e:
                logger.warning(f"Failed to pull image: {e}")
                logger.info("Continuing with existing image...")
            
            # Prepare volume mounts
            volumes = {}
            for volume_mount in deployment_request.get('volume_mounts', []):
                host_path = os.path.abspath(volume_mount['host_path'])
                os.makedirs(host_path, exist_ok=True)  # Create directory if it doesn't exist
                volumes[host_path] = {
                    'bind': volume_mount['container_path'],
                    'mode': volume_mount['mode']
                }
            
            # Prepare port mappings
            ports = {}
            exposed_ports = []
            for port_mapping in deployment_request.get('port_mappings', []):
                container_port = f"{port_mapping['container_port']}/{port_mapping.get('protocol', 'tcp')}"
                host_port = port_mapping['host_port']
                ports[container_port] = host_port
                exposed_ports.append(host_port)
            
            # Create and start container
            logger.info(f"🚀 Starting AI model container: {container_name}")
            container = self.client.containers.run(
                image=docker_image,
                name=container_name,
                ports=ports,
                volumes=volumes,
                environment=deployment_request.get('environment_vars', {}),
                detach=True,
                remove=False,
                mem_limit=f"{deployment_request.get('memory_limit_mb', 4096)}m",
                cpu_count=int(deployment_request.get('cpu_limit', 2)),
                network_mode=deployment_request.get('network_mode', 'bridge'),
                restart_policy={"Name": "unless-stopped"}
            )
            
            self.containers[container_name] = container
            
            # Wait for container to start
            logger.info("⏳ Waiting for container to start...")
            time.sleep(10)
            
            # Check container status
            container.reload()
            if container.status != 'running':
                raise Exception(f"Container failed to start. Status: {container.status}")
            
            # Execute setup commands if provided
            setup_commands = deployment_request.get('setup_commands', [])
            if setup_commands:
                logger.info("🔧 Running model setup commands...")
                for cmd in setup_commands:
                    logger.info(f"Executing: {cmd}")
                    try:
                        exec_result = container.exec_run(cmd, detach=False)
                        if exec_result.exit_code == 0:
                            logger.info(f"✅ Command successful: {cmd}")
                        else:
                            logger.warning(f"⚠️ Command failed: {cmd} - {exec_result.output.decode()}")
                    except Exception as e:
                        logger.warning(f"⚠️ Setup command failed: {cmd} - {e}")
            
            # Create endpoint URL
            local_ip = self._get_local_ip()
            endpoint_url = f"http://{local_ip}:{exposed_ports[0]}"
            self.model_endpoints[model_name] = endpoint_url
            
            logger.info(f"✅ AI model {model_name} deployed successfully!")
            logger.info(f"🌐 Model endpoint: {endpoint_url}")
            
            return {
                "success": True,
                "message": f"AI model {model_name} deployed successfully",
                "container_id": container.id,
                "endpoint_url": endpoint_url,
                "exposed_ports": exposed_ports
            }
            
        except Exception as e:
            logger.error(f"❌ Failed to deploy AI model {model_name}: {e}")
            return {
                "success": False,
                "message": f"AI model deployment failed: {e}",
                "container_id": "",
                "endpoint_url": "",
                "exposed_ports": []
            }
    
    def deploy_container(self, request) -> dict:
        """Deploy a generic Docker container (backward compatibility)"""
        return self.deploy_ai_model("generic", request)
    
    def get_container_status(self, container_name: str) -> dict:
        """Get status of a container"""
        try:
            if container_name in self.containers:
                container = self.containers[container_name]
                container.reload()
                
                # Get resource usage
                stats = container.stats(stream=False)
                cpu_usage = self._calculate_cpu_usage(stats)
                memory_usage = stats['memory_stats'].get('usage', 0) / (1024 * 1024)  # MB
                
                return {
                    "container_id": container.id,
                    "status": container.status,
                    "message": f"Container {container_name} is {container.status}",
                    "cpu_usage": cpu_usage,
                    "memory_usage_mb": memory_usage
                }
            else:
                return {
                    "container_id": "",
                    "status": "not_found",
                    "message": f"Container {container_name} not found",
                    "cpu_usage": 0.0,
                    "memory_usage_mb": 0.0
                }
        except Exception as e:
            return {
                "container_id": "",
                "status": "error",
                "message": f"Failed to get container status: {e}",
                "cpu_usage": 0.0,
                "memory_usage_mb": 0.0
            }
    
    def stop_container(self, container_name: str) -> dict:
        """Stop and remove a container"""
        try:
            if container_name in self.containers:
                container = self.containers[container_name]
                container.stop(timeout=10)
                container.remove()
                del self.containers[container_name]
                
                # Remove from model endpoints
                for model_name, endpoint in list(self.model_endpoints.items()):
                    if container_name in endpoint:
                        del self.model_endpoints[model_name]
                
                logger.info(f"✅ Container {container_name} stopped and removed")
                return {
                    "success": True,
                    "message": f"Container {container_name} stopped successfully"
                }
            else:
                return {
                    "success": False,
                    "message": f"Container {container_name} not found"
                }
        except Exception as e:
            logger.error(f"Failed to stop container {container_name}: {e}")
            return {
                "success": False,
                "message": f"Failed to stop container: {e}"
            }
    
    def _calculate_cpu_usage(self, stats: dict) -> float:
        """Calculate CPU usage percentage from Docker stats"""
        try:
            cpu_delta = stats['cpu_stats']['cpu_usage']['total_usage'] - \
                       stats['precpu_stats']['cpu_usage']['total_usage']
            system_delta = stats['cpu_stats']['system_cpu_usage'] - \
                          stats['precpu_stats']['system_cpu_usage']
            
            if system_delta > 0:
                cpu_usage = (cpu_delta / system_delta) * 100.0
                return round(cpu_usage, 2)
        except (KeyError, ZeroDivisionError):
            pass
        return 0.0
    
    def _get_local_ip(self) -> str:
        """Get local IP address"""
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                s.connect(("8.8.8.8", 80))
                return s.getsockname()[0]
        except Exception:
            return "127.0.0.1"
    
    def cleanup_all_containers(self):
        """Clean up all managed containers"""
        for container_name, container in list(self.containers.items()):
            try:
                container.stop(timeout=5)
                container.remove()
                logger.info(f"Cleaned up container: {container_name}")
            except Exception as e:
                logger.error(f"Failed to cleanup container {container_name}: {e}")
        
        self.containers.clear()
        self.model_endpoints.clear()

class AILoadBalancerClient:
    """AI Load Balancer Client for Windows Laptops"""
    
    def __init__(self, server_address: str = "192.168.1.100:50051", client_id: str = None):
        self.server_address = server_address
        self.client_id = client_id or str(uuid.uuid4())
        self.channel = None
        self.stub = None
        self.docker_manager = DockerManager()
        self._running = False
        self._heartbeat_thread = None
        self._task_listener_thread = None
        self.llm_process = None
        
    def get_system_specs(self):
        """Get current system specifications with AI capabilities"""
        try:
            # Get CPU information
            cpu_count = psutil.cpu_count(logical=False)
            cpu_freq = psutil.cpu_freq()
            cpu_frequency = cpu_freq.current / 1000 if cpu_freq else 2.0
            
            # Get memory information
            memory = psutil.virtual_memory()
            ram_gb = memory.total // (1024**3)
            
            # Get GPU information
            gpu_info = self._get_gpu_info()
            gpu_memory_gb = self._get_gpu_memory()
            
            # Get OS information
            os_info = f"{platform.system()} {platform.release()}"
            
            # Calculate AI-focused performance score
            performance_score = self._calculate_ai_performance_score(
                cpu_count, cpu_frequency, ram_gb, gpu_memory_gb
            )
            
            return load_balancer_pb2.SystemSpecs(
                cpu_cores=cpu_count,
                cpu_frequency_ghz=cpu_frequency,
                ram_gb=ram_gb,
                gpu_info=gpu_info,
                gpu_memory_gb=gpu_memory_gb,
                os_info=os_info,
                performance_score=performance_score
            )
            
        except Exception as e:
            logger.error(f"Error getting system specs: {e}")
            return load_balancer_pb2.SystemSpecs(
                cpu_cores=4,
                cpu_frequency_ghz=2.0,
                ram_gb=8,
                gpu_info="Unknown",
                gpu_memory_gb=0.0,
                os_info=platform.system(),
                performance_score=10.0
            )
    
    def _get_gpu_info(self) -> str:
        """Get GPU information for Windows"""
        try:
            result = subprocess.run(
                ['wmic', 'path', 'win32_VideoController', 'get', 'name'],
                capture_output=True, text=True, timeout=5
            )
            if result.returncode == 0:
                lines = result.stdout.strip().split('\n')
                gpu_names = [line.strip() for line in lines[1:] if line.strip()]
                return ', '.join(gpu_names) if gpu_names else "Unknown GPU"
            
            return "GPU Detection Not Available"
            
        except Exception as e:
            logger.warning(f"Could not detect GPU: {e}")
            return "Unknown GPU"
    
    def _get_gpu_memory(self) -> float:
        """Get GPU memory in GB"""
        try:
            # Estimate based on GPU name for Windows
            gpu_info = self._get_gpu_info().lower()
            if "rtx 4090" in gpu_info:
                return 24.0
            elif "rtx 4080" in gpu_info:
                return 16.0
            elif "rtx 4070" in gpu_info:
                return 12.0
            elif "rtx 3090" in gpu_info:
                return 24.0
            elif "rtx 3080" in gpu_info:
                return 10.0
            elif "rtx" in gpu_info or "gtx" in gpu_info:
                return 8.0
            
            return 0.0
            
        except Exception:
            return 0.0
    
    def _calculate_ai_performance_score(self, cpu_cores: int, cpu_freq: float, ram_gb: int, gpu_memory_gb: float) -> float:
        """Calculate AI-focused performance score"""
        # AI workloads are heavily GPU-dependent
        cpu_score = cpu_cores * cpu_freq * 0.2
        ram_score = min(ram_gb / 32.0, 1.0) * 10 * 0.3  # Normalize to 32GB
        gpu_score = min(gpu_memory_gb / 24.0, 1.0) * 10 * 0.5  # Normalize to 24GB
        
        total_score = cpu_score + ram_score + gpu_score
        
        # Bonus for Docker availability
        if self.docker_manager.is_available():
            total_score *= 1.2
        
        return total_score
    
    def connect(self) -> bool:
        """Connect to the AI load balancer server"""
        try:
            self.channel = grpc.insecure_channel(self.server_address)
            self.stub = load_balancer_pb2_grpc.LoadBalancerStub(self.channel)
            
            # Test connection
            response = self.stub.HealthCheck(load_balancer_pb2.Empty())
            if response.healthy:
                logger.info(f"🔗 Connected to AI Load Balancer at {self.server_address}")
                return True
            else:
                logger.error("AI Load Balancer health check failed")
                return False
                
        except Exception as e:
            logger.error(f"Failed to connect to AI Load Balancer: {e}")
            return False
    
    def register(self) -> bool:
        """Register this client with the AI load balancer"""
        try:
            specs = self.get_system_specs()
            hostname = socket.gethostname()
            ip_address = self._get_local_ip()
            
            client_info = load_balancer_pb2.ClientInfo(
                client_id=self.client_id,
                hostname=hostname,
                ip_address=ip_address,
                specs=specs
            )
            
            response = self.stub.RegisterClient(client_info)
            
            if response.success:
                self.client_id = response.assigned_id
                logger.info(f"✅ Successfully registered as AI client {self.client_id}")
                logger.info(f"🎯 AI Performance score: {specs.performance_score:.2f}")
                logger.info(f"🐳 Docker available: {self.docker_manager.is_available()}")
                logger.info(f"🖥️ GPU: {specs.gpu_info} ({specs.gpu_memory_gb}GB)")
                return True
            else:
                logger.error(f"Registration failed: {response.message}")
                return False
                
        except Exception as e:
            logger.error(f"Error during registration: {e}")
            return False
    
    def _get_local_ip(self) -> str:
        """Get local IP address"""
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                s.connect(("8.8.8.8", 80))
                return s.getsockname()[0]
        except Exception:
            return "127.0.0.1"
    
    def start_heartbeat(self):
        """Start heartbeat thread"""
        def heartbeat_loop():
            while self._running:
                try:
                    response = self.stub.HealthCheck(load_balancer_pb2.Empty())
                    if not response.healthy:
                        logger.warning("Load balancer reported unhealthy status")
                    time.sleep(30)
                except Exception as e:
                    logger.error(f"Heartbeat failed: {e}")
                    time.sleep(5)
        
        self._heartbeat_thread = threading.Thread(target=heartbeat_loop, daemon=True)
        self._heartbeat_thread.start()
        logger.info("💓 Heartbeat thread started")
    
    def start_task_listener(self):
        """Start task listener for AI workloads"""
        def task_listener():
            logger.info("👂 Task listener started (ready for AI workloads)")
            while self._running:
                # In a real implementation, this would listen for streaming tasks
                time.sleep(10)
        
        self._task_listener_thread = threading.Thread(target=task_listener, daemon=True)
        self._task_listener_thread.start()
    
    def start_http_api_server(self):
        """Start HTTP API server to receive deployment requests"""
        from http.server import HTTPServer, BaseHTTPRequestHandler
        import json
        
        class DeploymentHandler(BaseHTTPRequestHandler):
            def do_POST(self):
                if self.path == '/deploy':
                    try:
                        content_length = int(self.headers['Content-Length'])
                        post_data = self.rfile.read(content_length)
                        request_data = json.loads(post_data.decode('utf-8'))
                        
                        if request_data.get('action') == 'deploy_model':
                            model_name = request_data.get('model_name')
                            deployment_config = request_data.get('deployment_config')
                            
                            logger.info(f"🚀 Received deployment request for {model_name}")
                            
                            # Deploy the model using Docker manager
                            result = self.server.client_instance.docker_manager.deploy_ai_model(
                                model_name, deployment_config
                            )
                            
                            # Send response
                            self.send_response(200)
                            self.send_header('Content-type', 'application/json')
                            self.end_headers()
                            self.wfile.write(json.dumps(result).encode('utf-8'))
                            
                        else:
                            self.send_response(400)
                            self.send_header('Content-type', 'application/json')
                            self.end_headers()
                            self.wfile.write(json.dumps({"error": "Unknown action"}).encode('utf-8'))
                            
                    except Exception as e:
                        logger.error(f"Deployment request error: {e}")
                        self.send_response(500)
                        self.send_header('Content-type', 'application/json')
                        self.end_headers()
                        self.wfile.write(json.dumps({"error": str(e)}).encode('utf-8'))
                else:
                    self.send_response(404)
                    self.end_headers()
            
            def log_message(self, format, *args):
                # Suppress default HTTP server logging
                pass
        
        def start_server():
            try:
                server = HTTPServer(('0.0.0.0', 8080), DeploymentHandler)
                server.client_instance = self  # Pass client instance to handler
                logger.info("🌐 HTTP API server started on port 8080")
                server.serve_forever()
            except Exception as e:
                logger.error(f"Failed to start HTTP API server: {e}")
        
        api_thread = threading.Thread(target=start_server, daemon=True)
        api_thread.start()
    
    def handle_model_deployment_requests(self):
        """Handle incoming model deployment requests from server"""
        logger.info("🎯 Ready to receive model deployment requests...")
        
        # In a real implementation, this would listen for gRPC streaming requests
        # For now, we'll simulate being ready for deployments
        while self._running:
            try:
                # Check for deployment requests (this would be a gRPC stream in production)
                time.sleep(5)
                
                # Simulate checking for pending deployments
                # In production, the server would send deployment requests via gRPC
                
            except Exception as e:
                logger.error(f"Error in deployment handler: {e}")
                time.sleep(10)
    
    def deploy_model_from_request(self, model_name: str, deployment_config: dict) -> dict:
        """Deploy a model based on server request"""
        logger.info(f"🚀 Deploying model: {model_name}")
        
        try:
            # Deploy the model using Docker manager
            result = self.docker_manager.deploy_ai_model(model_name, deployment_config)
            
            if result['success']:
                logger.info(f"✅ Model {model_name} deployed successfully!")
                logger.info(f"🌐 Endpoint: {result['endpoint_url']}")
                
                # Notify server of successful deployment (in production)
                # This would be a gRPC call back to the server
                
            return result
            
        except Exception as e:
            logger.error(f"❌ Failed to deploy model {model_name}: {e}")
            return {
                "success": False,
                "message": f"Deployment failed: {e}",
                "endpoint_url": "",
                "container_id": ""
            }
    
    def test_ai_models(self):
        """Test AI model capabilities and demonstrate deployment"""
        logger.info("🧪 Testing AI model capabilities...")
        
        # Test available models
        try:
            response = self.stub.GetAvailableModels(load_balancer_pb2.Empty())
            logger.info(f"📋 Available models: {len(response.models)}")
            for model in response.models:
                logger.info(f"  - {model.model_name} ({model.model_type}): {model.status}")
                if model.status == "running":
                    logger.info(f"    🌐 Endpoint: {model.endpoint_url}")
                    logger.info(f"    🖥️ Client: {model.client_id}")
        except Exception as e:
            logger.error(f"Failed to get available models: {e}")
        
        # Test model deployment capability
        logger.info("\n🚀 Testing model deployment capability...")
        
        # Get available models from server first
        try:
            available_response = self.stub.GetAvailableModels(load_balancer_pb2.Empty())
            available_models = [model.model_name for model in available_response.models]
            logger.info(f"📋 Server has {len(available_models)} available models: {available_models}")
            
            # Test with actual available models
            test_models = available_models[:2] if available_models else ["llama3.2:1b"]
        except Exception as e:
            logger.warning(f"Could not get available models: {e}")
            # Fallback to common models
            test_models = ["llama3.2:1b", "tinyllama"]
        
        for model_name in test_models:
            try:
                # Request model deployment
                deploy_request = load_balancer_pb2.ModelDeploymentRequest(
                    model_name=model_name,
                    model_type="ollama"
                )
                
                logger.info(f"📤 Requesting deployment of {model_name}...")
                deploy_response = self.stub.DeployModel(deploy_request)
                
                if deploy_response.success:
                    logger.info(f"✅ {model_name} deployment initiated!")
                    logger.info(f"🌐 Endpoint: {deploy_response.endpoint_url}")
                    logger.info(f"🐳 Container: {deploy_response.container_id}")
                else:
                    logger.warning(f"⚠️ {model_name} deployment failed: {deploy_response.message}")
                    
            except Exception as e:
                logger.error(f"Failed to request deployment of {model_name}: {e}")
        
        # Test AI inference with available models
        logger.info("\n🤖 Testing AI inference...")
        
        # Use actual available models for testing
        try:
            available_response = self.stub.GetAvailableModels(load_balancer_pb2.Empty())
            available_models = [model.model_name for model in available_response.models if model.model_name]
            
            if available_models:
                test_requests = []
                for model_name in available_models[:2]:  # Test first 2 available models
                    test_requests.append({
                        "model_name": model_name,
                        "prompt": "What are the best practices for organic farming and sustainable agriculture?",
                        "parameters": {"temperature": "0.7", "max_tokens": "150"}
                    })
            else:
                # Fallback test requests
                test_requests = [
                    {
                        "model_name": "llama3.2:1b",
                        "prompt": "What are the best practices for organic farming?",
                        "parameters": {"temperature": "0.7", "max_tokens": "150"}
                    }
                ]
        except Exception as e:
            logger.warning(f"Could not get models for testing: {e}")
            test_requests = [
                {
                    "model_name": "llama3.2:1b",
                    "prompt": "What are the best practices for organic farming?",
                    "parameters": {"temperature": "0.7", "max_tokens": "150"}
                }
            ]
        
        for test_req in test_requests:
            try:
                ai_request = load_balancer_pb2.AIRequest(
                    request_id=str(uuid.uuid4()),
                    model_name=test_req["model_name"],
                    prompt=test_req["prompt"],
                    parameters=test_req["parameters"],
                    input_type="text"
                )
                
                logger.info(f"🤖 Testing {test_req['model_name']} inference...")
                response = self.stub.ProcessAIRequest(ai_request)
                
                if response.success:
                    logger.info(f"✅ {test_req['model_name']}: {response.response_text[:100]}...")
                    logger.info(f"⏱️ Processing time: {response.processing_time:.2f}s")
                    logger.info(f"🖥️ Processed by client: {response.client_id}")
                else:
                    logger.warning(f"❌ {test_req['model_name']}: {response.response_text}")
                    
            except Exception as e:
                logger.error(f"Failed to test {test_req['model_name']}: {e}")
        
        # Show current Docker containers
        if self.docker_manager.is_available():
            logger.info("\n🐳 Current AI model containers:")
            for model_name, endpoint in self.docker_manager.model_endpoints.items():
                logger.info(f"  - {model_name}: {endpoint}")
            
            if not self.docker_manager.model_endpoints:
                logger.info("  No models currently deployed on this client")
    
    def check_llm_assignment(self):
        """Check if this client has been assigned an LLM model"""
        try:
            logger.info("🔍 Checking for LLM model assignment...")
            
            # For now, we'll determine assignment based on client specs
            specs = self.get_system_specs()
            
            # Simple assignment logic based on performance score
            if specs.performance_score >= 80:
                assigned_model = "dhenu2-llama3.1-8b"
                model_script = "llama8B.py"
                port = 7863
            elif specs.performance_score >= 60:
                assigned_model = "dhenu2-llama3.2-3b"
                model_script = "llama3B.py"
                port = 7862
            else:
                assigned_model = "dhenu2-llama3.2-1b"
                model_script = "llama1B.py"
                port = 7861
            
            logger.info(f"🎯 Assigned LLM model: {assigned_model}")
            logger.info(f"📝 Model script: {model_script}")
            logger.info(f"🌐 Port: {port}")
            
            # Start the LLM model server
            self.start_llm_model(assigned_model, model_script, port)
            
        except Exception as e:
            logger.error(f"❌ LLM assignment check failed: {e}")
    
    def start_llm_model(self, model_name: str, script_name: str, port: int):
        """Start the assigned LLM model server"""
        try:
            logger.info(f"🚀 Starting {model_name} server on port {port}...")
            
            # Check if script exists
            script_path = os.path.join("llm_models", script_name)
            if not os.path.exists(script_path):
                logger.warning(f"⚠️ LLM script not found: {script_path}")
                logger.info("💡 Please ensure LLM model scripts are in the llm_models/ directory")
                return
            
            # Set environment variables
            env = os.environ.copy()
            env['GRADIO_PORT'] = str(port)
            env['MODEL_NAME'] = model_name
            
            # Start the model server in a separate thread
            def run_model():
                try:
                    import subprocess
                    logger.info(f"🔄 Launching {script_name}...")
                    
                    # Run the Python script
                    process = subprocess.Popen([
                        sys.executable, script_path
                    ], env=env, cwd=os.getcwd())
                    
                    # Store process for cleanup
                    self.llm_process = process
                    
                    logger.info(f"✅ {model_name} server started (PID: {process.pid})")
                    logger.info(f"🌐 Access at: http://localhost:{port}")
                    
                    # Wait for process to complete
                    process.wait()
                    
                except Exception as e:
                    logger.error(f"❌ Failed to start {model_name}: {e}")
            
            # Start in background thread
            model_thread = threading.Thread(target=run_model, daemon=True)
            model_thread.start()
            
            # Give it time to start
            time.sleep(5)
            
            logger.info(f"🎉 {model_name} is now available for inference!")
            
        except Exception as e:
            logger.error(f"❌ Failed to start LLM model: {e}")
    
    def run(self):
        """Main client run loop"""
        logger.info(f"🚀 Starting AI Load Balancer Client {self.client_id}")
        
        # Display system information
        specs = self.get_system_specs()
        logger.info("🖥️ System Specifications:")
        logger.info(f"  CPU: {specs.cpu_cores} cores @ {specs.cpu_frequency_ghz:.2f} GHz")
        logger.info(f"  RAM: {specs.ram_gb} GB")
        logger.info(f"  GPU: {specs.gpu_info} ({specs.gpu_memory_gb} GB)")
        logger.info(f"  OS: {specs.os_info}")
        logger.info(f"  AI Performance Score: {specs.performance_score:.2f}")
        logger.info(f"  Docker Available: {self.docker_manager.is_available()}")
        
        # Connect to server
        if not self.connect():
            logger.error("❌ Failed to connect to AI Load Balancer server")
            logger.error("💡 Make sure the Raspberry Pi server is running and accessible")
            return
        
        # Register with server
        if not self.register():
            logger.error("❌ Failed to register with AI Load Balancer server")
            return
        
        self._running = True
        
        # Start background threads
        self.start_heartbeat()
        self.start_task_listener()
        self.start_http_api_server()
        
        # Test AI capabilities
        self.test_ai_models()
        
        # Check for LLM model assignment
        self.check_llm_assignment()
        
        try:
            logger.info("🎯 AI Client ready for model deployment and inference tasks")
            logger.info("Press Ctrl+C to shutdown...")
            
            while self._running:
                time.sleep(10)
                
        except KeyboardInterrupt:
            logger.info("Received keyboard interrupt")
        finally:
            self.disconnect()
    
    def disconnect(self):
        """Disconnect from the load balancer"""
        logger.info("🔌 Disconnecting from AI Load Balancer...")
        self._running = False
        
        # Clean up containers
        self.docker_manager.cleanup_all_containers()
        
        # Clean up LLM process
        if hasattr(self, 'llm_process') and self.llm_process:
            try:
                logger.info("🛑 Stopping LLM model server...")
                self.llm_process.terminate()
                self.llm_process.wait(timeout=10)
                logger.info("✅ LLM model server stopped")
            except Exception as e:
                logger.warning(f"⚠️ Error stopping LLM process: {e}")
        
        if self._heartbeat_thread:
            self._heartbeat_thread.join(timeout=5)
        
        if self._task_listener_thread:
            self._task_listener_thread.join(timeout=5)
        
        if self.channel:
            self.channel.close()
            
        logger.info("✅ Disconnected from AI Load Balancer")

def main():
    """Main function"""
    import argparse
    
    parser = argparse.ArgumentParser(description='AI Load Balancer Client for Windows')
    parser.add_argument('--server', default='192.168.1.100:50051',
                       help='AI Load Balancer server address (Raspberry Pi IP)')
    parser.add_argument('--client-id', default=None,
                       help='Client ID (default: auto-generated)')
    parser.add_argument('--test', action='store_true',
                       help='Run in test mode')
    
    args = parser.parse_args()
    
    client = AILoadBalancerClient(args.server, args.client_id)
    
    if args.test:
        logger.info("🧪 Running in test mode")
        client.test_ai_models()
    else:
        client.run()

if __name__ == "__main__":
    main()