# SmaugNode Integration Engineering Specification

**Document Version:** 1.0  
**Date:** January 2025  
**Authors:** Development Team  
**Status:** Draft for Review  

---

## 1. Executive Summary

This specification outlines the integration of Smaug GPU workstation as a remote compute node within the existing AI orchestration ecosystem. The goal is to extend the current local system architecture to leverage distributed GPU resources while maintaining centralized orchestration and decision-making capabilities.

### 1.1 Objectives
- Extend Nexus_3 orchestration to support remote GPU compute nodes
- Provide foundation for unified multi-objective model development
- Replace current "mixture of experts" approach with distributed compute architecture
- Maintain existing Claude integration and MCP protocol support

### 1.2 Success Criteria
- Successful remote task execution on Smaug GPU hardware
- Seamless integration with existing Nexus_3 MCP interface
- <30 second response time for typical inference tasks
- >95% system availability during development phase

---

## 2. Current System Architecture

### 2.1 Existing Components

#### 2.1.1 Cortex_2 (Knowledge & Memory)
- **Location:** Local system
- **Purpose:** Knowledge graph and memory management
- **Interface:** REST API (http://localhost:8000)
- **Capabilities:**
  - Context analysis and knowledge retrieval
  - Memory storage and consolidation
  - Graph-based knowledge representation
- **Status:** Operational, integrated with Nexus_3

#### 2.1.2 Nexus_3 (Orchestration System)
- **Location:** Mac Mini (http://localhost:8100)
- **Purpose:** AI service orchestration and task management
- **Interface:** 
  - REST API for direct access
  - MCP server for Claude integration
- **Current Capabilities:**
  - Local task execution via execution queue
  - Module loading and management
  - Cortex_2 integration
  - Health monitoring and status reporting
- **Architecture:**
  ```
  Nexus_3/
  ├── src/nexus/
  │   ├── app.py              # FastAPI application
  │   ├── services/
  │   │   ├── task_manager.py     # Local task management
  │   │   ├── execution_queue.py  # Local execution
  │   │   └── cortex_client.py    # Cortex integration
  │   └── modules/            # Hot-swappable modules
  ```

#### 2.1.3 Anna_2 (Temporal Intelligence - Current Implementation)
- **Location:** Local system (/Users/bard/Code/Anna_2)
- **Purpose:** Multi-organ temporal intelligence simulation
- **Current State:** "Mixture of experts" using separate Ollama models
- **Architecture:**
  ```
  Anna_2/
  ├── src/anna/
  │   ├── organs/
  │   │   ├── o1_language/     # Language processing
  │   │   ├── o2_knowledge/    # Knowledge retrieval  
  │   │   ├── o3_integration/  # Multi-modal integration
  │   │   ├── o4_reasoning/    # Abstract reasoning
  │   │   └── o5_global_critic/ # Global evaluation
  │   └── core/
  │       └── temporal_coordination.py # Oscillatory coordination
  ```
- **Issues:** 
  - Temporal coordination not connected to actual processing
  - Overhead without performance benefits
  - Complex microservices architecture for simple model calls
  - Lacks genuine multi-objective optimization

### 2.2 Current Data Flow

```mermaid
graph LR
    A[Claude] -->|MCP| B[Nexus_3]
    B -->|REST| C[Cortex_2]
    B -->|Local Queue| D[Anna_2 Organs]
    D -->|Redis| E[Temporal Coordination]
    B -->|Module System| F[Local Executors]
```

### 2.3 Current Limitations
- **GPU Resources:** No dedicated GPU compute available locally
- **Scalability:** All processing confined to Mac Mini hardware
- **Model Development:** Cannot train or run large models efficiently
- **Architecture Complexity:** Anna_2 adds overhead without genuine benefits
- **Resource Utilization:** Underutilized distributed computing potential

---

## 3. Smaug Infrastructure

### 3.1 Hardware Specifications
- **System:** Ubuntu workstation
- **Network Address:** 192.168.12.174
- **GPU:** NVIDIA GPU with CUDA support (confirmed via nvidia-smi)
- **Connectivity:** SSH access, Samba file sharing configured
- **Services:** Redis, Docker, Ollama pre-installed and operational

### 3.2 Current Software Stack
- **OS:** Ubuntu with NVIDIA drivers
- **Python:** Python 3.x with pip and venv
- **AI Stack:** Ollama with model support
- **Containerization:** Docker with nvidia-container-toolkit
- **Database:** Redis server
- **Network:** SSH server, Samba shares configured

### 3.3 Network Configuration
- **SSH Access:** `ssh bard@192.168.12.174`
- **Samba Share:** `smb://192.168.12.174/Code`
- **Firewall:** Configured for local network access
- **Connectivity:** Stable local network connection confirmed

---

## 4. Proposed SmaugNode Architecture

### 4.1 System Design Overview

```mermaid
graph TB
    subgraph "Mac Mini (Orchestrator)"
        A[Claude] -->|MCP| B[Nexus_3 Extended]
        B -->|REST| C[Cortex_2]
        B -->|HTTP Client| D[SmaugNode Client]
    end
    
    subgraph "Smaug (Compute Node)"
        D -->|HTTP/REST| E[SmaugNode Service]
        E --> F[GPU Inference]
        E --> G[Model Training]
        E --> H[System Monitoring]
    end
    
    subgraph "Local Services"
        B --> I[Local Execution Queue]
        B --> J[Module System]
    end
```

### 4.2 SmaugNode Service Architecture

#### 4.2.1 Core Service Design
- **Framework:** FastAPI (Python async web framework)
- **Port:** 8200 (avoid conflicts with existing services)
- **Protocol:** HTTP/REST API
- **Authentication:** JWT-based authentication with secure token management
- **Deployment:** Python virtual environment with systemd service

#### 4.2.2 API Specification

##### Health and Status Endpoints
```http
GET /health
Response: {
  "status": "healthy",
  "hostname": "smaug",
  "capabilities": ["gpu_inference", "model_training", "python_execution"],
  "resources": {
    "gpu_memory_total_mb": 16384,
    "gpu_memory_free_mb": 12288,
    "cpu_cores": 16
  },
  "services": {
    "ollama_available": true,
    "models": ["llama3.1:latest", "..."]
  }
}

GET /system/info
Response: {
  "system": {...},
  "storage": {...},
  "memory": {...},
  "gpu": {...}
}
```

##### Task Execution Endpoints
```http
POST /tasks
Request: {
  "task_id": "unique_identifier",
  "task_type": "gpu_inference|python_script|shell_command|model_training",
  "description": "Human readable description",
  "parameters": {
    "model": "llama3.1:latest",
    "prompt": "Your prompt here",
    "temperature": 0.7,
    "max_tokens": 512
  },
  "priority": 5,
  "timeout_seconds": 300
}

Response (Synchronous - estimated duration < 25s): {
  "task_id": "unique_identifier",
  "status": "completed|failed",
  "result": {...},
  "error": null,
  "processing_time": 2.34,
  "metadata": {...}
}

Response (Asynchronous - long-running tasks): 
HTTP 202 Accepted
{
  "task_id": "unique_identifier", 
  "status": "running",
  "estimated_duration": 180,
  "message": "Task submitted for asynchronous execution"
}

GET /tasks/{task_id}
Response: {...} // Full task status and results

DELETE /tasks/{task_id}
Response: {
  "task_id": "unique_identifier",
  "status": "cancelled",
  "message": "Task cancelled successfully"
}
```

#### 4.2.3 Task Types

##### GPU Inference Tasks
- **Purpose:** Run inference using Ollama on GPU
- **Parameters:** model, prompt, temperature, max_tokens
- **Expected Duration:** 1-30 seconds
- **Resource Usage:** GPU memory, CUDA cores

##### Python Script Execution
- **Purpose:** Run custom Python code for training/analysis
- **Parameters:** script, args, working_directory, environment
- **Expected Duration:** Variable (seconds to hours)
- **Resource Usage:** CPU, memory, potentially GPU

##### Model Training Tasks (Future)
- **Purpose:** Train unified multi-objective models
- **Parameters:** model_config, training_data_path, hyperparameters
- **Expected Duration:** Hours to days
- **Resource Usage:** Heavy GPU, memory, storage
- **Data Handling:** Large datasets transferred via shared network path (Samba). API payload references shared volume paths rather than embedding data directly.

##### Shell Command Execution (Restricted)
- **Purpose:** System administration and utility commands
- **Parameters:** script_name, args, working_directory
- **Security:** Restricted to pre-defined scripts in `/opt/smaugnode/scripts/` directory
- **Validation:** Whitelist-based execution for security
- **Expected Duration:** Seconds to minutes
- **Resource Usage:** CPU, memory, filesystem

### 4.3 Nexus_3 Extensions

#### 4.3.1 Remote Service Client
```python
# New component: src/nexus/services/smaug_client.py
class SmaugClient:
    def __init__(self, base_url=None):
        self.base_url = base_url or os.getenv("SMAUG_NODE_URL", "http://192.168.12.174:8200")
        self.client = httpx.AsyncClient(timeout=300)
        self._available_models = None
    
    async def submit_task(self, task: TaskInfo) -> Dict[str, Any]:
        # Validate model availability before submission
        if task.parameters.get("model"):
            await self._ensure_model_available(task.parameters["model"])
        # HTTP POST to /tasks
    
    async def get_task_status(self, task_id: str) -> Dict[str, Any]:
        # HTTP GET to /tasks/{task_id}
    
    async def cancel_task(self, task_id: str) -> bool:
        # HTTP DELETE to /tasks/{task_id}
    
    async def health_check(self) -> bool:
        # HTTP GET to /health, cache available models
        
    async def _ensure_model_available(self, model_name: str) -> bool:
        """Validate model exists before task submission"""
        if not self._available_models:
            health_data = await self.health_check()
            self._available_models = health_data.get("services", {}).get("models", [])
        return model_name in self._available_models
```

#### 4.3.2 MCP Tool Extensions
```python
# Extended MCP tools for Claude integration
@mcp_tool
async def smaug_gpu_inference(prompt: str, model: str = "llama3.1:latest") -> str:
    """Run GPU inference on Smaug workstation"""
    
@mcp_tool  
async def smaug_system_status() -> Dict[str, Any]:
    """Get Smaug system status and capabilities"""
    
@mcp_tool
async def distribute_task(task_description: str, prefer_gpu: bool = False) -> str:
    """Intelligently route task to local or remote execution"""
```

#### 4.3.3 Task Routing Logic
```python
def should_route_to_smaug(task: TaskInfo) -> bool:
    """Decision logic for task routing"""
    criteria = [
        task.parameters.get("requires_gpu", False),
        task.parameters.get("memory_gb", 0) > 8,
        "training" in task.description.lower(),
        "inference" in task.type.value,
        task.parameters.get("prefer_remote", False)
    ]
    return any(criteria) and smaug_client.is_healthy()
```

---

## 5. Implementation Plan

### 5.1 Phase 1: Secure SmaugNode Core Service (Week 1-2)

#### 5.1.1 Development Tasks
- [ ] Create SmaugNode project structure with security framework
- [ ] Implement FastAPI service with JWT authentication
- [ ] Add GPU resource management and monitoring
- [ ] Implement GPU inference via Ollama with resource limits
- [ ] Add comprehensive health checking and system monitoring
- [ ] Create secure installation and deployment scripts
- [ ] Implement audit logging and error handling

#### 5.1.2 Security Requirements
- [ ] API key authentication for all endpoints
- [ ] Input validation and sanitization
- [ ] Request rate limiting and abuse prevention
- [ ] Audit trail for all operations
- [ ] Secure configuration management

#### 5.1.3 Resource Management Requirements  
- [ ] GPU memory estimation and allocation
- [ ] Concurrent task limiting
- [ ] Automatic resource cleanup
- [ ] OOM prevention and recovery

#### 5.1.4 Testing Requirements
- [ ] Unit tests for API endpoints
- [ ] Integration tests with Ollama
- [ ] Performance testing for inference tasks
- [ ] Error handling validation

#### 5.1.5 Deployment
- [ ] Deploy to Smaug via Samba/SSH
- [ ] Configure as systemd service
- [ ] Verify health checks and basic functionality

### 5.2 Phase 2: Nexus Integration (Week 2)

#### 5.2.1 Development Tasks
- [ ] Implement SmaugClient in Nexus_3
- [ ] Add MCP tools for Smaug interaction
- [ ] Implement task routing logic
- [ ] Add remote service health monitoring
- [ ] Error propagation and retry logic

#### 5.2.2 Testing Requirements
- [ ] End-to-end testing: Claude → Nexus → Smaug
- [ ] Network failure simulation and recovery
- [ ] Concurrent request handling
- [ ] Performance benchmarking

### 5.3 Phase 3: Advanced Features (Week 3-4)

#### 5.3.1 Development Tasks
- [ ] Async task handling for long-running operations
- [ ] Advanced resource monitoring and allocation
- [ ] Task result caching and persistence
- [ ] Performance optimization and tuning

#### 5.3.2 Future Development
- [ ] Unified model training pipeline
- [ ] Multi-objective loss function implementation
- [ ] Temporal coordination integration
- [ ] Auto-scaling and load balancing

---

## 6. Technical Considerations

### 6.1 Async Task Handling Challenge

#### 6.1.1 Problem Statement
MCP calls are synchronous, but GPU tasks may take 30+ seconds. This creates several issues:
- MCP timeout constraints
- Poor user experience (blocking interface)
- Network reliability concerns
- Error handling complexity

#### 6.1.2 Proposed Solutions

##### Option A: Immediate Response + Status Polling  
```python
# MCP Tools:
submit_smaug_task() → returns task_id immediately
check_smaug_status(task_id) → poll for completion  
get_smaug_result(task_id) → retrieve final result
cancel_smaug_task(task_id) → cancel running task
```

##### Option B: Smart Timeout Handling (Recommended)
```python
async def execute_task(task):
    estimated_duration = estimate_task_duration(task)
    if estimated_duration < 25:  # Configurable threshold
        return await synchronous_execution(task)
    else:
        task_id = await async_execution(task)
        return f"Task {task_id} submitted, check status with check_smaug_status('{task_id}')"
```

##### Option C: Streaming Response (if MCP supports)
```python
yield "Task started..."
yield "50% complete..."
yield f"Final result: {result}"
```

#### 6.1.3 Recommended Approach
Start with Option B (Smart Timeout) for simplicity, evolve to Option A (Polling) as needed.

### 6.2 Error Handling Strategy

#### 6.2.1 Network Failures
- **Detection:** Health check failures, connection timeouts
- **Response:** Automatic fallback to local execution
- **Recovery:** Retry with exponential backoff

#### 6.2.2 Task Failures
- **GPU OOM:** Reduce batch size, retry with smaller models
- **Timeout:** Configurable per task type
- **Corruption:** Task validation and error reporting

#### 6.2.3 Service Failures
- **SmaugNode Down:** Graceful degradation to local-only mode
- **Partial Failure:** Selective routing based on capability health

### 6.3 Security Considerations

#### 6.3.1 Security Implementation (Phase 1)
- **Network:** Trusted local network with firewall rules
- **Authentication:** API key-based authentication (JWT tokens)
- **Authorization:** Task-scoped permissions
- **Input Validation:** Pydantic models with strict sanitization
- **Audit Trail:** All requests logged with cryptographic hashing

#### 6.3.2 Future Security Enhancements
- API key authentication
- Request rate limiting
- Input validation and sanitization
- Network security hardening

### 6.4 Performance Requirements

#### 6.4.1 Response Time Targets
- **Health Checks:** < 1 second
- **Small Inference:** < 5 seconds end-to-end
- **Large Inference:** < 30 seconds
- **System Info:** < 2 seconds

#### 6.4.2 Throughput Targets
- **Concurrent Tasks:** Up to 4 simultaneous inference tasks
- **Text Generation:** > 50 tokens/second
- **API Calls:** > 100 requests/minute

#### 6.4.3 Resource Utilization
- **GPU Memory:** < 80% sustained usage
- **CPU:** < 70% during normal operations
- **Network:** < 1Mbps sustained bandwidth

### 6.5 GPU Resource Management

#### 6.5.1 Problem Statement
Uncontrolled GPU memory allocation can cause:
- Out-of-memory (OOM) failures
- System crashes
- Task interference
- Poor resource utilization

#### 6.5.2 Resource Governor Implementation
```python
class GPUResourceManager:
    def __init__(self):
        self.max_concurrent_tasks = 4
        self.max_gpu_memory_mb = 12288  # Leave 4GB buffer
        self.task_semaphore = asyncio.Semaphore(self.max_concurrent_tasks)
        self.memory_tracker = {}
    
    async def allocate_resources(self, task: TaskInfo) -> ResourceAllocation:
        estimated_memory = self._estimate_task_memory(task)
        
        async with self.task_semaphore:
            if self._check_memory_available(estimated_memory):
                allocation = ResourceAllocation(task.id, estimated_memory)
                self.memory_tracker[task.id] = allocation
                return allocation
            else:
                raise GPUResourceExhausted("Insufficient GPU memory")
    
    def _estimate_task_memory(self, task: TaskInfo) -> int:
        """Estimate GPU memory requirements based on task type and parameters"""
        if task.task_type == "gpu_inference":
            model = task.parameters.get("model", "llama3.1:latest")
            return MODEL_MEMORY_REQUIREMENTS.get(model, 4096)  # Default 4GB
        return 1024  # Default for other tasks
```

#### 6.5.3 Resource Monitoring
- **GPU utilization tracking** via nvidia-ml-py
- **Memory usage monitoring** with automatic cleanup
- **Task queue management** with priority-based allocation
- **Automatic model offloading** when memory pressure detected

---

## 7. Testing Strategy

### 7.1 Unit Testing
- **SmaugNode API:** All endpoints with mock dependencies
- **Nexus Extensions:** Client and routing logic
- **Error Handling:** Network failures, timeouts, invalid inputs

### 7.2 Integration Testing
- **End-to-End Workflows:** Claude → Nexus → Smaug → Results
- **Service Dependencies:** Ollama, GPU, system resources
- **Network Scenarios:** Latency, packet loss, disconnection

### 7.3 Performance Testing
- **Load Testing:** Concurrent requests, sustained load
- **Stress Testing:** Resource exhaustion scenarios  
- **Latency Testing:** Network and processing delays
- **GPU Testing:** Memory allocation, concurrent inference

### 7.4 User Acceptance Testing
- **Claude Integration:** Natural language task requests
- **Error Scenarios:** Graceful failure handling
- **Performance:** Acceptable response times
- **Reliability:** System stability under normal use

---

## 8. Deployment and Operations

### 8.1 Deployment Process

#### 8.1.1 SmaugNode Deployment
```bash
# On Smaug
cd ~/Code/SmaugNode
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
sudo systemctl enable smaugnode
sudo systemctl start smaugnode
```

#### 8.1.2 Nexus_3 Updates
```bash
# On Mac Mini
cd /Users/bard/Code/nexus_3
git pull # Update with Smaug integration
pip install -r requirements.txt
systemctl restart nexus3
```

### 8.2 Monitoring and Alerting

#### 8.2.1 Health Monitoring
- **SmaugNode Health:** Regular health check pings
- **GPU Status:** Memory usage, temperature, utilization
- **Service Availability:** Uptime tracking, error rates
- **Network Connectivity:** Latency and packet loss monitoring

#### 8.2.2 Logging Strategy
- **Structured Logging:** JSON format for machine processing
- **Log Levels:** DEBUG, INFO, WARNING, ERROR, CRITICAL
- **Log Rotation:** Daily rotation with 7-day retention
- **Centralized Logs:** Consider log aggregation for debugging

### 8.3 Backup and Recovery

#### 8.3.1 Configuration Backup
- Service configuration files
- Model checkpoints and training data
- System configuration and dependencies

#### 8.3.2 Disaster Recovery
- **Service Failure:** Automatic restart via systemd
- **System Failure:** Manual recovery procedures documented
- **Data Loss:** Regular backups of important artifacts

---

## 9. Future Roadmap

### 9.1 Short Term (1-2 months)
- **Unified Model Architecture:** Design multi-objective transformer
- **Training Pipeline:** Implement distributed training capabilities
- **Anna_2 Migration:** Replace organs with unified model calls
- **Performance Optimization:** GPU memory management, caching

### 9.2 Medium Term (3-6 months)
- **5070 TI Integration:** Extend to additional GPU nodes
- **Advanced Orchestration:** Load balancing, auto-scaling
- **Real-time Coordination:** Temporal pattern implementation
- **Production Hardening:** Security, monitoring, reliability

### 9.3 Long Term (6+ months)
- **Multi-Node Scaling:** Support for GPU clusters
- **Advanced AI Workflows:** Multi-step reasoning, planning
- **Model Marketplace:** Shareable model architectures
- **Edge Deployment:** Extend to edge computing scenarios

---

## 10. Risk Assessment

### 10.1 Technical Risks

#### 10.1.1 Network Reliability (Medium Risk)
- **Impact:** Service degradation, task failures
- **Mitigation:** Fallback to local execution, retry logic
- **Monitoring:** Network health checks, latency tracking

#### 10.1.2 GPU Resource Contention (Medium Risk)
- **Impact:** Task failures, performance degradation
- **Mitigation:** Resource monitoring, task queuing
- **Monitoring:** GPU utilization tracking, memory alerts

#### 10.1.3 Integration Complexity (Low Risk)
- **Impact:** Development delays, system instability
- **Mitigation:** Incremental integration, comprehensive testing
- **Monitoring:** Service health checks, error rate tracking

### 10.2 Operational Risks

#### 10.2.1 Service Availability (Medium Risk)
- **Impact:** Complete loss of GPU capabilities
- **Mitigation:** Health monitoring, automatic restart
- **Monitoring:** Uptime tracking, alert notifications

#### 10.2.2 Data Loss (Low Risk)
- **Impact:** Loss of training data, model checkpoints
- **Mitigation:** Regular backups, version control
- **Monitoring:** Backup verification, storage monitoring

---

## 11. Success Metrics and KPIs

### 11.1 Functional Metrics
- [ ] **Service Uptime:** >95% availability
- [ ] **Task Success Rate:** >90% completion without errors
- [ ] **Integration Success:** Claude can successfully submit and receive results
- [ ] **Feature Completeness:** All planned API endpoints implemented

### 11.2 Performance Metrics
- [ ] **Response Time:** <30s for typical inference tasks
- [ ] **Throughput:** >50 tokens/sec text generation
- [ ] **Resource Utilization:** <80% GPU memory usage
- [ ] **Network Efficiency:** <1Mbps sustained bandwidth

### 11.3 Development Metrics
- [ ] **Code Quality:** >80% test coverage
- [ ] **Documentation:** Complete API documentation
- [ ] **Deployment:** One-command deployment process
- [ ] **Maintainability:** Clean, well-structured codebase

---

## 12. Conclusion

The SmaugNode integration represents a strategic evolution of the current AI orchestration system, extending capabilities from local processing to distributed GPU compute. This architecture provides the foundation for advanced AI model development while maintaining the existing Claude integration and MCP protocol support.

The hybrid approach of MCP for orchestration and REST for compute services balances development practicality with system elegance. The phased implementation plan allows for incremental development and testing, reducing risk while delivering value at each stage.

Key benefits of this architecture include:
- **Scalability:** Foundation for multi-node GPU clusters
- **Performance:** Access to dedicated GPU resources
- **Flexibility:** Intelligent task routing and resource allocation
- **Future-Ready:** Platform for unified model development

The proposed system addresses current limitations while providing a clear path forward for advanced AI capabilities including unified multi-objective models and distributed temporal intelligence systems.

---

**Document Status:** Ready for Review and Comment  
**Next Steps:** Team review, feedback incorporation, implementation planning
