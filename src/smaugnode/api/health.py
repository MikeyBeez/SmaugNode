"""Health check API endpoints"""

from fastapi import APIRouter
from ..models.requests import HealthResponse, GPUInfo, SystemResources, ServiceInfo
from ..utils.system_monitor import get_system_info, get_gpu_info, get_service_info
import os
import time
from datetime import datetime

router = APIRouter()

# Track service start time for uptime calculation
SERVICE_START_TIME = time.time()

@router.get("", response_model=HealthResponse)
async def health_check():
    """
    Health check endpoint - returns system status and capabilities
    
    This endpoint provides:
    - Overall service health status
    - System resource information
    - GPU availability and status
    - Available services (Ollama, Redis, etc.)
    - Service capabilities
    """
    
    try:
        # Get system information
        system_info = await get_system_info()
        gpu_info = await get_gpu_info()
        service_info = await get_service_info()
        
        # Calculate uptime
        uptime_seconds = time.time() - SERVICE_START_TIME
        
        # Determine overall health status
        status = "healthy"
        if gpu_info.gpu_available and service_info.ollama_available:
            status = "healthy"
        elif service_info.ollama_available:
            status = "degraded"  # No GPU but Ollama works
        else:
            status = "unhealthy"  # Core services not available
        
        # Define capabilities based on available services
        capabilities = ["system_info", "health_monitoring"]
        
        if gpu_info.gpu_available:
            capabilities.append("gpu_compute")
            
        if service_info.ollama_available:
            capabilities.extend(["gpu_inference", "model_inference"])
            
        if service_info.redis_available:
            capabilities.append("task_queuing")
            
        if service_info.docker_available:
            capabilities.append("containerized_execution")
        
        # Always available capabilities
        capabilities.extend([
            "python_execution",
            "shell_commands",
            "file_operations"
        ])
        
        return HealthResponse(
            status=status,
            hostname=os.uname().nodename,
            capabilities=capabilities,
            resources=system_info,
            gpu=gpu_info,
            services=service_info,
            uptime_seconds=uptime_seconds
        )
        
    except Exception as e:
        # Return unhealthy status if health check itself fails
        return HealthResponse(
            status="unhealthy",
            hostname=os.uname().nodename,
            capabilities=["basic_operation"],
            resources=SystemResources(
                cpu_cores=os.cpu_count() or 1,
                cpu_usage_percent=0.0,
                memory_total_gb=0.0,
                memory_free_gb=0.0,
                memory_usage_percent=0.0,
                disk_total_gb=0.0,
                disk_free_gb=0.0,
                disk_usage_percent=0.0
            ),
            gpu=GPUInfo(gpu_available=False),
            services=ServiceInfo(),
            uptime_seconds=time.time() - SERVICE_START_TIME
        )

@router.get("/simple")
async def simple_health():
    """Simple health check that just returns OK status"""
    return {
        "status": "ok",
        "timestamp": datetime.now().isoformat(),
        "service": "smaugnode"
    }
