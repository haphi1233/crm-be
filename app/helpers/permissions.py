from typing import List
from fastapi import Depends, HTTPException, status

from app.common.enums.roles import Role
from app.core.dependencies import get_current_user
from app.models.user_model import User
from app.common.enums.permissions import Permission
from app.common.enums.role_permissions import ROLE_PERMISSIONS


class PermissionChecker:
    """Permission checking utility class."""
    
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
    def permission_dependency(current_user: User = Depends(get_current_user)) -> User:
        if not PermissionChecker.user_has_permission(current_user, permission):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permission denied. Required permission: {permission.value}"
            )
        return current_user
    
    return permission_dependency


def require_any_permission(permissions: List[Permission]):
    """
    Dependency factory for requiring any of the specified permissions.
    
    Args:
        permissions: List of permissions (user needs at least one)
        
    Returns:
        Dependency function
    """
    def permission_dependency(current_user: User = Depends(get_current_user)) -> User:
        if not PermissionChecker.user_has_any_permission(current_user, permissions):
            permission_names = [p.value for p in permissions]
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permission denied. Required one of: {', '.join(permission_names)}"
            )
        return current_user
    
    return permission_dependency


def require_all_permissions(permissions: List[Permission]):
    """
    Dependency factory for requiring all specified permissions.
    
    Args:
        permissions: List of permissions (user needs all)
        
    Returns:
        Dependency function
    """
    def permission_dependency(current_user: User = Depends(get_current_user)) -> User:
        if not PermissionChecker.user_has_all_permissions(current_user, permissions):
            permission_names = [p.value for p in permissions]
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permission denied. Required all of: {', '.join(permission_names)}"
            )
        return current_user
    
    return permission_dependency


def require_admin():
    """
    Dependency for requiring admin role.
    
    Returns:
        Dependency function
    """
    def admin_dependency(current_user: User = Depends(get_current_user)) -> User:
        if not PermissionChecker.is_admin(current_user):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Admin access required"
            )
        return current_user
    
    return admin_dependency


def require_user_or_admin():
    """
    Dependency for requiring user or admin role.
    
    Returns:
        Dependency function
    """
    def user_or_admin_dependency(current_user: User = Depends(get_current_user)) -> User:
        if not PermissionChecker.is_user_or_admin(current_user):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User or admin access required"
            )
        return current_user
    
    return user_or_admin_dependency


def require_self_or_admin(user_id_param: str = "user_id"):
    """
    Dependency factory for requiring self access or admin role.
    
    Args:
        user_id_param: Name of the path parameter containing user ID
        
    Returns:
        Dependency function
    """
    def self_or_admin_dependency(
        current_user: User = Depends(get_current_user),
        request_user_id: int = None  
    ) -> User:
        if not (PermissionChecker.is_admin(current_user) or current_user.id == request_user_id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied. You can only access your own data or need admin privileges"
            )
        return current_user
    
    return self_or_admin_dependency
