"""
System Monitoring Utilities
Provides system information for health checks and monitoring
"""

import os
import platform
import psutil
import subprocess
import asyncio
from typing import Dict, Any, Optional
from ..models.requests import SystemResources, GPUInfo, ServiceInfo
from ..utils.gpu_manager import gpu_resource_manager
from ..utils.ollama_client import ollama_client
import logging

logger = logging.getLogger(__name__)


async def get_system_info() -> SystemResources:
    """Get system resource information"""
    try:
        # CPU information
        cpu_cores = os.cpu_count() or 1
        cpu_usage = psutil.cpu_percent(interval=0.1)
        
        # Memory information
        memory = psutil.virtual_memory()
        memory_total_gb = memory.total / (1024 ** 3)
        memory_free_gb = memory.available / (1024 ** 3)
        memory_usage_percent = memory.percent
        
        # Disk information
        disk = psutil.disk_usage('/')
        disk_total_gb = disk.total / (1024 ** 3)
        disk_free_gb = disk.free / (1024 ** 3)
        disk_usage_percent = disk.percent
        
        return SystemResources(
            cpu_cores=cpu_cores,
            cpu_usage_percent=cpu_usage,
            memory_total_gb=round(memory_total_gb, 2),
            memory_free_gb=round(memory_free_gb, 2),
            memory_usage_percent=memory_usage_percent,
            disk_total_gb=round(disk_total_gb, 2),
            disk_free_gb=round(disk_free_gb, 2),
            disk_usage_percent=disk_usage_percent
        )
    except Exception as e:
        logger.error(f"Error getting system info: {e}")
        return SystemResources(
            cpu_cores=os.cpu_count() or 1,
            cpu_usage_percent=0.0,
            memory_total_gb=0.0,
            memory_free_gb=0.0,
            memory_usage_percent=0.0,
            disk_total_gb=0.0,
            disk_free_gb=0.0,
            disk_usage_percent=0.0
        )


async def get_gpu_info() -> GPUInfo:
    """Get GPU information"""
    try:
        # Get GPU info from resource manager
        gpu_data = gpu_resource_manager.get_gpu_info()
        
        if "error" in gpu_data:
            return GPUInfo(gpu_available=False)
            
        return GPUInfo(
            gpu_available=True,
            gpu_count=1,  # We currently support single GPU
            gpu_name=gpu_data.get("name", "Unknown GPU"),
            gpu_memory_total_mb=gpu_data.get("memory_total_mb", 0),
            gpu_memory_free_mb=gpu_data.get("memory_free_mb", 0),
            gpu_utilization_percent=gpu_data.get("utilization_percent", 0.0),
            gpu_temperature_c=gpu_data.get("temperature_celsius")
        )
    except Exception as e:
        logger.error(f"Error getting GPU info: {e}")
        return GPUInfo(gpu_available=False)


async def get_service_info() -> ServiceInfo:
    """Check availability of various services"""
    service_info = ServiceInfo()
    
    # Check Ollama
    try:
        if await ollama_client.health_check():
            service_info.ollama_available = True
            models = await ollama_client.list_models()
            service_info.ollama_models = [model["name"] for model in models]
    except Exception as e:
        logger.warning(f"Ollama not available: {e}")
        
    # Check Redis
    try:
        result = subprocess.run(
            ['redis-cli', 'ping'],
            capture_output=True,
            text=True,
            timeout=2
        )
        service_info.redis_available = result.stdout.strip() == "PONG"
    except Exception:
        service_info.redis_available = False
        
    # Check Docker
    try:
        result = subprocess.run(
            ['docker', 'version', '--format', '{{.Server.Version}}'],
            capture_output=True,
            text=True,
            timeout=2
        )
        service_info.docker_available = result.returncode == 0
    except Exception:
        service_info.docker_available = False
        
    return service_info


async def get_detailed_system_info() -> Dict[str, Any]:
    """Get detailed system information for system info endpoint"""
    info = {}
    
    # Basic system info
    info["system"] = {
        "platform": platform.platform(),
        "processor": platform.processor(),
        "architecture": platform.machine(),
        "hostname": platform.node(),
        "python_version": platform.python_version(),
        "uptime_seconds": psutil.boot_time()
    }
    
    # Storage info
    partitions = []
    for partition in psutil.disk_partitions():
        try:
            usage = psutil.disk_usage(partition.mountpoint)
            partitions.append({
                "device": partition.device,
                "mountpoint": partition.mountpoint,
                "fstype": partition.fstype,
                "total_gb": round(usage.total / (1024**3), 2),
                "used_gb": round(usage.used / (1024**3), 2),
                "free_gb": round(usage.free / (1024**3), 2),
                "percent": usage.percent
            })
        except PermissionError:
            continue
            
    info["storage"] = {"partitions": partitions}
    
    # Memory info
    vm = psutil.virtual_memory()
    sm = psutil.swap_memory()
    
    info["memory"] = {
        "virtual": {
            "total_gb": round(vm.total / (1024**3), 2),
            "available_gb": round(vm.available / (1024**3), 2),
            "used_gb": round(vm.used / (1024**3), 2),
            "percent": vm.percent
        },
        "swap": {
            "total_gb": round(sm.total / (1024**3), 2),
            "used_gb": round(sm.used / (1024**3), 2),
            "free_gb": round(sm.free / (1024**3), 2),
            "percent": sm.percent
        }
    }
    
    # Network info
    net_io = psutil.net_io_counters()
    info["network"] = {
        "bytes_sent": net_io.bytes_sent,
        "bytes_recv": net_io.bytes_recv,
        "packets_sent": net_io.packets_sent,
        "packets_recv": net_io.packets_recv,
        "interfaces": {}
    }
    
    for interface, addrs in psutil.net_if_addrs().items():
        info["network"]["interfaces"][interface] = []
        for addr in addrs:
            info["network"]["interfaces"][interface].append({
                "family": str(addr.family),
                "address": addr.address,
                "netmask": addr.netmask,
                "broadcast": addr.broadcast
            })
    
    return info
