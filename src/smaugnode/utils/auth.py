"""
JWT Authentication Utilities
Handles token creation and verification for API security
"""

import os
from datetime import datetime, timedelta, timezone
from typing import Dict, Any, Optional
from jose import JWTError, jwt
from fastapi import HTTPException, status

# Get configuration from environment
JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "development_secret_key_change_in_production")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
JWT_EXPIRATION_HOURS = int(os.getenv("JWT_EXPIRATION_HOURS", "24"))


def create_jwt_token(data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
    """
    Create a JWT token with the given data
    
    Args:
        data: Dictionary containing the token payload
        expires_delta: Optional custom expiration time
        
    Returns:
        Encoded JWT token as string
    """
    to_encode = data.copy()
    
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(hours=JWT_EXPIRATION_HOURS)
    
    to_encode.update({
        "exp": expire,
        "iat": datetime.now(timezone.utc),
        "iss": "smaugnode",
        "aud": "nexus3"
    })
    
    encoded_jwt = jwt.encode(to_encode, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)
    return encoded_jwt


def verify_jwt_token(token: str) -> Dict[str, Any]:
    """
    Verify and decode a JWT token
    
    Args:
        token: JWT token string to verify
        
    Returns:
        Decoded token payload
        
    Raises:
        HTTPException: If token is invalid or expired
    """
    try:
        payload = jwt.decode(
            token, 
            JWT_SECRET_KEY, 
            algorithms=[JWT_ALGORITHM],
            options={"verify_aud": False}  # We'll verify audience manually if needed
        )
        
        # Additional validation
        if payload.get("iss") != "smaugnode" and payload.get("iss") != "nexus3":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token issuer"
            )
            
        return payload
        
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired"
        )
    except JWTError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Could not validate credentials: {str(e)}"
        )


def create_service_token() -> str:
    """
    Create a service-to-service authentication token
    Used for Nexus3 to authenticate with SmaugNode
    
    Returns:
        JWT token for service authentication
    """
    data = {
        "sub": "nexus3",
        "type": "service",
        "permissions": ["execute_tasks", "system_info", "health_check"]
    }
    return create_jwt_token(data)


def validate_permissions(payload: Dict[str, Any], required_permission: str) -> bool:
    """
    Check if the token has the required permission
    
    Args:
        payload: Decoded JWT payload
        required_permission: Permission to check for
        
    Returns:
        True if permission is granted, False otherwise
    """
    permissions = payload.get("permissions", [])
    return required_permission in permissions or "*" in permissions
