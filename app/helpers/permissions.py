from typing import List
from enum import Enum
from fastapi import Depends, HTTPException, status

from app.models.user_model import User
from app.core.dependencies import get_token_payload
from app.common.enums.permissions import Permission
from app.common.enums.role_permissions import ROLE_PERMISSIONS
from app.common.enums.roles import Role


class PermissionChecker:
    """Permission checking utility class."""
    
    @staticmethod
    def role_has_permission(role: str, permission: Permission) -> bool:
        """
        Check if role has specific permission.
        
        Args:
            role: User role string
            permission: Permission to check
            
        Returns:
            True if role has permission, False otherwise
        """
        if not role:
            return False
        try:
            role_enum = Role(role) if isinstance(role, str) else role
        except ValueError:
            return False
        return permission in ROLE_PERMISSIONS.get(role_enum, [])
    
    @staticmethod
    def user_has_permission(user: User, permission: Permission) -> bool:
        """
        Check if user has specific permission.
        
        Args:
            user: User instance
            permission: Permission to check
            
        Returns:
            True if user has permission, False otherwise
        """
        try:
            user_role = Role(user.role)
            return permission in ROLE_PERMISSIONS.get(user_role, [])
        except ValueError:
            return False
    
    @staticmethod
    def user_has_any_permission(user: User, permissions: List[Permission]) -> bool:
        """
        Check if user has any of the specified permissions.
        
        Args:
            user: User instance
            permissions: List of permissions to check
            
        Returns:
            True if user has at least one permission, False otherwise
        """
        return any(PermissionChecker.user_has_permission(user, perm) for perm in permissions)
    
    @staticmethod
    def user_has_all_permissions(user: User, permissions: List[Permission]) -> bool:
        """
        Check if user has all specified permissions.
        
        Args:
            user: User instance
            permissions: List of permissions to check
            
        Returns:
            True if user has all permissions, False otherwise
        """
        return all(PermissionChecker.user_has_permission(user, perm) for perm in permissions)
    
    @staticmethod
    def is_admin(user: User) -> bool:
        """
        Check if user is admin.
        
        Args:
            user: User instance
            
        Returns:
            True if user is admin, False otherwise
        """
        return user.role == Role.ADMIN.value
    
    @staticmethod
    def is_user_or_admin(user: User) -> bool:
        """
        Check if user has user or admin role.
        
        Args:
            user: User instance
            
        Returns:
            True if user is user or admin, False otherwise
        """
        return user.role in [Role.USER.value, Role.ADMIN.value]


def require_permission(permission: Permission):
    """
    Dependency factory for requiring specific permission.
    
    Args:
        permission: Required permission
        
    Returns:
        Dependency function
    """
    def permission_dependency(token_payload=Depends(get_token_payload)) -> dict:
        user_role = token_payload.role
        if not PermissionChecker.role_has_permission(user_role, permission):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permission denied. Required permission: {permission.value}"
            )
        return {"user_id": token_payload.user_id, "role": user_role}
    
    return permission_dependency


def require_any_permission(permissions: List[Permission]):
    """
    Dependency factory for requiring any of the specified permissions.
    
    Args:
        permissions: List of permissions (user needs at least one)
        
    Returns:
        Dependency function
    """
    def permission_dependency(token_payload=Depends(get_token_payload)) -> dict:
        user_role = token_payload.role
        has_any = any(PermissionChecker.role_has_permission(user_role, perm) for perm in permissions)
        if not has_any:
            permission_names = [p.value for p in permissions]
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permission denied. Required permissions (any): {', '.join(permission_names)}"
            )
        return {"user_id": token_payload.user_id, "role": user_role}
    
    return permission_dependency


def require_all_permissions(permissions: List[Permission]):
    """
    Dependency factory for requiring all of the specified permissions.
    
    Args:
        permissions: List of permissions (user needs all of them)
        
    Returns:
        Dependency function
    """
    def permission_dependency(token_payload=Depends(get_token_payload)) -> dict:
        user_role = token_payload.role
        has_all = all(PermissionChecker.role_has_permission(user_role, perm) for perm in permissions)
        if not has_all:
            permission_names = [p.value for p in permissions]
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permission denied. Required permissions (all): {', '.join(permission_names)}"
            )
        return {"user_id": token_payload.user_id, "role": user_role}
    
    return permission_dependency


def require_admin():
    """
    Dependency for requiring admin role.
    
    Returns:
        Dependency function
    """
    def admin_dependency(token_payload=Depends(get_token_payload)) -> dict:
        if token_payload.role != "admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Permission denied. Admin role required"
            )
        return {"user_id": token_payload.user_id, "role": token_payload.role}
    
    return admin_dependency


def require_user_or_admin():
    """
    Dependency for requiring user or admin role.
    
    Returns:
        Dependency function
    """
    def user_or_admin_dependency(token_payload=Depends(get_token_payload)) -> dict:
        if token_payload.role not in ["user", "admin"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Permission denied. User or Admin role required"
            )
        return {"user_id": token_payload.user_id, "role": token_payload.role}
    
    return user_or_admin_dependency


def require_self_or_admin(request_user_id: int):
    """
    Dependency factory for requiring either self-access or admin role.
    
    Args:
        request_user_id: ID of the user being accessed
        
    Returns:
        Dependency function
    """
    def self_or_admin_dependency(token_payload=Depends(get_token_payload)) -> dict:
        is_admin = token_payload.role == "admin"
        is_self = token_payload.user_id == request_user_id
        if not (is_admin or is_self):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Permission denied. Admin role or self-access required"
            )
        return {"user_id": token_payload.user_id, "role": token_payload.role}
    
    return self_or_admin_dependency
