"""Basic test to verify the SmaugNode project structure"""

import pytest
import sys
from pathlib import Path

# Add src to path for testing
src_path = Path(__file__).parent.parent / "src"
sys.path.insert(0, str(src_path))

def test_imports():
    """Test that all main modules can be imported"""
    
    # Test main module
    from smaugnode import main
    assert main is not None
    
    # Test models
    from smaugnode.models.requests import TaskRequest, TaskResponse, TaskType, TaskStatus
    from smaugnode.models.requests import HealthResponse, SystemInfoResponse
    
    # Test that we can create model instances
    task_request = TaskRequest(
        task_id="test-123",
        task_type=TaskType.GPU_INFERENCE,
        description="Test task",
        parameters={"model": "test", "prompt": "hello"}
    )
    
    assert task_request.task_id == "test-123"
    assert task_request.task_type == TaskType.GPU_INFERENCE

def test_config():
    """Test configuration loading"""
    
    from smaugnode.models.config import Settings
    
    settings = Settings()
    
    # Test default values
    assert settings.service.port == 8200
    assert settings.gpu.max_concurrent_tasks == 4
    assert settings.tasks.sync_threshold_seconds == 25

def test_task_types():
    """Test task type enumeration"""
    
    from smaugnode.models.requests import TaskType
    
    # Test all expected task types exist
    assert TaskType.GPU_INFERENCE == "gpu_inference"
    assert TaskType.PYTHON_SCRIPT == "python_script"
    assert TaskType.SHELL_COMMAND == "shell_command"
    assert TaskType.MODEL_TRAINING == "model_training"

def test_auth_utilities():
    """Test JWT authentication utilities"""
    
    from smaugnode.utils.auth import create_jwt_token, verify_jwt_token
    
    # Test token creation
    data = {"sub": "test_user", "permissions": ["execute_tasks"]}
    token = create_jwt_token(data)
    assert isinstance(token, str)
    assert len(token) > 20
    
    # Test token verification
    payload = verify_jwt_token(token)
    assert payload["sub"] == "test_user"
    assert "execute_tasks" in payload["permissions"]
    assert "iss" in payload
    assert "exp" in payload

def test_project_structure():
    """Test that required project files exist"""
    
    project_root = Path(__file__).parent.parent
    
    required_files = [
        "README.md",
        "CLAUDE_PLEASE_READ_ME.md", 
        "DEVELOPMENT_STATUS.md",
        "ENGINEERING_SPECIFICATION.md",
        "requirements.txt",
        "setup.sh",
        "run.py",
        "config/service_config.yaml"
    ]
    
    for file_path in required_files:
        assert (project_root / file_path).exists(), f"Missing required file: {file_path}"

if __name__ == "__main__":
    pytest.main([__file__])
