"""
Permission management service.
"""
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session

from app.models.user_model import User
from app.common.enums.permissions import Permission
from app.common.enums.roles import Role
from app.common.enums.role_permissions import ROLE_PERMISSIONS, is_higher_role, can_manage_role
from app.core.authorization import PermissionChecker, AuthorizationError


class PermissionService:
    """Service for managing user permissions and roles."""
    
    def __init__(self, db: Session):
        self.db = db
    
    def get_user_permissions(self, user: User) -> List[Permission]:
        """Get all permissions for a user based on their role."""
        if not user or not user.role:
            return []
        
        return ROLE_PERMISSIONS.get(user.role, [])
    
    def check_permission(self, user: User, permission: Permission) -> bool:
        """Check if user has specific permission."""
        return PermissionChecker.has_permission(user, permission)
    
    def check_multiple_permissions(self, user: User, permissions: List[Permission], require_all: bool = True) -> bool:
        """Check multiple permissions with AND/OR logic."""
        if require_all:
            return PermissionChecker.has_all_permissions(user, permissions)
        else:
            return PermissionChecker.has_any_permission(user, permissions)
    
    def can_user_manage_target(self, manager: User, target: User) -> bool:
        """Check if manager can perform management actions on target user."""
        return PermissionChecker.can_manage_user(manager, target)
    
    def get_manageable_roles(self, user: User) -> List[Role]:
        """Get list of roles that user can manage."""
        manageable_roles = []
        
        if user.role == Role.SUPER_ADMIN:
            manageable_roles = [Role.SUPER_ADMIN, Role.ADMIN, Role.USER]
        elif user.role == Role.ADMIN:
            manageable_roles = [Role.USER]
        
        return manageable_roles
    
    def can_assign_role(self, assigner: User, target_role: str) -> bool:
        """Check if user can assign specific role to others."""
        manageable_roles = self.get_manageable_roles(assigner)
        return any(role.value == target_role for role in manageable_roles)
    
    def validate_role_change(self, changer: User, target: User, new_role: str) -> bool:
        """Validate if role change is allowed."""
        # Cannot change your own role
        if changer.id == target.id:
            return False
        
        # Check if changer can manage target's current role
        if not can_manage_role(changer.role, target.role):
            return False
        
        # Check if changer can assign new role
        return self.can_assign_role(changer, new_role)
    
    def get_permission_summary(self, role: str) -> Dict[str, Any]:
        """Get detailed permission summary for a role."""
        permissions = ROLE_PERMISSIONS.get(role, [])
        
        categorized_permissions = {
            "self_management": [],
            "user_management": [],
            "admin_management": [], 
            "system_management": [],
            "super_admin_exclusive": []
        }
        
        for perm in permissions:
            perm_value = perm.value
            
            if perm_value in ["read_self", "update_self"]:
                categorized_permissions["self_management"].append(perm_value)
            elif perm_value.startswith("read_user") or perm_value.startswith("create_user") or \
                 perm_value.startswith("update_user") or perm_value.startswith("delete_user") or \
                 perm_value == "manage_users":
                categorized_permissions["user_management"].append(perm_value)
            elif perm_value.startswith("read_admin") or perm_value.startswith("create_admin") or \
                 perm_value.startswith("update_admin") or perm_value.startswith("delete_admin") or \
                 perm_value == "manage_admins":
                categorized_permissions["admin_management"].append(perm_value)
            elif perm_value in ["view_admin_panel", "system_config", "manage_roles", "manage_permissions"]:
                categorized_permissions["system_management"].append(perm_value)
            elif perm_value in ["system_maintenance", "database_access", "backup_restore", "security_audit"]:
                categorized_permissions["super_admin_exclusive"].append(perm_value)
        
        return {
            "role": role,
            "total_permissions": len(permissions),
            "permissions": categorized_permissions,
            "can_manage_roles": self.get_manageable_roles(User(role=role))
        }
    
    def get_all_roles_summary(self) -> List[Dict[str, Any]]:
        """Get permission summary for all roles."""
        return [
            self.get_permission_summary(Role.SUPER_ADMIN),
            self.get_permission_summary(Role.ADMIN),
            self.get_permission_summary(Role.USER)
        ]
