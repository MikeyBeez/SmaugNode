"""
GPU Resource Manager
Manages GPU memory allocation and prevents OOM crashes
"""

import asyncio
import subprocess
import json
from typing import Dict, Optional, List, Tuple
from datetime import datetime
import logging

# Try to import nvidia-ml-py, but make it optional
try:
    import nvidia_ml_py as nvml
    NVML_AVAILABLE = True
except ImportError:
    NVML_AVAILABLE = False
    nvml = None

logger = logging.getLogger(__name__)


class ResourceAllocation:
    """Represents a GPU resource allocation for a task"""
    def __init__(self, task_id: str, memory_mb: int):
        self.task_id = task_id
        self.memory_mb = memory_mb
        self.allocated_at = datetime.now()
        
    def __repr__(self):
        return f"ResourceAllocation(task_id={self.task_id}, memory_mb={self.memory_mb})"


class GPUResourceManager:
    """
    Manages GPU resources to prevent OOM and ensure fair allocation
    """
    
    def __init__(self, max_memory_mb: int = 12288, max_concurrent_tasks: int = 4):
        self.max_memory_mb = max_memory_mb
        self.max_concurrent_tasks = max_concurrent_tasks
        self.task_semaphore = asyncio.Semaphore(max_concurrent_tasks)
        self.memory_tracker: Dict[str, ResourceAllocation] = {}
        self._initialized = False
        self._gpu_handle = None
        
        # Model memory requirements (MB)
        self.model_memory_requirements = {
            "llama3.1:latest": 8192,
            "llama3.1:8b": 8192,
            "llama3.1:70b": 40960,
            "mistral:latest": 4096,
            "codellama:latest": 6144,
            "phi3:latest": 3072,
            "gemma2:latest": 5120,
            "qwen2.5:latest": 4096,
            "default": 4096
        }
        
    async def initialize(self):
        """Initialize NVML for GPU monitoring"""
        if not NVML_AVAILABLE:
            logger.warning("nvidia-ml-py not available. GPU monitoring will be limited.")
            self._initialized = False
            return
            
        try:
            nvml.nvmlInit()
            self._gpu_handle = nvml.nvmlDeviceGetHandleByIndex(0)
            self._initialized = True
            logger.info("GPU Resource Manager initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize NVML: {e}")
            logger.warning("GPU monitoring will be limited")
            self._initialized = False
            
    async def cleanup(self):
        """Cleanup NVML resources"""
        if self._initialized and NVML_AVAILABLE:
            try:
                nvml.nvmlShutdown()
                logger.info("GPU Resource Manager cleaned up")
            except Exception as e:
                logger.error(f"Error during NVML shutdown: {e}")
                
    def get_gpu_info(self) -> Dict[str, any]:
        """Get current GPU information"""
        if not self._initialized or not NVML_AVAILABLE:
            return self._get_gpu_info_fallback()
            
        try:
            info = nvml.nvmlDeviceGetMemoryInfo(self._gpu_handle)
            util = nvml.nvmlDeviceGetUtilizationRates(self._gpu_handle)
            temp = nvml.nvmlDeviceGetTemperature(self._gpu_handle, nvml.NVML_TEMPERATURE_GPU)
            name = nvml.nvmlDeviceGetName(self._gpu_handle).decode('utf-8')
            
            return {
                "name": name,
                "memory_total_mb": info.total // (1024 * 1024),
                "memory_used_mb": info.used // (1024 * 1024),
                "memory_free_mb": info.free // (1024 * 1024),
                "utilization_percent": util.gpu,
                "temperature_celsius": temp,
                "tasks_running": len(self.memory_tracker),
                "tasks_allocated_memory_mb": sum(alloc.memory_mb for alloc in self.memory_tracker.values())
            }
        except Exception as e:
            logger.error(f"Error getting GPU info via NVML: {e}")
            return self._get_gpu_info_fallback()
            
    def _get_gpu_info_fallback(self) -> Dict[str, any]:
        """Fallback method to get GPU info using nvidia-smi"""
        # First check if we're on a Mac
        import platform
        if platform.system() == "Darwin":
            return {
                "name": "No GPU (Mac)",
                "gpu_available": False,
                "error": "Running on macOS - no NVIDIA GPU support",
                "tasks_running": len(self.memory_tracker),
                "tasks_allocated_memory_mb": sum(alloc.memory_mb for alloc in self.memory_tracker.values())
            }
            
        # Try nvidia-smi on other systems
        try:
            result = subprocess.run(
                ['nvidia-smi', '--query-gpu=name,memory.total,memory.used,memory.free,utilization.gpu,temperature.gpu', 
                 '--format=csv,nounits,noheader'],
                capture_output=True,
                text=True,
                check=True
            )
            
            values = result.stdout.strip().split(', ')
            return {
                "name": values[0],
                "memory_total_mb": int(values[1]),
                "memory_used_mb": int(values[2]),
                "memory_free_mb": int(values[3]),
                "utilization_percent": int(values[4]),
                "temperature_celsius": int(values[5]),
                "tasks_running": len(self.memory_tracker),
                "tasks_allocated_memory_mb": sum(alloc.memory_mb for alloc in self.memory_tracker.values())
            }
        except Exception as e:
            logger.error(f"Error getting GPU info via nvidia-smi: {e}")
            return {
                "error": "Unable to query GPU information",
                "gpu_available": False,
                "tasks_running": len(self.memory_tracker),
                "tasks_allocated_memory_mb": sum(alloc.memory_mb for alloc in self.memory_tracker.values())
            }
            
    async def allocate_resources(self, task_id: str, model: Optional[str] = None, 
                               memory_mb: Optional[int] = None) -> ResourceAllocation:
        """
        Allocate GPU resources for a task
        
        Args:
            task_id: Unique task identifier
            model: Model name to estimate memory requirements
            memory_mb: Explicit memory requirement (overrides model estimation)
            
        Returns:
            ResourceAllocation object
            
        Raises:
            RuntimeError: If resources cannot be allocated
        """
        # Estimate memory requirement
        if memory_mb is None:
            memory_mb = self._estimate_memory_requirement(model)
            
        # Check if we have enough memory
        allocated_memory = sum(alloc.memory_mb for alloc in self.memory_tracker.values())
        available_memory = self.max_memory_mb - allocated_memory
        
        if memory_mb > available_memory:
            raise RuntimeError(
                f"Insufficient GPU memory. Requested: {memory_mb}MB, "
                f"Available: {available_memory}MB"
            )
            
        # Wait for task slot
        await self.task_semaphore.acquire()
        
        try:
            # Double-check memory after acquiring semaphore
            allocated_memory = sum(alloc.memory_mb for alloc in self.memory_tracker.values())
            available_memory = self.max_memory_mb - allocated_memory
            
            if memory_mb > available_memory:
                raise RuntimeError(
                    f"Insufficient GPU memory after waiting. Requested: {memory_mb}MB, "
                    f"Available: {available_memory}MB"
                )
                
            # Create allocation
            allocation = ResourceAllocation(task_id, memory_mb)
            self.memory_tracker[task_id] = allocation
            
            logger.info(f"Allocated {memory_mb}MB GPU memory for task {task_id}")
            return allocation
            
        except Exception:
            # Release semaphore if allocation fails
            self.task_semaphore.release()
            raise
            
    async def release_resources(self, task_id: str):
        """Release GPU resources allocated to a task"""
        if task_id in self.memory_tracker:
            allocation = self.memory_tracker.pop(task_id)
            self.task_semaphore.release()
            logger.info(f"Released {allocation.memory_mb}MB GPU memory from task {task_id}")
        else:
            logger.warning(f"Attempted to release resources for unknown task {task_id}")
            
    def _estimate_memory_requirement(self, model: Optional[str]) -> int:
        """Estimate memory requirement based on model"""
        if model:
            return self.model_memory_requirements.get(
                model, 
                self.model_memory_requirements["default"]
            )
        return self.model_memory_requirements["default"]
        
    async def get_available_models(self) -> List[str]:
        """Get list of available Ollama models"""
        try:
            result = subprocess.run(
                ['ollama', 'list'],
                capture_output=True,
                text=True,
                check=True
            )
            
            models = []
            lines = result.stdout.strip().split('\n')[1:]  # Skip header
            for line in lines:
                if line:
                    model_name = line.split()[0]
                    models.append(model_name)
                    
            return models
        except Exception as e:
            logger.error(f"Error listing Ollama models: {e}")
            return []
            
    def can_allocate(self, memory_mb: int) -> bool:
        """Check if the requested memory can be allocated"""
        allocated_memory = sum(alloc.memory_mb for alloc in self.memory_tracker.values())
        available_memory = self.max_memory_mb - allocated_memory
        return memory_mb <= available_memory and len(self.memory_tracker) < self.max_concurrent_tasks


# Global instance
gpu_resource_manager = GPUResourceManager()
