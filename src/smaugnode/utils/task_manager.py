"""
Task Manager
Manages task lifecycle, state, and persistence
"""

import asyncio
from typing import Dict, List, Optional, Any
from datetime import datetime
from collections import defaultdict
import json
import os
from pathlib import Path

from ..models.requests import TaskRequest, TaskResponse, TaskStatus, TaskType
import logging

logger = logging.getLogger(__name__)


class TaskInfo:
    """Internal task information container"""
    def __init__(self, task_request: TaskRequest):
        self.task_id = task_request.task_id
        self.task_type = task_request.task_type
        self.description = task_request.description
        self.parameters = task_request.parameters
        self.priority = task_request.priority
        self.timeout_seconds = task_request.timeout_seconds
        
        self.status = TaskStatus.PENDING
        self.result = None
        self.error = None
        self.processing_time = 0.0
        self.metadata = {}
        
        self.created_at = datetime.now()
        self.started_at = None
        self.completed_at = None
        
        # For cancellation
        self.cancel_event = asyncio.Event()
        
    def to_response(self) -> TaskResponse:
        """Convert to API response model"""
        return TaskResponse(
            task_id=self.task_id,
            status=self.status,
            result=self.result,
            error=self.error,
            processing_time=self.processing_time,
            metadata=self.metadata,
            created_at=self.created_at,
            started_at=self.started_at,
            completed_at=self.completed_at
        )


class TaskManager:
    """
    Manages task lifecycle and state
    """
    
    def __init__(self, persistence_dir: str = "/tmp/smaugnode/tasks"):
        self.tasks: Dict[str, TaskInfo] = {}
        self.persistence_dir = Path(persistence_dir)
        self.persistence_dir.mkdir(parents=True, exist_ok=True)
        
        # Statistics tracking
        self.stats = defaultdict(int)
        self._lock = asyncio.Lock()
        
        # Load existing tasks on startup
        asyncio.create_task(self._load_persisted_tasks())
        
    async def create_task(self, task_request: TaskRequest) -> TaskInfo:
        """Create a new task"""
        async with self._lock:
            if task_request.task_id in self.tasks:
                raise ValueError(f"Task {task_request.task_id} already exists")
                
            task_info = TaskInfo(task_request)
            self.tasks[task_request.task_id] = task_info
            self.stats["tasks_created"] += 1
            
            # Persist task
            await self._persist_task(task_info)
            
            logger.info(f"Created task {task_request.task_id} of type {task_request.task_type}")
            return task_info
            
    async def get_task(self, task_id: str) -> Optional[TaskResponse]:
        """Get task information"""
        async with self._lock:
            task_info = self.tasks.get(task_id)
            if task_info:
                return task_info.to_response()
            
            # Try loading from persistence
            persisted = await self._load_task_from_disk(task_id)
            if persisted:
                return persisted.to_response()
                
            return None
            
    async def update_task_status(self, task_id: str, status: TaskStatus, **kwargs):
        """Update task status"""
        async with self._lock:
            task_info = self.tasks.get(task_id)
            if not task_info:
                logger.warning(f"Task {task_id} not found for status update")
                return
                
            task_info.status = status
            
            # Update timestamps
            if status == TaskStatus.RUNNING and "started_at" in kwargs:
                task_info.started_at = kwargs["started_at"]
            elif status in [TaskStatus.COMPLETED, TaskStatus.FAILED]:
                task_info.completed_at = datetime.now()
                
            # Update stats
            self.stats[f"tasks_{status.value}"] += 1
            
            # Persist changes
            await self._persist_task(task_info)
            
            logger.info(f"Updated task {task_id} status to {status}")
            
    async def complete_task(self, task_id: str, result: Dict[str, Any], 
                          processing_time: float, metadata: Dict[str, Any] = None):
        """Mark task as completed with results"""
        async with self._lock:
            task_info = self.tasks.get(task_id)
            if not task_info:
                logger.warning(f"Task {task_id} not found for completion")
                return
                
            task_info.status = TaskStatus.COMPLETED
            task_info.result = result
            task_info.processing_time = processing_time
            task_info.completed_at = datetime.now()
            
            if metadata:
                task_info.metadata.update(metadata)
                
            self.stats["tasks_completed"] += 1
            self.stats["total_processing_time"] += processing_time
            
            await self._persist_task(task_info)
            
            logger.info(f"Completed task {task_id} in {processing_time:.2f}s")
            
    async def fail_task(self, task_id: str, error: str, 
                       processing_time: float, metadata: Dict[str, Any] = None):
        """Mark task as failed with error"""
        async with self._lock:
            task_info = self.tasks.get(task_id)
            if not task_info:
                logger.warning(f"Task {task_id} not found for failure")
                return
                
            task_info.status = TaskStatus.FAILED
            task_info.error = error
            task_info.processing_time = processing_time
            task_info.completed_at = datetime.now()
            
            if metadata:
                task_info.metadata.update(metadata)
                
            self.stats["tasks_failed"] += 1
            
            await self._persist_task(task_info)
            
            logger.error(f"Task {task_id} failed: {error}")
            
    async def cancel_task(self, task_id: str) -> bool:
        """Cancel a running task"""
        async with self._lock:
            task_info = self.tasks.get(task_id)
            if not task_info:
                return False
                
            if task_info.status not in [TaskStatus.PENDING, TaskStatus.RUNNING]:
                return False
                
            # Set cancel event for running tasks
            task_info.cancel_event.set()
            
            task_info.status = TaskStatus.CANCELLED
            task_info.completed_at = datetime.now()
            
            self.stats["tasks_cancelled"] += 1
            
            await self._persist_task(task_info)
            
            logger.info(f"Cancelled task {task_id}")
            return True
            
    async def list_tasks(self, status: Optional[TaskStatus] = None, 
                        limit: int = 100) -> List[TaskResponse]:
        """List tasks with optional filtering"""
        async with self._lock:
            tasks = list(self.tasks.values())
            
            # Filter by status if specified
            if status:
                tasks = [t for t in tasks if t.status == status]
                
            # Sort by creation time (newest first)
            tasks.sort(key=lambda t: t.created_at, reverse=True)
            
            # Apply limit
            tasks = tasks[:limit]
            
            return [t.to_response() for t in tasks]
            
    async def get_statistics(self) -> Dict[str, Any]:
        """Get task execution statistics"""
        async with self._lock:
            avg_processing_time = 0
            if self.stats["tasks_completed"] > 0:
                avg_processing_time = self.stats["total_processing_time"] / self.stats["tasks_completed"]
                
            return {
                "tasks_created": self.stats["tasks_created"],
                "tasks_pending": self.stats.get("tasks_pending", 0),
                "tasks_running": self.stats.get("tasks_running", 0),
                "tasks_completed": self.stats["tasks_completed"],
                "tasks_failed": self.stats["tasks_failed"],
                "tasks_cancelled": self.stats.get("tasks_cancelled", 0),
                "average_processing_time": avg_processing_time,
                "active_tasks": len([t for t in self.tasks.values() 
                                   if t.status in [TaskStatus.PENDING, TaskStatus.RUNNING]])
            }
            
    async def cleanup_old_tasks(self, retention_hours: int = 24):
        """Remove old completed tasks"""
        async with self._lock:
            now = datetime.now()
            to_remove = []
            
            for task_id, task_info in self.tasks.items():
                if task_info.status in [TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.CANCELLED]:
                    if task_info.completed_at:
                        age = (now - task_info.completed_at).total_seconds() / 3600
                        if age > retention_hours:
                            to_remove.append(task_id)
                            
            for task_id in to_remove:
                del self.tasks[task_id]
                # Remove persisted file
                task_file = self.persistence_dir / f"{task_id}.json"
                if task_file.exists():
                    task_file.unlink()
                    
            if to_remove:
                logger.info(f"Cleaned up {len(to_remove)} old tasks")
                
    async def _persist_task(self, task_info: TaskInfo):
        """Persist task to disk"""
        try:
            task_file = self.persistence_dir / f"{task_info.task_id}.json"
            
            data = {
                "task_id": task_info.task_id,
                "task_type": task_info.task_type.value,
                "description": task_info.description,
                "parameters": task_info.parameters,
                "priority": task_info.priority,
                "status": task_info.status.value,
                "result": task_info.result,
                "error": task_info.error,
                "processing_time": task_info.processing_time,
                "metadata": task_info.metadata,
                "created_at": task_info.created_at.isoformat() if task_info.created_at else None,
                "started_at": task_info.started_at.isoformat() if task_info.started_at else None,
                "completed_at": task_info.completed_at.isoformat() if task_info.completed_at else None
            }
            
            with open(task_file, 'w') as f:
                json.dump(data, f, indent=2)
                
        except Exception as e:
            logger.error(f"Failed to persist task {task_info.task_id}: {e}")
            
    async def _load_task_from_disk(self, task_id: str) -> Optional[TaskInfo]:
        """Load task from disk"""
        try:
            task_file = self.persistence_dir / f"{task_id}.json"
            if not task_file.exists():
                return None
                
            with open(task_file, 'r') as f:
                data = json.load(f)
                
            # Reconstruct task info
            task_request = TaskRequest(
                task_id=data["task_id"],
                task_type=TaskType(data["task_type"]),
                description=data["description"],
                parameters=data["parameters"],
                priority=data["priority"]
            )
            
            task_info = TaskInfo(task_request)
            task_info.status = TaskStatus(data["status"])
            task_info.result = data.get("result")
            task_info.error = data.get("error")
            task_info.processing_time = data.get("processing_time", 0.0)
            task_info.metadata = data.get("metadata", {})
            
            # Restore timestamps
            if data.get("created_at"):
                task_info.created_at = datetime.fromisoformat(data["created_at"])
            if data.get("started_at"):
                task_info.started_at = datetime.fromisoformat(data["started_at"])
            if data.get("completed_at"):
                task_info.completed_at = datetime.fromisoformat(data["completed_at"])
                
            return task_info
            
        except Exception as e:
            logger.error(f"Failed to load task {task_id} from disk: {e}")
            return None
            
    async def _load_persisted_tasks(self):
        """Load all persisted tasks on startup"""
        try:
            for task_file in self.persistence_dir.glob("*.json"):
                task_id = task_file.stem
                task_info = await self._load_task_from_disk(task_id)
                if task_info:
                    self.tasks[task_id] = task_info
                    
            logger.info(f"Loaded {len(self.tasks)} persisted tasks")
            
        except Exception as e:
            logger.error(f"Failed to load persisted tasks: {e}")


# Global task manager instance
task_manager = TaskManager()
