"""System information API endpoints"""

from fastapi import APIRouter
from ..models.requests import SystemInfoResponse, GPUInfo
from ..utils.system_monitor import get_detailed_system_info, get_gpu_info, get_service_info
import os
import platform
import psutil
from datetime import datetime

router = APIRouter()

@router.get("/info", response_model=SystemInfoResponse)
async def get_system_info():
    """
    Get detailed system information
    
    Returns comprehensive system details including:
    - Operating system and hardware info
    - Storage and memory details
    - GPU information and status
    - Network configuration
    - Service availability
    """
    
    try:
        # Get detailed system information
        system_data = await get_detailed_system_info()
        gpu_data = await get_gpu_info()
        service_data = await get_service_info()
        
        
        return SystemInfoResponse(
            system=system_data.get("system", {}),
            storage=system_data.get("storage", {}),
            memory=system_data.get("memory", {}),
            gpu=gpu_data,
            network=system_data.get("network", {}),
            services=service_data
        )
        
    except Exception as e:
        # Return basic info if detailed collection fails
        uname = os.uname()
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage('/')
        
        return SystemInfoResponse(
            system={
                "hostname": uname.nodename,
                "platform": platform.system(),
                "platform_version": platform.version(),
                "architecture": uname.machine,
                "cpu_cores": os.cpu_count() or 1,
                "error": f"Failed to get detailed system info: {str(e)}"
            },
            storage={
                "disk_total_gb": disk.total / (1024**3),
                "disk_free_gb": disk.free / (1024**3),
                "disk_used_gb": disk.used / (1024**3)
            },
            memory={
                "total_gb": memory.total / (1024**3),
                "available_gb": memory.available / (1024**3),
                "used_gb": memory.used / (1024**3),
                "percent": memory.percent
            },
            gpu=GPUInfo(gpu_available=False),
            network={
                "error": "Network info collection failed"
            },
            services={
                "ollama_available": False,
                "redis_available": False,
                "docker_available": False
            }
        )

@router.get("/gpu")
async def get_gpu_status():
    """Get current GPU status and utilization"""
    
    gpu_info = await get_gpu_info()
    
    return {
        "gpu_info": gpu_info.dict(),
        "timestamp": datetime.now().isoformat()
    }

@router.get("/resources")
async def get_resource_usage():
    """Get current resource usage statistics"""
    
    try:
        # CPU usage
        cpu_percent = psutil.cpu_percent(interval=1)
        cpu_freq = psutil.cpu_freq()
        
        # Memory usage
        memory = psutil.virtual_memory()
        
        # Disk usage
        disk = psutil.disk_usage('/')
        
        # Network I/O
        net_io = psutil.net_io_counters()
        
        # Process count
        process_count = len(psutil.pids())
        
        return {
            "cpu": {
                "usage_percent": cpu_percent,
                "frequency_mhz": cpu_freq.current if cpu_freq else None,
                "cores": os.cpu_count()
            },
            "memory": {
                "total_gb": memory.total / (1024**3),
                "available_gb": memory.available / (1024**3),
                "used_gb": memory.used / (1024**3),
                "percent": memory.percent
            },
            "disk": {
                "total_gb": disk.total / (1024**3),
                "free_gb": disk.free / (1024**3),
                "used_gb": disk.used / (1024**3),
                "percent": (disk.used / disk.total) * 100
            },
            "network": {
                "bytes_sent": net_io.bytes_sent,
                "bytes_recv": net_io.bytes_recv,
                "packets_sent": net_io.packets_sent,
                "packets_recv": net_io.packets_recv
            },
            "processes": {
                "count": process_count
            },
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        return {
            "error": f"Failed to get resource usage: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }

@router.get("/services")
async def check_services():
    """Check status of external services"""
    
    from ..utils.system_monitor import get_service_info
    
    service_info = await get_service_info()
    
    return {
        "services": service_info.dict(),
        "timestamp": datetime.now().isoformat()
    }
