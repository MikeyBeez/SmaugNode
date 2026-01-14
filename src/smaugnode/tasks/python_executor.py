"""
Python Script Task Executor
Handles execution of Python scripts with sandboxing
"""

import asyncio
import subprocess
import tempfile
import os
import json
from typing import Dict, Any, Optional
from pathlib import Path
import logging
import sys

logger = logging.getLogger(__name__)


class PythonExecutor:
    """
    Executes Python scripts in a controlled environment
    """
    
    def __init__(self, working_dir: str = "/tmp/smaugnode/python_tasks"):
        self.working_dir = Path(working_dir)
        self.working_dir.mkdir(parents=True, exist_ok=True)
        
    async def estimate_duration(self, parameters: Dict[str, Any]) -> int:
        """
        Estimate task duration - Python scripts are hard to estimate
        Default to 30 seconds
        """
        # Could analyze script complexity in the future
        return parameters.get("estimated_duration", 30)
        
    async def execute(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute Python script
        
        Parameters:
            script: Python code to execute (required)
            args: Command line arguments (optional)
            env: Environment variables (optional)
            working_directory: Working directory (optional)
            timeout: Execution timeout in seconds (optional, default 300)
            requirements: List of pip packages to install (optional)
            
        Returns:
            Dictionary with execution results
        """
        script = parameters.get("script")
        if not script:
            raise ValueError("Script parameter is required")
            
        args = parameters.get("args", [])
        env = parameters.get("env", {})
        working_directory = parameters.get("working_directory")
        timeout = parameters.get("timeout", 300)
        requirements = parameters.get("requirements", [])
        
        # Create temporary directory for this execution
        with tempfile.TemporaryDirectory(dir=self.working_dir) as temp_dir:
            temp_path = Path(temp_dir)
            
            # Write script to file
            script_file = temp_path / "script.py"
            script_file.write_text(script)
            
            # Set up virtual environment if requirements specified
            if requirements:
                await self._setup_venv(temp_path, requirements)
                python_executable = str(temp_path / "venv" / "bin" / "python")
            else:
                python_executable = sys.executable
                
            # Prepare command
            cmd = [python_executable, str(script_file)] + [str(arg) for arg in args]
            
            # Prepare environment
            exec_env = os.environ.copy()
            exec_env.update({str(k): str(v) for k, v in env.items()})
            
            # Set working directory
            cwd = working_directory if working_directory else temp_dir
            
            try:
                # Execute script
                process = await asyncio.create_subprocess_exec(
                    *cmd,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                    env=exec_env,
                    cwd=cwd
                )
                
                # Wait for completion with timeout
                try:
                    stdout, stderr = await asyncio.wait_for(
                        process.communicate(),
                        timeout=timeout
                    )
                except asyncio.TimeoutError:
                    process.kill()
                    await process.wait()
                    raise RuntimeError(f"Script execution timed out after {timeout} seconds")
                    
                # Decode output
                stdout_text = stdout.decode('utf-8', errors='replace')
                stderr_text = stderr.decode('utf-8', errors='replace')
                
                # Try to parse output as JSON if possible
                output_data = None
                try:
                    output_data = json.loads(stdout_text)
                except (json.JSONDecodeError, ValueError):
                    # Not JSON, keep as text
                    pass
                    
                # Check for output files
                output_files = self._collect_output_files(temp_path)
                
                return {
                    "success": process.returncode == 0,
                    "return_code": process.returncode,
                    "stdout": stdout_text,
                    "stderr": stderr_text,
                    "output_data": output_data,
                    "output_files": output_files,
                    "metadata": {
                        "python_version": f"{sys.version_info.major}.{sys.version_info.minor}",
                        "working_directory": str(cwd),
                        "had_requirements": bool(requirements)
                    }
                }
                
            except Exception as e:
                logger.error(f"Python script execution failed: {e}")
                raise RuntimeError(f"Script execution failed: {str(e)}")
                
    async def _setup_venv(self, temp_path: Path, requirements: list):
        """Set up virtual environment with requirements"""
        venv_path = temp_path / "venv"
        
        # Create virtual environment
        create_venv_cmd = [sys.executable, "-m", "venv", str(venv_path)]
        process = await asyncio.create_subprocess_exec(
            *create_venv_cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        await process.communicate()
        
        if process.returncode != 0:
            raise RuntimeError("Failed to create virtual environment")
            
        # Install requirements
        pip_executable = str(venv_path / "bin" / "pip")
        
        # Upgrade pip first
        upgrade_cmd = [pip_executable, "install", "--upgrade", "pip"]
        process = await asyncio.create_subprocess_exec(
            *upgrade_cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        await process.communicate()
        
        # Install requirements
        if requirements:
            install_cmd = [pip_executable, "install"] + requirements
            process = await asyncio.create_subprocess_exec(
                *install_cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            stdout, stderr = await process.communicate()
            
            if process.returncode != 0:
                raise RuntimeError(
                    f"Failed to install requirements: {stderr.decode('utf-8', errors='replace')}"
                )
                
    def _collect_output_files(self, temp_path: Path) -> Dict[str, Any]:
        """Collect any output files generated by the script"""
        output_files = {}
        
        # Define patterns for output files to collect
        output_patterns = ["*.json", "*.csv", "*.txt", "*.log", "output.*"]
        
        for pattern in output_patterns:
            for file_path in temp_path.glob(pattern):
                if file_path.is_file() and file_path.name != "script.py":
                    try:
                        # Try to read as text
                        content = file_path.read_text()
                        
                        # Try to parse as JSON
                        try:
                            content = json.loads(content)
                        except (json.JSONDecodeError, ValueError):
                            pass
                            
                        output_files[file_path.name] = content
                    except Exception as e:
                        logger.warning(f"Could not read output file {file_path}: {e}")
                        
        return output_files
