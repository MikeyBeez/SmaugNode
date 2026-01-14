"""Task execution API endpoints"""

from fastapi import APIRouter, HTTPException, BackgroundTasks, Depends
from typing import Dict, List
import asyncio
import time
import uuid
from datetime import datetime

from ..models.requests import TaskRequest, TaskResponse, TaskType, TaskStatus
from ..utils.task_manager import task_manager
from ..utils.gpu_manager import gpu_resource_manager
from ..tasks.gpu_inference import GPUInferenceExecutor
from ..tasks.python_executor import PythonExecutor
from ..tasks.shell_executor import ShellExecutor

router = APIRouter()

# Task executors
executors = {
    TaskType.GPU_INFERENCE: GPUInferenceExecutor(),
    TaskType.PYTHON_SCRIPT: PythonExecutor(),
    TaskType.SHELL_COMMAND: ShellExecutor(),
    # TaskType.MODEL_TRAINING: ModelTrainingExecutor(),  # Future implementation
}

@router.post("", response_model=TaskResponse)
async def submit_task(
    task_request: TaskRequest,
    background_tasks: BackgroundTasks
):
    """
    Submit a task for execution
    
    Supports both synchronous and asynchronous execution:
    - Tasks estimated to complete quickly (<25s) execute synchronously
    - Long-running tasks return immediately with task_id for polling
    """
    
    # Validate task type
    if task_request.task_type not in executors:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported task type: {task_request.task_type}"
        )
    
    try:
        # Get the appropriate executor
        executor = executors[task_request.task_type]
        
        # Estimate task duration
        estimated_duration = await executor.estimate_duration(task_request.parameters)
        
        # Check if we should execute synchronously or asynchronously
        sync_threshold = 25  # seconds - configurable via settings
        
        if estimated_duration <= sync_threshold:
            # Execute synchronously
            return await _execute_task_sync(task_request, executor)
        else:
            # Execute asynchronously
            return await _execute_task_async(task_request, executor, background_tasks)
            
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to submit task: {str(e)}"
        )

async def _execute_task_sync(task_request: TaskRequest, executor) -> TaskResponse:
    """Execute task synchronously and return result immediately"""
    
    start_time = time.time()
    
    try:
        # Allocate GPU resources if needed
        resource_allocation = None
        if task_request.task_type == TaskType.GPU_INFERENCE:
            resource_allocation = await gpu_resource_manager.allocate_resources(task_request)
        
        # Execute the task
        result = await executor.execute(task_request.parameters)
        
        processing_time = time.time() - start_time
        
        return TaskResponse(
            task_id=task_request.task_id,
            status=TaskStatus.COMPLETED,
            result=result,
            processing_time=processing_time,
            metadata={
                "execution_mode": "synchronous",
                "resource_allocation": resource_allocation.to_dict() if resource_allocation else None
            }
        )
        
    except Exception as e:
        processing_time = time.time() - start_time
        
        return TaskResponse(
            task_id=task_request.task_id,
            status=TaskStatus.FAILED,
            error=str(e),
            processing_time=processing_time,
            metadata={"execution_mode": "synchronous"}
        )
    
    finally:
        # Release GPU resources
        if resource_allocation:
            await gpu_resource_manager.release_resources(resource_allocation)

async def _execute_task_async(
    task_request: TaskRequest, 
    executor, 
    background_tasks: BackgroundTasks
) -> TaskResponse:
    """Submit task for asynchronous execution"""
    
    # Create task entry in task manager
    task_info = await task_manager.create_task(task_request)
    
    # Schedule background execution
    background_tasks.add_task(
        _execute_background_task,
        task_request,
        executor
    )
    
    return TaskResponse(
        task_id=task_request.task_id,
        status=TaskStatus.RUNNING,
        processing_time=0.0,
        estimated_duration=await executor.estimate_duration(task_request.parameters),
        metadata={
            "execution_mode": "asynchronous",
            "message": f"Task {task_request.task_id} submitted for background execution"
        }
    )

async def _execute_background_task(task_request: TaskRequest, executor):
    """Execute task in background and update task manager"""
    
    start_time = time.time()
    resource_allocation = None
    
    try:
        # Update task status to running
        await task_manager.update_task_status(
            task_request.task_id, 
            TaskStatus.RUNNING,
            started_at=datetime.now()
        )
        
        # Allocate GPU resources if needed
        if task_request.task_type == TaskType.GPU_INFERENCE:
            resource_allocation = await gpu_resource_manager.allocate_resources(task_request)
        
        # Execute the task
        result = await executor.execute(task_request.parameters)
        
        processing_time = time.time() - start_time
        
        # Update task with results
        await task_manager.complete_task(
            task_request.task_id,
            result=result,
            processing_time=processing_time,
            metadata={
                "execution_mode": "asynchronous",
                "resource_allocation": resource_allocation.to_dict() if resource_allocation else None
            }
        )
        
    except Exception as e:
        processing_time = time.time() - start_time
        
        # Update task with error
        await task_manager.fail_task(
            task_request.task_id,
            error=str(e),
            processing_time=processing_time,
            metadata={"execution_mode": "asynchronous"}
        )
    
    finally:
        # Release GPU resources
        if resource_allocation:
            await gpu_resource_manager.release_resources(resource_allocation)

@router.get("/{task_id}", response_model=TaskResponse)
async def get_task_status(task_id: str):
    """Get status and results of a task"""
    
    task_info = await task_manager.get_task(task_id)
    
    if not task_info:
        raise HTTPException(
            status_code=404,
            detail=f"Task {task_id} not found"
        )
    
    return task_info

@router.delete("/{task_id}")
async def cancel_task(task_id: str):
    """Cancel a running task"""
    
    success = await task_manager.cancel_task(task_id)
    
    if not success:
        raise HTTPException(
            status_code=404,
            detail=f"Task {task_id} not found or cannot be cancelled"
        )
    
    return {
        "task_id": task_id,
        "status": "cancelled",
        "message": "Task cancelled successfully"
    }

@router.get("", response_model=List[TaskResponse])
async def list_tasks(
    status: TaskStatus = None,
    limit: int = 100
):
    """List tasks with optional status filtering"""
    
    tasks = await task_manager.list_tasks(status=status, limit=limit)
    return tasks

@router.get("/stats/summary")
async def get_task_stats():
    """Get task execution statistics"""
    
    stats = await task_manager.get_statistics()
    gpu_stats = await gpu_resource_manager.get_statistics()
    
    return {
        "task_statistics": stats,
        "gpu_statistics": gpu_stats,
        "timestamp": datetime.now().isoformat()
    }
