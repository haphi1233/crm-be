"""
Authorization utilities for 3-tier permission system.
"""
from functools import wraps
from typing import List, Optional, Callable, Any
from fastapi import HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.core.auth_utils import get_current_user
from app.models.user_model import User
from app.common.enums.permissions import Permission
from app.common.enums.roles import Role
from app.common.enums.role_permissions import is_higher_role, can_manage_role
from app.services.organizational_permissions_service import OrganizationalPermissionsService


security = HTTPBearer()


class AuthorizationError(HTTPException):
    """Custom authorization error with detailed message."""
    
    def __init__(self, detail: str = "Insufficient permissions"):
        super().__init__(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=detail
        )


class PermissionChecker:
    """Utility class to check user permissions."""
    
    @staticmethod
    def has_permission(user: User, permission: Permission) -> bool:
        """Check if user has specific permission."""
        if not user or not user.role:
            return False
        
        user_permissions = ROLE_PERMISSIONS.get(user.role, [])
        return permission in user_permissions
    
    @staticmethod
    def has_any_permission(user: User, permissions: List[Permission]) -> bool:
        """Check if user has any of the specified permissions."""
        return any(PermissionChecker.has_permission(user, perm) for perm in permissions)
    
    @staticmethod
    def has_all_permissions(user: User, permissions: List[Permission]) -> bool:
        """Check if user has all specified permissions."""
        return all(PermissionChecker.has_permission(user, perm) for perm in permissions)
    
    @staticmethod
    def can_access_user(current_user: User, target_user_id: int) -> bool:
        """Check if current user can access target user's data."""
        # Users can always access their own data
        if current_user.id == target_user_id:
            return True
        
        # Check if user has permission to read other users
        return PermissionChecker.has_permission(current_user, Permission.READ_USER)
    
    @staticmethod
    def can_manage_user(current_user: User, target_user: User) -> bool:
        """Check if current user can manage target user."""
        # Cannot manage yourself through management endpoints
        if current_user.id == target_user.id:
            return False
        
        # Check role hierarchy
        return can_manage_role(current_user.role, target_user.role)


def require_permissions(*permissions: Permission):
    """
    Decorator to require specific permissions for endpoint access.
    
    Args:
        *permissions: List of required permissions
    """
    def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # Extract current_user from kwargs (injected by FastAPI dependency)
            current_user = kwargs.get('current_user')
            if not current_user:
                raise AuthorizationError("Authentication required")
            
            # Check if user has all required permissions
            if not PermissionChecker.has_all_permissions(current_user, list(permissions)):
                missing_perms = [
                    perm.value for perm in permissions 
                    if not PermissionChecker.has_permission(current_user, perm)
                ]
                raise AuthorizationError(
                    f"Missing required permissions: {', '.join(missing_perms)}"
                )
            
            return await func(*args, **kwargs)
        return wrapper
    return decorator


def require_any_permission(*permissions: Permission):
    """
    Decorator to require any of the specified permissions.
    
    Args:
        *permissions: List of permissions (user needs at least one)
    """
    def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
        @wraps(func)
        async def wrapper(*args, **kwargs):
            current_user = kwargs.get('current_user')
            if not current_user:
                raise AuthorizationError("Authentication required")
            
            if not PermissionChecker.has_any_permission(current_user, list(permissions)):
                perm_names = [perm.value for perm in permissions]
                raise AuthorizationError(
                    f"Requires one of these permissions: {', '.join(perm_names)}"
                )
            
            return await func(*args, **kwargs)
        return wrapper
    return decorator


def require_role(*roles: Role):
    """
    Decorator to require specific roles for endpoint access.
    
    Args:
        *roles: List of allowed roles
    """
    def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
        @wraps(func)
        async def wrapper(*args, **kwargs):
            current_user = kwargs.get('current_user')
            if not current_user:
                raise AuthorizationError("Authentication required")
            
            if current_user.role not in [role.value for role in roles]:
                role_names = [role.value for role in roles]
                raise AuthorizationError(
                    f"Requires one of these roles: {', '.join(role_names)}"
                )
            
            return await func(*args, **kwargs)
        return wrapper
    return decorator


def require_higher_role_than(min_role: Role):
    """
    Decorator to require a role higher than or equal to specified minimum role.
    
    Args:
        min_role: Minimum required role level
    """
    def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
        @wraps(func)
        async def wrapper(*args, **kwargs):
            current_user = kwargs.get('current_user')
            if not current_user:
                raise AuthorizationError("Authentication required")
            
            if not is_higher_role(current_user.role, min_role.value) and current_user.role != min_role.value:
                raise AuthorizationError(
                    f"Requires {min_role.value} role or higher"
                )
            
            return await func(*args, **kwargs)
        return wrapper
    return decorator


# FastAPI Dependencies for common authorization patterns
async def require_admin_or_higher(current_user: User = Depends(get_current_user)) -> User:
    """Dependency to require admin role or higher."""
    if not is_higher_role(current_user.role, Role.USER.value) and current_user.role != Role.ADMIN.value:
        raise AuthorizationError("Admin access required")
    return current_user


async def require_super_admin(current_user: User = Depends(get_current_user)) -> User:
    """Dependency to require super admin role."""
    if current_user.role != Role.SUPER_ADMIN.value:
        raise AuthorizationError("Super admin access required")
    return current_user


async def get_current_user_with_permission(permission: Permission):
    """Create dependency to check specific permission."""
    async def dependency(current_user: User = Depends(get_current_user)) -> User:
        if not PermissionChecker.has_permission(current_user, permission):
            raise AuthorizationError(f"Missing permission: {permission.value}")
        return current_user
    return dependency
