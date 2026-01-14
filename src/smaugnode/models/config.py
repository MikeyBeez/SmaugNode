"""Configuration models for SmaugNode"""

from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings
from typing import Optional
import os

class ServiceConfig(BaseModel):
    """Service configuration"""
    host: str = "0.0.0.0"
    port: int = 8200
    workers: int = 1
    reload: bool = False

class SecurityConfig(BaseModel):
    """Security configuration"""
    jwt_secret_key: str = Field(..., description="JWT secret key")
    jwt_algorithm: str = "HS256"
    jwt_expiration_hours: int = 24

class GPUConfig(BaseModel):
    """GPU resource configuration"""
    max_memory_mb: int = 12288
    max_concurrent_tasks: int = 4
    memory_buffer_mb: int = 4096

class TasksConfig(BaseModel):
    """Task execution configuration"""
    sync_threshold_seconds: int = 25
    default_timeout_seconds: int = 300
    cleanup_interval_seconds: int = 60

class LoggingConfig(BaseModel):
    """Logging configuration"""
    level: str = "INFO"
    format: str = "json"
    file: str = "logs/smaugnode.log"

class Settings(BaseSettings):
    """Main settings class"""
    
    service: ServiceConfig = ServiceConfig()
    security: SecurityConfig = SecurityConfig(
        jwt_secret_key=os.getenv("JWT_SECRET_KEY", "change_this_in_production")
    )
    gpu: GPUConfig = GPUConfig()
    tasks: TasksConfig = TasksConfig()
    logging: LoggingConfig = LoggingConfig()
    
    # Environment settings
    env: str = Field(default="production", env="SMAUGNODE_ENV")
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        env_nested_delimiter = "__"
        extra = "ignore"  # Allow extra fields from environment

# Global settings instance
settings = Settings()
