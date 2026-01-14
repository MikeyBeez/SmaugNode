"""
Ollama Client
Handles GPU inference using Ollama API
"""

import httpx
import asyncio
import json
from typing import Dict, Any, Optional, AsyncGenerator, List
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class OllamaClient:
    """
    Async client for interacting with Ollama API
    """
    
    def __init__(self, base_url: str = "http://localhost:11434"):
        self.base_url = base_url
        self.client = httpx.AsyncClient(timeout=300.0)
        
    async def __aenter__(self):
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.client.aclose()
        
    async def generate(
        self, 
        model: str, 
        prompt: str,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        stream: bool = False,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Generate text using Ollama
        
        Args:
            model: Model name (e.g., "llama3.1:latest")
            prompt: Input prompt
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
            stream: Whether to stream the response
            **kwargs: Additional parameters for Ollama
            
        Returns:
            Response dictionary with generated text
        """
        payload = {
            "model": model,
            "prompt": prompt,
            "temperature": temperature,
            "stream": stream,
            **kwargs
        }
        
        if max_tokens:
            payload["options"] = payload.get("options", {})
            payload["options"]["num_predict"] = max_tokens
            
        start_time = datetime.now()
        
        try:
            if stream:
                return await self._generate_stream(payload, start_time)
            else:
                return await self._generate_sync(payload, start_time)
                
        except httpx.TimeoutException:
            logger.error(f"Timeout during generation with model {model}")
            raise RuntimeError(f"Generation timeout for model {model}")
        except Exception as e:
            logger.error(f"Error during generation: {e}")
            raise
            
    async def _generate_sync(self, payload: Dict[str, Any], start_time: datetime) -> Dict[str, Any]:
        """Handle synchronous generation"""
        response = await self.client.post(
            f"{self.base_url}/api/generate",
            json=payload
        )
        response.raise_for_status()
        
        result = response.json()
        end_time = datetime.now()
        
        return {
            "model": payload["model"],
            "response": result.get("response", ""),
            "total_duration_ms": int((end_time - start_time).total_seconds() * 1000),
            "prompt_eval_count": result.get("prompt_eval_count", 0),
            "eval_count": result.get("eval_count", 0),
            "context": result.get("context", []),
            "done": True
        }
        
    async def _generate_stream(self, payload: Dict[str, Any], start_time: datetime) -> Dict[str, Any]:
        """Handle streaming generation"""
        full_response = ""
        prompt_eval_count = 0
        eval_count = 0
        
        async with self.client.stream(
            "POST",
            f"{self.base_url}/api/generate",
            json=payload
        ) as response:
            response.raise_for_status()
            
            async for line in response.aiter_lines():
                if line:
                    chunk = json.loads(line)
                    if "response" in chunk:
                        full_response += chunk["response"]
                    if "prompt_eval_count" in chunk:
                        prompt_eval_count = chunk["prompt_eval_count"]
                    if "eval_count" in chunk:
                        eval_count = chunk["eval_count"]
                        
        end_time = datetime.now()
        
        return {
            "model": payload["model"],
            "response": full_response,
            "total_duration_ms": int((end_time - start_time).total_seconds() * 1000),
            "prompt_eval_count": prompt_eval_count,
            "eval_count": eval_count,
            "done": True
        }
        
    async def chat(
        self,
        model: str,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        stream: bool = False,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Chat completion using Ollama
        
        Args:
            model: Model name
            messages: List of message dicts with 'role' and 'content'
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
            stream: Whether to stream the response
            **kwargs: Additional parameters
            
        Returns:
            Response dictionary
        """
        payload = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "stream": stream,
            **kwargs
        }
        
        if max_tokens:
            payload["options"] = payload.get("options", {})
            payload["options"]["num_predict"] = max_tokens
            
        start_time = datetime.now()
        
        try:
            response = await self.client.post(
                f"{self.base_url}/api/chat",
                json=payload
            )
            response.raise_for_status()
            
            result = response.json()
            end_time = datetime.now()
            
            return {
                "model": model,
                "message": result.get("message", {}),
                "response": result.get("message", {}).get("content", ""),
                "total_duration_ms": int((end_time - start_time).total_seconds() * 1000),
                "prompt_eval_count": result.get("prompt_eval_count", 0),
                "eval_count": result.get("eval_count", 0),
                "done": True
            }
            
        except httpx.TimeoutException:
            logger.error(f"Timeout during chat with model {model}")
            raise RuntimeError(f"Chat timeout for model {model}")
        except Exception as e:
            logger.error(f"Error during chat: {e}")
            raise
            
    async def list_models(self) -> List[Dict[str, Any]]:
        """List available models"""
        try:
            response = await self.client.get(f"{self.base_url}/api/tags")
            response.raise_for_status()
            
            data = response.json()
            models = data.get("models", [])
            
            return [
                {
                    "name": model.get("name"),
                    "size": model.get("size"),
                    "modified": model.get("modified_at"),
                    "digest": model.get("digest")
                }
                for model in models
            ]
        except Exception as e:
            logger.error(f"Error listing models: {e}")
            return []
            
    async def pull_model(self, model_name: str) -> bool:
        """Pull a model if not already available"""
        try:
            response = await self.client.post(
                f"{self.base_url}/api/pull",
                json={"name": model_name, "stream": False}
            )
            response.raise_for_status()
            return True
        except Exception as e:
            logger.error(f"Error pulling model {model_name}: {e}")
            return False
            
    async def check_model(self, model_name: str) -> bool:
        """Check if a model is available"""
        models = await self.list_models()
        return any(model["name"] == model_name for model in models)
        
    async def health_check(self) -> bool:
        """Check if Ollama service is healthy"""
        try:
            response = await self.client.get(f"{self.base_url}/api/tags")
            return response.status_code == 200
        except Exception:
            return False
            
    async def embeddings(
        self,
        model: str,
        prompt: str,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Generate embeddings using Ollama
        
        Args:
            model: Model name
            prompt: Input text
            **kwargs: Additional parameters
            
        Returns:
            Response with embeddings
        """
        payload = {
            "model": model,
            "prompt": prompt,
            **kwargs
        }
        
        try:
            response = await self.client.post(
                f"{self.base_url}/api/embeddings",
                json=payload
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Error generating embeddings: {e}")
            raise


# Global client instance
ollama_client = OllamaClient()
