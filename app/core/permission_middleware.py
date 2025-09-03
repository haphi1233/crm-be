"""
Permission middleware for automatic authorization checking.
"""
from typing import Callable, List, Dict, Any
from fastapi import Request, Response, HTTPException, status
from fastapi.routing import APIRoute
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.authorization import PermissionChecker, AuthorizationError
from app.core.auth_utils import get_user_from_token
from app.common.enums.permissions import Permission
from app.common.enums.roles import Role


class PermissionMiddleware(BaseHTTPMiddleware):
    """
    Middleware to automatically check permissions based on endpoint configuration.
    """
    
    def __init__(self, app, endpoint_permissions: Dict[str, Dict[str, List[Permission]]] = None):
        super().__init__(app)
        self.endpoint_permissions = endpoint_permissions or {}
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Process request and check permissions if configured."""
        
        # Skip permission check for certain paths
        skip_paths = ["/docs", "/redoc", "/openapi.json", "/api/auth/login", "/api/health"]
        if any(request.url.path.startswith(path) for path in skip_paths):
            return await call_next(request)
        
        # Check if endpoint has permission requirements
        endpoint_key = f"{request.method}:{request.url.path}"
        required_permissions = self.endpoint_permissions.get(endpoint_key)
        
        if required_permissions:
            # Extract token and get user
            authorization = request.headers.get("Authorization")
            if not authorization or not authorization.startswith("Bearer "):
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Authorization token required"
                )
            
            token = authorization.split(" ")[1]
            try:
                user = await get_user_from_token(token)
                if not user:
                    raise HTTPException(
                        status_code=status.HTTP_401_UNAUTHORIZED,
                        detail="Invalid or expired token"
                    )
                
                # Check permissions
                for permission in required_permissions:
                    if not PermissionChecker.has_permission(user, permission):
                        raise AuthorizationError(f"Missing permission: {permission.value}")
                
                # Add user to request state for use in endpoints
                request.state.current_user = user
                
            except Exception as e:
                if isinstance(e, (HTTPException, AuthorizationError)):
                    raise
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Authentication failed"
                )
        
        return await call_next(request)


# Endpoint permission configuration
ENDPOINT_PERMISSIONS: Dict[str, List[Permission]] = {
    # User management endpoints
    "GET:/api/users": [Permission.READ_USER],
    "POST:/api/users": [Permission.CREATE_USER],
    "PUT:/api/users/{user_id}": [Permission.UPDATE_USER],
    "DELETE:/api/users/{user_id}": [Permission.DELETE_USER],
    
    # Admin management endpoints (super admin only)
    "GET:/api/admin/users": [Permission.MANAGE_ADMINS],
    "POST:/api/admin/create": [Permission.CREATE_ADMIN],
    "PUT:/api/admin/{admin_id}": [Permission.UPDATE_ADMIN],
    "DELETE:/api/admin/{admin_id}": [Permission.DELETE_ADMIN],
    
    # System management endpoints
    "GET:/api/system/config": [Permission.SYSTEM_CONFIG],
    "PUT:/api/system/config": [Permission.SYSTEM_CONFIG],
    "POST:/api/system/maintenance": [Permission.SYSTEM_MAINTENANCE],
    "GET:/api/system/audit": [Permission.SECURITY_AUDIT],
}


class RoleBasedAccessControl:
    """
    Utility class for role-based access control with path patterns.
    """
    
    @staticmethod
    def check_path_access(user_role: str, path: str, method: str) -> bool:
        """Check if user role can access specific path and method."""
        
        # Super admin has access to everything
        if user_role == Role.SUPER_ADMIN:
            return True
        
        # Admin access patterns
        if user_role == Role.ADMIN:
            admin_patterns = [
                "/api/users",
                "/api/admin/panel",
                "/api/system/config"
            ]
            return any(path.startswith(pattern) for pattern in admin_patterns)
        
        # User access patterns
        if user_role == Role.USER:
            user_patterns = [
                "/api/users/me",  # Self management only
                "/api/auth"       # Authentication endpoints
            ]
            return any(path.startswith(pattern) for pattern in user_patterns)
        
        return False
    
    @staticmethod
    def get_accessible_endpoints(user_role: str) -> List[str]:
        """Get list of endpoints accessible to user role."""
        
        base_endpoints = [
            "/api/auth/login",
            "/api/auth/logout", 
            "/api/auth/refresh-token",
            "/api/users/me"
        ]
        
        if user_role == Role.USER:
            return base_endpoints
        
        if user_role == Role.ADMIN:
            return base_endpoints + [
                "/api/users",
                "/api/admin/panel",
                "/api/system/config"
            ]
        
        if user_role == Role.SUPER_ADMIN:
            return base_endpoints + [
                "/api/users",
                "/api/admin",
                "/api/system",
                "/api/audit"
            ]
        
        return base_endpoints
