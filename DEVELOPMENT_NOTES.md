# SmaugNode Development Notes

**Essential information for developing the SmaugNode remote compute service.**

---

## 🎯 Current Project Context

### What We're Building
- **SmaugNode**: Remote compute service for Smaug GPU workstation
- **Purpose**: Bridge between Nexus orchestration (Mac Mini) and GPU compute (Smaug)
- **End Goal**: Foundation for unified multi-objective Anna model

### Why We're Building This
1. **Current Anna_2 is a "crappy mixture of experts"** - separate Ollama models with fancy names
2. **Need unified model with multiple objective functions** on GPU hardware
3. **Nexus_3 currently only handles local services** - needs remote capability
4. **Want to develop on 5070 TI** while keeping orchestration on Mac Mini

---

## 🏗️ System Architecture

### Current State
```
Mac Mini:
├── Anna_2/ (mixture of experts - to be replaced)
├── Nexus_3/ (local orchestration)
└── Code/ (development environment)

Smaug (192.168.12.174):
├── Ubuntu + NVIDIA drivers
├── Ollama + models
├── Docker + Redis
└── [SmaugNode service] <- We're building this
```

### Target State
```
Mac Mini (Orchestrator)    ──HTTP API──►    Smaug (Compute Node)
┌─────────────────────┐                    ┌─────────────────────┐
│ Nexus_3 Extended    │                    │ SmaugNode Service   │
│ - Remote service    │                    │ - GPU inference     │
│ - Task routing      │                    │ - Unified model     │
│ - Orchestration     │                    │ - Training pipeline │
└─────────────────────┘                    └─────────────────────┘
```

---

## 🔧 Technical Requirements

### Smaug System Info
- **IP**: 192.168.12.174
- **OS**: Ubuntu with NVIDIA drivers
- **GPU**: Available (confirmed via nvidia-smi)
- **Services**: Redis, Docker, Ollama running
- **SSH**: Accessible as bard@192.168.12.174
- **Samba**: Code directory shared

### Dependencies
```bash
# Core Python packages
fastapi>=0.100.0
uvicorn[standard]>=0.20.0
pydantic>=2.0.0
httpx>=0.24.0

# GPU/ML packages (optional on Smaug)
torch>=2.0.0  # If using PyTorch
transformers  # If using HuggingFace

# System packages
python3-pip
python3-venv
nvidia-smi (already installed)
ollama (already installed)
```

---

## 🚀 Implementation Plan

### Phase 1: Basic Remote Service ✅
- [x] Create SmaugNode project structure
- [x] Design FastAPI service with health checks
- [x] Implement basic task execution (GPU inference, shell commands)
- [ ] Deploy and test on Smaug

### Phase 2: Nexus Integration
- [ ] Extend Nexus_3 with remote service client
- [ ] Add task routing logic (local vs remote)
- [ ] Test distributed task execution
- [ ] Monitor and optimize performance

### Phase 3: Unified Model Foundation
- [ ] Design multi-objective model architecture
- [ ] Implement training pipeline on Smaug
- [ ] Create temporal coordination mechanisms
- [ ] Replace Anna_2 organs with unified model calls

### Phase 4: Advanced Features
- [ ] Real-time result streaming
- [ ] Auto-scaling and load balancing
- [ ] Advanced monitoring and alerting
- [ ] Production deployment

---

## 📝 Key Design Decisions

### Service Architecture
- **FastAPI**: For REST API (async, good docs, type hints)
- **Port 8200**: Avoid conflicts with other services
- **Async processing**: Handle long-running GPU tasks
- **JSON API**: Simple, standard, easy to debug

### Task Types
1. **gpu_inference**: Ollama-based inference using GPU
2. **python_script**: Execute Python code for training/analysis
3. **shell_command**: System commands and utilities
4. **model_training**: Future unified model training
5. **anna_inference**: Anna-specific inference routing

### Error Handling
- **Timeout handling**: All tasks have configurable timeouts
- **Resource monitoring**: Track GPU memory and CPU usage
- **Graceful failures**: Return detailed error messages
- **Health checks**: Continuous service monitoring

---

## 🔗 Integration Points

### Nexus_3 Extensions Needed
1. **Remote Service Manager**: Track and manage remote services
2. **Task Router**: Decide local vs remote execution
3. **Communication Client**: HTTP client for SmaugNode
4. **Health Monitoring**: Monitor remote service health

### Anna_2 Migration Path
1. **Phase 1**: Route some Anna tasks to Smaug (parallel)
2. **Phase 2**: Implement unified model on Smaug
3. **Phase 3**: Replace Anna_2 organs with remote calls
4. **Phase 4**: Decommission local Anna_2

---

## 🧪 Testing Strategy

### Unit Tests
- Service endpoints (health, tasks, system info)
- Task execution modules
- GPU utilities and monitoring
- Error handling and edge cases

### Integration Tests
- End-to-end task submission and completion
- Nexus → SmaugNode communication
- GPU resource management
- Network connectivity and failover

### Performance Tests
- Concurrent task execution
- GPU memory utilization
- Response time under load
- Network latency impact

---

## 🚨 Known Issues & Workarounds

### Potential Issues
1. **Network connectivity**: Smaug may become unreachable
   - **Mitigation**: Health checks + fallback to local execution

2. **GPU memory exhaustion**: Large models may OOM
   - **Mitigation**: Memory monitoring + task queuing

3. **Ollama model availability**: Models may not be pulled
   - **Mitigation**: Model validation + auto-download

4. **Concurrent task conflicts**: Multiple tasks competing for GPU
   - **Mitigation**: Task queuing + resource allocation

### Development Workflow
1. **Develop locally** on Mac Mini (faster iteration)
2. **Test on Smaug** for GPU-specific functionality
3. **Use Samba mount** for easy file transfer
4. **SSH for debugging** and log inspection

---

## 🎯 Success Criteria

### Functional Requirements
- [ ] Service starts and responds to health checks
- [ ] Can execute GPU inference tasks via Ollama
- [ ] Integrates with Nexus for remote task submission
- [ ] Handles errors gracefully with proper timeouts
- [ ] Monitors and reports system resource usage

### Performance Requirements
- **Response time**: < 2s for small inference tasks
- **Throughput**: > 50 tokens/sec for text generation
- **Availability**: 99%+ uptime during development
- **Resource usage**: < 80% GPU memory utilization

### Development Requirements
- **Clean codebase**: Well-structured, documented, testable
- **Easy deployment**: One-command setup on Smaug
- **Good monitoring**: Clear logs and health reporting
- **Future-ready**: Extensible for unified model development

---

## 🔮 Future Roadmap

### Next 2 Weeks
- Deploy basic SmaugNode service
- Integrate with Nexus_3
- Test remote task execution
- Optimize performance

### Next Month
- Design unified model architecture
- Implement multi-objective training pipeline
- Create temporal coordination mechanisms
- Begin Anna_2 migration

### Next Quarter
- Complete unified model development
- Scale to additional compute nodes (5070 TI)
- Production deployment and monitoring
- Performance optimization and tuning

---

## 📚 Reference Links

- **Smaug Setup**: /Users/bard/Code/Notes/setup/smaug_setup_status.md
- **Nexus_3**: /Users/bard/Code/nexus_3/
- **Anna_2**: /Users/bard/Code/Anna_2/
- **FastAPI Docs**: https://fastapi.tiangolo.com/
- **Ollama API**: https://github.com/ollama/ollama/blob/main/docs/api.md

---

**Keep this document updated as development progresses!**
