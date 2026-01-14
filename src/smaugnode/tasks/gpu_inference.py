"""
GPU Inference Task Executor
Handles GPU-based inference tasks using Ollama
"""

import asyncio
from typing import Dict, Any, Optional
from datetime import datetime
import logging

from ..utils.ollama_client import ollama_client
from ..utils.gpu_manager import gpu_resource_manager

logger = logging.getLogger(__name__)


class GPUInferenceExecutor:
    """
    Executes GPU inference tasks using Ollama
    """
    
    async def estimate_duration(self, parameters: Dict[str, Any]) -> int:
        """
        Estimate task duration in seconds
        
        Based on model size and input complexity
        """
        model = parameters.get("model", "llama3.1:latest")
        prompt = parameters.get("prompt", "")
        max_tokens = parameters.get("max_tokens", 512)
        
        # Base estimates per model (seconds)
        model_base_times = {
            "llama3.1:70b": 30,
            "llama3.1:latest": 15,
            "llama3.1:8b": 10,
            "mistral:latest": 8,
            "codellama:latest": 12,
            "phi3:latest": 5,
            "gemma2:latest": 8,
            "qwen2.5:latest": 8
        }
        
        base_time = model_base_times.get(model, 10)
        
        # Adjust for prompt length
        prompt_words = len(prompt.split())
        if prompt_words > 1000:
            base_time += 10
        elif prompt_words > 500:
            base_time += 5
            
        # Adjust for max tokens
        if max_tokens > 1000:
            base_time += 15
        elif max_tokens > 500:
            base_time += 8
            
        return base_time
        
    async def execute(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute GPU inference task
        
        Parameters:
            model: Model name (required)
            prompt: Input prompt (required)
            temperature: Sampling temperature (optional, default 0.7)
            max_tokens: Maximum tokens to generate (optional)
            system: System prompt (optional)
            messages: Chat messages for chat models (optional)
            stream: Whether to stream responses (optional, default False)
            
        Returns:
            Dictionary with inference results
        """
        # Extract parameters
        model = parameters.get("model")
        prompt = parameters.get("prompt")
        messages = parameters.get("messages")
        
        if not model:
            raise ValueError("Model parameter is required")
            
        if not prompt and not messages:
            raise ValueError("Either prompt or messages must be provided")
            
        # Check if model is available
        if not await ollama_client.check_model(model):
            available_models = await ollama_client.list_models()
            available_names = [m["name"] for m in available_models]
            raise ValueError(
                f"Model '{model}' not available. Available models: {', '.join(available_names)}"
            )
            
        temperature = parameters.get("temperature", 0.7)
        max_tokens = parameters.get("max_tokens")
        system = parameters.get("system")
        stream = parameters.get("stream", False)
        
        try:
            start_time = datetime.now()
            
            # Use chat API if messages provided, otherwise use generate
            if messages:
                # Ensure messages is a list
                if not isinstance(messages, list):
                    messages = [{"role": "user", "content": str(messages)}]
                    
                # Add system message if provided
                if system and not any(m.get("role") == "system" for m in messages):
                    messages.insert(0, {"role": "system", "content": system})
                    
                result = await ollama_client.chat(
                    model=model,
                    messages=messages,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    stream=stream
                )
            else:
                # Build prompt with system if provided
                full_prompt = prompt
                if system:
                    full_prompt = f"{system}\n\n{prompt}"
                    
                result = await ollama_client.generate(
                    model=model,
                    prompt=full_prompt,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    stream=stream
                )
                
            end_time = datetime.now()
            duration_ms = int((end_time - start_time).total_seconds() * 1000)
            
            # Get GPU stats after inference
            gpu_info = gpu_resource_manager.get_gpu_info()
            
            return {
                "success": True,
                "model": model,
                "response": result.get("response", ""),
                "message": result.get("message", {}),
                "prompt_tokens": result.get("prompt_eval_count", 0),
                "completion_tokens": result.get("eval_count", 0),
                "total_tokens": result.get("prompt_eval_count", 0) + result.get("eval_count", 0),
                "duration_ms": duration_ms,
                "tokens_per_second": self._calculate_tokens_per_second(
                    result.get("eval_count", 0), 
                    duration_ms
                ),
                "gpu_stats": {
                    "utilization_percent": gpu_info.get("utilization_percent", 0),
                    "memory_used_mb": gpu_info.get("memory_used_mb", 0),
                    "temperature_celsius": gpu_info.get("temperature_celsius", 0)
                },
                "metadata": {
                    "temperature": temperature,
                    "max_tokens": max_tokens,
                    "model_info": {
                        "name": model,
                        "parameters": await self._get_model_parameters(model)
                    }
                }
            }
            
        except Exception as e:
            logger.error(f"GPU inference failed: {e}")
            raise RuntimeError(f"Inference failed: {str(e)}")
            
    def _calculate_tokens_per_second(self, tokens: int, duration_ms: int) -> float:
        """Calculate tokens per second"""
        if duration_ms <= 0:
            return 0.0
        return round(tokens / (duration_ms / 1000), 2)
        
    async def _get_model_parameters(self, model: str) -> Dict[str, Any]:
        """Get model parameter count estimate"""
        # Estimates based on model names
        param_estimates = {
            "llama3.1:70b": "70B",
            "llama3.1:latest": "8B",
            "llama3.1:8b": "8B",
            "mistral:latest": "7B",
            "codellama:latest": "13B",
            "phi3:latest": "3.8B",
            "gemma2:latest": "9B",
            "qwen2.5:latest": "7B"
        }
        
        return {
            "estimated_parameters": param_estimates.get(model, "Unknown"),
            "context_length": 4096  # Default, could be model-specific
        }
