"""
SmaugNode Main Application
FastAPI service with GPU compute capabilities
"""

from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import os
import asyncio
from datetime import datetime
from typing import Dict, Any, Optional

from .api.health import router as health_router
from .api.tasks import router as tasks_router
from .api.system import router as system_router
from .models.config import Settings

# Initialize settings
settings = Settings()

# Set up logging after imports are complete
import logging
logging.basicConfig(level=settings.logging.level)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="SmaugNode Remote GPU Compute Service",
    description="Distributed GPU compute service for AI orchestration",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Security scheme
security = HTTPBearer()

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """Validate JWT token and return user info"""
    try:
        from .utils.auth import verify_jwt_token
        payload = verify_jwt_token(credentials.credentials)
        return payload
    except Exception as e:
        logger.error(f"Authentication failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

# Add routers
app.include_router(health_router, prefix="/health", tags=["Health"])
app.include_router(
    tasks_router, 
    prefix="/tasks", 
    tags=["Tasks"], 
    dependencies=[Depends(get_current_user)]
)
app.include_router(
    system_router, 
    prefix="/system", 
    tags=["System"], 
    dependencies=[Depends(get_current_user)]
)

@app.on_event("startup")
async def startup_event():
    """Initialize services on startup"""
    # Set up structured logging
    from .utils.logging_config import setup_logging
    new_logger = setup_logging(settings)
    
    # Update the global logger
    global logger
    logger = new_logger
    
    logger.info("SmaugNode starting up...")
    
    # Initialize GPU resource manager
    from .utils.gpu_manager import gpu_resource_manager
    await gpu_resource_manager.initialize()
    
    # Start background tasks
    asyncio.create_task(cleanup_completed_tasks())
    
    logger.info("SmaugNode startup complete")

@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    logger.info("SmaugNode shutting down...")
    
    # Cleanup GPU resources
    from .utils.gpu_manager import gpu_resource_manager
    await gpu_resource_manager.cleanup()
    
    logger.info("SmaugNode shutdown complete")

async def cleanup_completed_tasks():
    """Background task to cleanup completed tasks"""
    while True:
        try:
            # Import here to avoid circular import
            from .utils.task_manager import task_manager
            
            # Cleanup tasks older than 24 hours
            await task_manager.cleanup_old_tasks(retention_hours=24)
            
            await asyncio.sleep(settings.tasks.cleanup_interval_seconds)
        except Exception as e:
            logger.error(f"Error in cleanup task: {e}")
            await asyncio.sleep(60)  # Wait a minute before retrying

@app.get("/")
async def root():
    """Root endpoint with service information"""
    hostname = os.uname().nodename
    return {
        "service": "SmaugNode",
        "version": "1.0.0",
        "description": "Remote GPU Compute Service",
        "hostname": hostname,
        "status": "operational",
        "timestamp": datetime.now().isoformat(),
        "endpoints": {
            "health": "/health",
            "tasks": "/tasks",
            "system": "/system",
            "docs": "/docs"
        }
    }

@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Global exception handler"""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "detail": "An unexpected error occurred",
            "timestamp": datetime.now().isoformat()
        }
    )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8200)
