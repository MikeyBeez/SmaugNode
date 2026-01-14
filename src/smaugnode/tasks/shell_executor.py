"""
Shell Command Task Executor
Handles execution of pre-approved shell scripts
"""

import asyncio
import subprocess
import os
from typing import Dict, Any, List, Optional
from pathlib import Path
import logging
import shlex

logger = logging.getLogger(__name__)


class ShellExecutor:
    """
    Executes pre-approved shell scripts for system administration
    """
    
    def __init__(self, scripts_dir: str = None):
        if scripts_dir is None:
            # Use local directory for development, /opt for production
            import os
            if os.getenv("SMAUGNODE_ENV") == "development" or not os.access("/opt", os.W_OK):
                scripts_dir = os.path.expanduser("~/.smaugnode/scripts")
            else:
                scripts_dir = "/opt/smaugnode/scripts"
                
        self.scripts_dir = Path(scripts_dir)
        self.scripts_dir.mkdir(parents=True, exist_ok=True)
        
        # Whitelist of allowed commands for direct execution
        self.allowed_commands = {
            "nvidia-smi",
            "ollama",
            "df",
            "free",
            "uptime",
            "ps",
            "top",
            "htop",
            "nvidia-ml-py",
            "systemctl"
        }
        
        # Pre-approved script names (without .sh extension)
        self.allowed_scripts = {
            "cleanup_gpu_memory",
            "restart_ollama",
            "check_gpu_status",
            "monitor_resources",
            "backup_models",
            "update_models"
        }
        
    async def estimate_duration(self, parameters: Dict[str, Any]) -> int:
        """
        Estimate task duration - most shell commands are quick
        """
        script_name = parameters.get("script_name", "")
        
        # Longer running scripts
        if script_name in ["backup_models", "update_models"]:
            return 60
        
        return 5  # Most commands complete quickly
        
    async def execute(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute shell command or script
        
        Parameters:
            script_name: Name of pre-approved script (required)
            args: Command line arguments (optional)
            env: Environment variables (optional)
            timeout: Execution timeout in seconds (optional, default 60)
            direct_command: Direct command from whitelist (optional)
            
        Returns:
            Dictionary with execution results
        """
        script_name = parameters.get("script_name")
        direct_command = parameters.get("direct_command")
        
        if not script_name and not direct_command:
            raise ValueError("Either script_name or direct_command must be provided")
            
        args = parameters.get("args", [])
        env = parameters.get("env", {})
        timeout = parameters.get("timeout", 60)
        
        try:
            if direct_command:
                # Execute whitelisted command
                return await self._execute_direct_command(
                    direct_command, args, env, timeout
                )
            else:
                # Execute pre-approved script
                return await self._execute_script(
                    script_name, args, env, timeout
                )
                
        except Exception as e:
            logger.error(f"Shell execution failed: {e}")
            raise RuntimeError(f"Shell execution failed: {str(e)}")
            
    async def _execute_direct_command(
        self, 
        command: str, 
        args: List[str], 
        env: Dict[str, str], 
        timeout: int
    ) -> Dict[str, Any]:
        """Execute a whitelisted direct command"""
        
        # Validate command is in whitelist
        base_command = command.split()[0]
        if base_command not in self.allowed_commands:
            raise ValueError(
                f"Command '{base_command}' not in whitelist. "
                f"Allowed commands: {', '.join(sorted(self.allowed_commands))}"
            )
            
        # Special handling for certain commands
        if base_command == "nvidia-smi":
            # Add useful flags for nvidia-smi
            if not args:
                args = ["--query-gpu=name,memory.total,memory.used,memory.free,utilization.gpu,temperature.gpu",
                       "--format=csv,noheader,nounits"]
        elif base_command == "ollama":
            # Ensure safe ollama operations
            if args and args[0] not in ["list", "ps", "show"]:
                raise ValueError("Only 'list', 'ps', and 'show' ollama commands are allowed")
        elif base_command == "systemctl":
            # Only allow status checks
            if args and args[0] != "status":
                raise ValueError("Only 'systemctl status' is allowed")
                
        # Build command
        cmd = [command] + [str(arg) for arg in args]
        
        return await self._run_command(cmd, env, timeout)
        
    async def _execute_script(
        self, 
        script_name: str, 
        args: List[str], 
        env: Dict[str, str], 
        timeout: int
    ) -> Dict[str, Any]:
        """Execute a pre-approved script"""
        
        # Validate script name
        if script_name not in self.allowed_scripts:
            raise ValueError(
                f"Script '{script_name}' not in allowed list. "
                f"Allowed scripts: {', '.join(sorted(self.allowed_scripts))}"
            )
            
        # Construct script path
        script_path = self.scripts_dir / f"{script_name}.sh"
        
        if not script_path.exists():
            raise ValueError(f"Script '{script_name}' not found at {script_path}")
            
        # Ensure script is executable
        script_path.chmod(0o755)
        
        # Build command
        cmd = [str(script_path)] + [str(arg) for arg in args]
        
        return await self._run_command(cmd, env, timeout)
        
    async def _run_command(
        self, 
        cmd: List[str], 
        env: Dict[str, str], 
        timeout: int
    ) -> Dict[str, Any]:
        """Run command with timeout and capture output"""
        
        # Prepare environment
        exec_env = os.environ.copy()
        exec_env.update({str(k): str(v) for k, v in env.items()})
        
        # Log command execution
        logger.info(f"Executing command: {' '.join(cmd)}")
        
        # Execute command
        process = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            env=exec_env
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
            raise RuntimeError(f"Command execution timed out after {timeout} seconds")
            
        # Decode output
        stdout_text = stdout.decode('utf-8', errors='replace')
        stderr_text = stderr.decode('utf-8', errors='replace')
        
        # Parse structured output if possible
        output_data = None
        if cmd[0] == "nvidia-smi" and "--format=csv" in ' '.join(cmd):
            # Parse CSV output from nvidia-smi
            try:
                lines = stdout_text.strip().split('\n')
                if lines:
                    values = lines[0].split(', ')
                    if len(values) >= 6:
                        output_data = {
                            "gpu_name": values[0],
                            "memory_total_mb": int(values[1]),
                            "memory_used_mb": int(values[2]),
                            "memory_free_mb": int(values[3]),
                            "utilization_percent": int(values[4]),
                            "temperature_celsius": int(values[5])
                        }
            except Exception as e:
                logger.warning(f"Could not parse nvidia-smi output: {e}")
                
        return {
            "success": process.returncode == 0,
            "return_code": process.returncode,
            "command": ' '.join(cmd),
            "stdout": stdout_text,
            "stderr": stderr_text,
            "output_data": output_data,
            "metadata": {
                "execution_time": timeout,
                "command_type": "direct" if cmd[0] in self.allowed_commands else "script"
            }
        }
        
    def get_allowed_operations(self) -> Dict[str, List[str]]:
        """Return list of allowed operations"""
        return {
            "allowed_commands": sorted(list(self.allowed_commands)),
            "allowed_scripts": sorted(list(self.allowed_scripts))
        }
