"""Request and response models for SmaugNode API"""

from pydantic import BaseModel, Field
from typing import Dict, Any, Optional, List
from datetime import datetime
from enum import Enum

class TaskType(str, Enum):
    """Task types supported by SmaugNode"""
    GPU_INFERENCE = "gpu_inference"
    PYTHON_SCRIPT = "python_script"
    SHELL_COMMAND = "shell_command"
    MODEL_TRAINING = "model_training"

class TaskStatus(str, Enum):
    """Task execution status"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

class TaskRequest(BaseModel):
    """Request model for task submission"""
    task_id: str = Field(..., description="Unique task identifier")
    task_type: TaskType = Field(..., description="Type of task to execute")
    description: str = Field(..., description="Human readable task description")
    parameters: Dict[str, Any] = Field(default_factory=dict, description="Task-specific parameters")
    priority: int = Field(default=5, ge=1, le=10, description="Task priority (1=low, 10=high)")
    timeout_seconds: Optional[int] = Field(default=None, description="Task timeout in seconds")

class TaskResponse(BaseModel):
    """Response model for task execution"""
    task_id: str
    status: TaskStatus
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    processing_time: float
    estimated_duration: Optional[int] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.now)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

class GPUInfo(BaseModel):
    """GPU information model"""
    gpu_available: bool
    gpu_count: int = 0
    gpu_name: Optional[str] = None
    gpu_memory_total_mb: int = 0
    gpu_memory_free_mb: int = 0
    gpu_utilization_percent: float = 0.0
    gpu_temperature_c: Optional[float] = None

class SystemResources(BaseModel):
    """System resource information"""
    cpu_cores: int
    cpu_usage_percent: float
    memory_total_gb: float
    memory_free_gb: float
    memory_usage_percent: float
    disk_total_gb: float
    disk_free_gb: float
    disk_usage_percent: float

class ServiceInfo(BaseModel):
    """Service availability information"""
    ollama_available: bool = False
    ollama_models: List[str] = Field(default_factory=list)
    redis_available: bool = False
    docker_available: bool = False

class HealthResponse(BaseModel):
    """Health check response model"""
    status: str = "healthy"
    hostname: str
    capabilities: List[str]
    resources: SystemResources
    gpu: GPUInfo
    services: ServiceInfo
    uptime_seconds: float
    timestamp: datetime = Field(default_factory=datetime.now)

class SystemInfoResponse(BaseModel):
    """Detailed system information response"""
    system: Dict[str, Any]
    storage: Dict[str, Any]
    memory: Dict[str, Any]
    gpu: GPUInfo
    network: Dict[str, Any]
    services: ServiceInfo
    timestamp: datetime = Field(default_factory=datetime.now)

class ErrorResponse(BaseModel):
    """Error response model"""
    error: str
    detail: str
    timestamp: datetime = Field(default_factory=datetime.now)
    request_id: Optional[str] = None
