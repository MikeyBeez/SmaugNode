"""API package"""

from .health import router as health_router
from .tasks import router as tasks_router
from .system import router as system_router

__all__ = ["health_router", "tasks_router", "system_router"]
