"""
Logging Configuration
Sets up structured logging for the SmaugNode service
"""

import logging
import sys
import json
from datetime import datetime
from typing import Any, Dict
import structlog
from pathlib import Path


class JSONFormatter(logging.Formatter):
    """Custom JSON formatter for standard logging"""
    
    def format(self, record: logging.LogRecord) -> str:
        log_data = {
            "timestamp": datetime.utcnow().isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
        }
        
        # Add exception info if present
        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)
            
        # Add extra fields
        for key, value in record.__dict__.items():
            if key not in ["name", "msg", "args", "created", "filename", "funcName",
                          "levelname", "levelno", "lineno", "module", "exc_info",
                          "exc_text", "stack_info", "pathname", "processName",
                          "process", "relativeCreated", "thread", "threadName", "msecs"]:
                log_data[key] = value
                
        return json.dumps(log_data)


def setup_logging(settings: Any) -> structlog.BoundLogger:
    """
    Configure logging for the application
    
    Args:
        settings: Application settings object
        
    Returns:
        Configured structlog logger
    """
    # Create logs directory if it doesn't exist
    if hasattr(settings, 'logging') and hasattr(settings.logging, 'file'):
        log_file = Path(settings.logging.file)
        log_file.parent.mkdir(parents=True, exist_ok=True)
    
    # Configure structlog
    structlog.configure(
        processors=[
            structlog.stdlib.add_log_level,
            structlog.stdlib.add_logger_name,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.CallsiteParameterAdder(
                parameters=[
                    structlog.processors.CallsiteParameter.FILENAME,
                    structlog.processors.CallsiteParameter.FUNC_NAME,
                    structlog.processors.CallsiteParameter.LINENO,
                ]
            ),
            structlog.processors.JSONRenderer()
        ],
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )
    
    # Configure standard library logging
    log_level = getattr(settings.logging, 'level', 'INFO') if hasattr(settings, 'logging') else 'INFO'
    
    # Remove existing handlers
    root_logger = logging.getLogger()
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(JSONFormatter())
    root_logger.addHandler(console_handler)
    
    # File handler if configured
    if hasattr(settings, 'logging') and hasattr(settings.logging, 'file'):
        file_handler = logging.FileHandler(settings.logging.file)
        file_handler.setFormatter(JSONFormatter())
        root_logger.addHandler(file_handler)
    
    # Set log level
    root_logger.setLevel(getattr(logging, log_level))
    
    # Reduce noise from third-party libraries
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    
    # Get structlog logger
    logger = structlog.get_logger("smaugnode")
    
    logger.info(
        "Logging configured",
        level=log_level,
        handlers=[type(h).__name__ for h in root_logger.handlers]
    )
    
    return logger


def get_logger(name: str) -> structlog.BoundLogger:
    """
    Get a logger instance
    
    Args:
        name: Logger name
        
    Returns:
        Configured logger
    """
    return structlog.get_logger(name)


def log_task_event(logger: structlog.BoundLogger, event: str, task_id: str, **kwargs):
    """
    Log a task-related event with consistent structure
    
    Args:
        logger: Logger instance
        event: Event type (e.g., "task_started", "task_completed")
        task_id: Task identifier
        **kwargs: Additional fields to log
    """
    logger.info(
        event,
        task_id=task_id,
        event_type="task",
        **kwargs
    )


def log_security_event(logger: structlog.BoundLogger, event: str, user: str, **kwargs):
    """
    Log a security-related event
    
    Args:
        logger: Logger instance
        event: Event type (e.g., "auth_success", "auth_failure")
        user: User identifier
        **kwargs: Additional fields to log
    """
    logger.info(
        event,
        user=user,
        event_type="security",
        **kwargs
    )


def log_performance_metric(logger: structlog.BoundLogger, metric: str, value: float, **kwargs):
    """
    Log a performance metric
    
    Args:
        logger: Logger instance
        metric: Metric name
        value: Metric value
        **kwargs: Additional fields to log
    """
    logger.info(
        "performance_metric",
        metric=metric,
        value=value,
        event_type="metric",
        **kwargs
    )
