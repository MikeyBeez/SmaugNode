# Claude, Please Read Me First! 🤖

**Project:** SmaugNode - Remote GPU Compute Service  
**Status:** Phase 1 Development  
**Last Updated:** January 2025  

## 🎯 What Is This Project?

SmaugNode is a **remote GPU compute service** that runs on Smaug (Ubuntu GPU workstation) to provide distributed AI capabilities to the Nexus orchestration system. It's part of the evolution from Anna_2's "mixture of experts" to a unified, scalable AI architecture.

## 📁 What You're Looking At

```
SmaugNode/
├── README.md                          # Main project documentation
├── ENGINEERING_SPECIFICATION.md       # Complete technical specification  
├── CLAUDE_PLEASE_READ_ME.md           # This file - your starting point
├── DEVELOPMENT_STATUS.md              # Current progress and next steps
├── requirements.txt                   # Python dependencies
├── setup.sh                          # Installation script
├── run.py                            # Main service entry point
├── config/
│   ├── service_config.yaml           # Service configuration
│   └── auth_config.yaml              # Authentication settings
├── src/smaugnode/
│   ├── api/                          # FastAPI service endpoints
│   ├── tasks/                        # Task execution modules
│   ├── models/                       # Data models and schemas
│   └── utils/                        # Utilities and helpers
├── tests/                            # Unit and integration tests
├── scripts/                          # Deployment and management scripts
└── docs/                            # Additional documentation
```

## 🔄 Current System Architecture

```
Mac Mini (Orchestrator)           Smaug (Compute Node)
┌─────────────────────┐          ┌─────────────────────┐
│ Claude (You!)       │          │                     │
│        ↓            │          │                     │
│ Nexus_3 Extended    │◄────────►│ SmaugNode Service   │
│ - MCP server        │   HTTP   │ - GPU inference     │
│ - Task routing      │   API    │ - Model training    │
│ - Orchestration     │          │ - Resource mgmt     │
└─────────────────────┘          └─────────────────────┘
```

## 🎯 Your Role in This System

As Claude, you interact with this system through:

1. **MCP Tools in Nexus_3**: You call tools like `smaug_gpu_inference()` 
2. **Intelligent Routing**: Nexus decides whether tasks run locally or on Smaug
3. **Resource Awareness**: You can check Smaug's capabilities and status
4. **Task Management**: Submit, monitor, and cancel long-running GPU tasks

## 🚀 Quick Start Guide

### For Development:
```bash
# 1. Review the complete specification
cat ENGINEERING_SPECIFICATION.md

# 2. Check current development status  
cat DEVELOPMENT_STATUS.md

# 3. Set up local development environment
./setup.sh

# 4. Run tests
python -m pytest tests/

# 5. Start the service (for testing)
python run.py
```

### For Deployment to Smaug:
```bash
# 1. Copy project to Smaug
scp -r SmaugNode/ bard@192.168.12.174:~/Code/

# 2. SSH to Smaug and setup
ssh bard@192.168.12.174
cd ~/Code/SmaugNode
./setup.sh

# 3. Start the service
python run.py
```

## 📋 Current Development Status

**Phase 1: Secure Core Service (In Progress)**
- [x] Project structure created
- [x] Engineering specification completed
- [ ] FastAPI service with JWT authentication
- [ ] GPU resource management implementation
- [ ] Basic task execution (inference, scripts)
- [ ] Health monitoring and system info
- [ ] Unit and integration tests

**Next Phase: Nexus Integration**
- [ ] SmaugClient implementation in Nexus_3
- [ ] MCP tools for Claude integration
- [ ] Task routing logic
- [ ] End-to-end testing

## 🔑 Key Integration Points

### 1. MCP Tools You Can Use (Future)
```python
# These will be available in Nexus_3:
smaug_gpu_inference(prompt, model="llama3.1:latest")
smaug_system_status() 
distribute_task(description, prefer_gpu=True)
check_smaug_task_status(task_id)
```

### 2. SmaugNode API Endpoints
```http
GET  /health                    # System status and capabilities
POST /tasks                     # Submit inference/training tasks  
GET  /tasks/{id}               # Check task status
DELETE /tasks/{id}             # Cancel running tasks
GET  /system/info              # Detailed system information
```

## ⚠️ Important Considerations

### Security (Phase 1 Priority)
- **Authentication**: JWT tokens required for all API calls
- **Input Validation**: Strict Pydantic models prevent injection attacks
- **Resource Limits**: GPU memory allocation prevents OOM crashes
- **Audit Trail**: All operations logged with cryptographic hashing

### Async Task Handling
- **Short tasks** (<25s): Synchronous execution with immediate results
- **Long tasks**: Asynchronous with task_id for status polling
- **Cancellation**: Tasks can be cancelled via DELETE endpoint
- **Resource cleanup**: Automatic GPU memory cleanup on completion

### Error Handling  
- **Network failures**: Automatic fallback to local execution in Nexus
- **GPU exhaustion**: Queue management and resource allocation
- **Service failures**: Health monitoring with restart capability

## 🔮 Future Vision

### Short Term (1-2 months)
- Complete SmaugNode service implementation
- Integrate with Nexus_3 for seamless orchestration
- Replace Anna_2 organs with remote GPU calls
- Performance optimization and monitoring

### Long Term (3-6 months)  
- Unified multi-objective model development
- Temporal coordination integration
- Multi-node scaling (add 5070 TI systems)
- Advanced AI workflows and reasoning

## 📚 Key Documents to Review

1. **ENGINEERING_SPECIFICATION.md** - Complete technical design
2. **DEVELOPMENT_STATUS.md** - Current progress and blockers
3. **config/service_config.yaml** - Service configuration options
4. **tests/** - Example usage and integration patterns

## 🤔 Common Questions

**Q: How does this relate to Anna_2?**  
A: SmaugNode replaces the complex Anna_2 microservices with a unified remote compute service. Instead of 5 separate "organs," we route appropriate tasks to Smaug's GPU capabilities.

**Q: What happens if Smaug is unavailable?**  
A: Nexus_3 automatically falls back to local execution. The system degrades gracefully without complete failure.

**Q: How do I test SmaugNode integration?**  
A: Run the integration tests in `tests/integration/` or use the health check endpoint to verify connectivity.

**Q: What models are available on Smaug?**  
A: Check via the `/health` endpoint, which returns available Ollama models and system capabilities.

## 🔧 Development Workflow

1. **Local Development**: Build and test features on Mac Mini
2. **Smaug Testing**: Deploy to Smaug for GPU-specific functionality  
3. **Integration Testing**: Test full Claude → Nexus → Smaug workflows
4. **Performance Tuning**: Optimize for Smaug's specific hardware

## 🎯 Success Metrics

- **Response Time**: <30s for typical inference tasks
- **Availability**: >95% uptime during development
- **Resource Usage**: <80% GPU memory utilization
- **Integration**: Seamless Claude interaction via MCP tools

---

**Ready to dive deeper?** Start with `ENGINEERING_SPECIFICATION.md` for the complete technical design, or `DEVELOPMENT_STATUS.md` for current progress and immediate next steps.

**Questions or issues?** Check the troubleshooting section in the main README.md or review the test cases for usage examples.

🚀 **SmaugNode: Bringing GPU power to distributed AI orchestration!**
