# SmaugNode - Remote GPU Compute Service

**A clean, focused remote compute service for Smaug GPU workstation integration with Nexus orchestration.**

---

## 🎯 Project Purpose

SmaugNode is the **remote compute service** that runs on Smaug (your Ubuntu GPU workstation) to provide:
- GPU-accelerated inference and training
- Remote task execution for Anna/Nexus systems
- Foundation for unified multi-objective model development
- Bridge between local orchestration (Mac Mini) and GPU compute (Smaug)

## 🏗️ Architecture Overview

```
Mac Mini (Orchestrator)           Smaug (Compute Node)
┌─────────────────────┐          ┌─────────────────────┐
│ Nexus_3             │◄────────►│ SmaugNode Service   │
│ - Task orchestration│   HTTP   │ - GPU inference     │
│ - Anna_2 organs     │   API    │ - Model training    │
│ - Decision making   │          │ - Shell execution   │
└─────────────────────┘          └─────────────────────┘
```

## 📁 Project Structure

```
SmaugNode/
├── README.md                 # This file
├── DEVELOPMENT_NOTES.md      # Key info for development
├── ARCHITECTURE.md           # Detailed system design
├── requirements.txt          # Python dependencies
├── setup.sh                  # Installation script
├── run.py                    # Main service entry point
├── config/
│   ├── service_config.yaml   # Service configuration
│   └── model_config.yaml     # Model configurations
├── src/
│   ├── __init__.py
│   ├── service.py            # Main FastAPI service
│   ├── tasks/                # Task execution modules
│   │   ├── __init__.py
│   │   ├── gpu_inference.py  # GPU inference tasks
│   │   ├── model_training.py # Training tasks
│   │   ├── shell_executor.py # Shell command execution
│   │   └── anna_unified.py   # Future unified model
│   ├── models/               # Data models
│   │   ├── __init__.py
│   │   ├── requests.py       # Request/response models
│   │   └── system_info.py    # System information models
│   └── utils/
│       ├── __init__.py
│       ├── gpu_utils.py      # GPU utilities
│       ├── system_monitor.py # System monitoring
│       └── logging_config.py # Logging setup
├── tests/
│   ├── test_service.py       # Service tests
│   ├── test_gpu_tasks.py     # GPU task tests
│   └── integration/          # Integration tests
└── scripts/
    ├── install_dependencies.sh
    ├── start_service.sh
    ├── stop_service.sh
    └── health_check.sh
```

## 🚀 Quick Start

### Prerequisites
- Python 3.8+
- [uv](https://github.com/astral-sh/uv) (for fast package management)
- NVIDIA GPU with CUDA (on Smaug)
- Ollama (for GPU inference)

### Install uv (if not already installed)
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### On Smaug:
```bash
# 1. Copy project to Smaug
scp -r SmaugNode/ bard@192.168.12.174:~/Code/

# 2. SSH to Smaug
ssh bard@192.168.12.174

# 3. Setup and start (using uv)
cd ~/Code/SmaugNode
chmod +x setup.sh
./setup.sh
uv run python run.py
```

### Local Development:
```bash
# Setup with uv
./setup.sh  # This will install uv if needed

# Or use make commands
make install    # Install dependencies
make run        # Start service
make test       # Run tests
make deploy     # Deploy to Smaug
```

### From Mac Mini:
```bash
# Test connection
curl http://192.168.12.174:8200/health

# Submit task
curl -X POST http://192.168.12.174:8200/tasks \
  -H "Content-Type: application/json" \
  -d '{"task_type": "gpu_inference", "prompt": "Hello from Nexus!"}'
```

## 🔑 Key Integration Points

### 1. Nexus Integration
- **Health checks**: `GET /health` - System status and capabilities
- **Task submission**: `POST /tasks` - Execute compute tasks
- **Task status**: `GET /tasks/{id}` - Monitor task progress
- **System info**: `GET /system` - Detailed system information

### 2. Anna Integration
- **Unified model endpoint**: `/tasks` with `task_type: "anna_inference"`
- **Organ simulation**: Route to appropriate model based on organ type
- **Temporal coordination**: Future integration with phase-based processing

### 3. Future Development
- **Multi-objective training**: Foundation for unified Anna model
- **Distributed coordination**: Scale to multiple GPU nodes
- **Real-time streaming**: WebSocket support for long-running tasks

## 📋 Current Capabilities

✅ **Implemented:**
- FastAPI service with health checks
- GPU inference via Ollama
- Python script execution
- Shell command execution
- System monitoring and resource reporting

🚧 **In Development:**
- Model training pipeline
- Anna unified model integration
- Advanced task queuing
- Resource management

🔮 **Planned:**
- Multi-objective model training
- Temporal coordination integration
- Real-time result streaming
- Auto-scaling capabilities

## 🔧 Configuration

### Service Config (`config/service_config.yaml`)
```yaml
service:
  host: "0.0.0.0"
  port: 8200
  workers: 1
  
gpu:
  memory_fraction: 0.8
  allow_growth: true
  
tasks:
  max_concurrent: 4
  timeout_seconds: 300
  
logging:
  level: "INFO"
  format: "json"
```

### Model Config (`config/model_config.yaml`)
```yaml
models:
  default_language: "llama3.1:latest"
  default_reasoning: "llama3.1:latest"
  unified_anna: "anna_unified_7b"  # Future
  
inference:
  default_temperature: 0.7
  max_tokens: 512
  batch_size: 1
```

## 🔗 API Reference

### Health Check
```http
GET /health
```
Returns system status, GPU info, available models, and capabilities.

### Submit Task
```http
POST /tasks
Content-Type: application/json

{
  "task_id": "unique_id",
  "task_type": "gpu_inference|python_script|shell_command|model_training",
  "description": "Human readable description",
  "parameters": {
    "model": "llama3.1:latest",
    "prompt": "Your prompt here",
    "temperature": 0.7
  }
}
```

### Get Task Status
```http
GET /tasks/{task_id}
```

### System Information
```http
GET /system/info
```

## 🛠️ Development Workflow

1. **Local Development**: Develop on Mac Mini, test basic functionality
2. **Deploy to Smaug**: Copy code and test on actual GPU hardware
3. **Integration Testing**: Test with Nexus orchestration
4. **Performance Tuning**: Optimize for Smaug's specific hardware

## 📝 Development Notes

See `DEVELOPMENT_NOTES.md` for:
- System requirements and dependencies
- Known issues and workarounds  
- Performance optimization tips
- Integration details with existing systems
- Roadmap for unified model development

## 🎯 Success Metrics

- **Response Time**: < 2s for inference tasks
- **Throughput**: > 50 tokens/sec for text generation
- **Reliability**: 99%+ uptime
- **Resource Usage**: < 80% GPU memory utilization
- **Integration**: Seamless Nexus coordination

---

**SmaugNode: Clean, focused, and ready for the unified AI future.**
