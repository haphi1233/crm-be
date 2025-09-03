"""
Admin controller for managing permissions and administrative functions.
"""
from typing import List, Dict, Any
from fastapi import Depends

from app.common.base_controller import BaseController
from app.common.base_schema import DataResponse
from app.common.constants.response import SuccessMessages, ErrorMessages
from app.helpers.paging import PaginationParams, Page
from app.models.user_model import User
from app.schemas.user_schema import UserCreateRequest, UserItemResponse, UserUpdateRequest
from app.services.user_service import UserService
from app.services.permission_service import PermissionService
from app.core.authorization import PermissionChecker, AuthorizationError
from app.common.enums.permissions import Permission
from app.common.enums.roles import Role
from app.common.enums.role_permissions import can_manage_role


class AdminController(BaseController):
    """Controller for administrative functions and permission management."""

    def __init__(self, user_service: UserService, permission_service: PermissionService):
        self.user_service = user_service
        self.permission_service = permission_service
    
    def get_all_admins(self, params: PaginationParams, current_user: User) -> Page[UserItemResponse]:
        """Get paginated list of all admin users (admin and super_admin roles)."""
        # Only super admin can list other admins
        if not PermissionChecker.has_permission(current_user, Permission.READ_ADMIN):
            raise AuthorizationError("Insufficient permissions to list administrators")
        
        # Filter users by admin roles
        admin_users = self.user_service.get_users_by_roles(
            roles=[Role.ADMIN, Role.SUPER_ADMIN],
            params=params
        )
        return admin_users
    
    def create_admin(self, user_data: UserCreateRequest, current_user: User) -> DataResponse[UserItemResponse]:
        """Create a new admin user."""
        # Only super admin can create other admins
        if not PermissionChecker.has_permission(current_user, Permission.CREATE_ADMIN):
            raise AuthorizationError("Insufficient permissions to create administrators")
        
        # Ensure the role is set to admin
        if not hasattr(user_data, 'role') or user_data.role not in [Role.ADMIN.value, Role.SUPER_ADMIN.value]:
            user_data.role = Role.ADMIN.value
        
        # Only super admin can create other super admins
        if user_data.role == Role.SUPER_ADMIN.value and current_user.role != Role.SUPER_ADMIN.value:
            raise AuthorizationError("Only super admin can create other super admins")
        
        new_admin = self.user_service.create_user(user_data)
        return self.success_response(
            data=new_admin,
            message="Administrator created successfully"
        )
    
    def update_admin(self, admin_id: int, user_data: UserUpdateRequest, current_user: User) -> DataResponse[UserItemResponse]:
        """Update an admin user."""
        # Check permission to update admins
        if not PermissionChecker.has_permission(current_user, Permission.UPDATE_ADMIN):
            raise AuthorizationError("Insufficient permissions to update administrators")
        
        # Get target admin
        target_admin = self.user_service.get_user_by_id_raw(admin_id)
        if not target_admin:
            self.not_found_error("Administrator not found")
        
        # Cannot update yourself through admin endpoints
        if current_user.id == target_admin.id:
            raise AuthorizationError("Use profile endpoints to update your own information")
        
        # Check if can manage target admin's role
        if not can_manage_role(current_user.role, target_admin.role):
            raise AuthorizationError("Cannot manage this administrator")
        
        # Validate role changes
        if hasattr(user_data, 'role') and user_data.role:
            if not self.permission_service.validate_role_change(current_user, target_admin, user_data.role):
                raise AuthorizationError("Cannot change administrator role")
        
        updated_admin = self.user_service.update_user(admin_id, user_data)
        return self.success_response(
            data=updated_admin,
            message="Administrator updated successfully"
        )
    
    def delete_admin(self, admin_id: int, current_user: User) -> DataResponse[dict]:
        """Delete an admin user."""
        # Check permission to delete admins
        if not PermissionChecker.has_permission(current_user, Permission.DELETE_ADMIN):
            raise AuthorizationError("Insufficient permissions to delete administrators")
        
        # Get target admin
        target_admin = self.user_service.get_user_by_id_raw(admin_id)
        if not target_admin:
            self.not_found_error("Administrator not found")
        
        # Cannot delete yourself
        if current_user.id == target_admin.id:
            raise AuthorizationError("Cannot delete your own account")
        
        # Check if can manage target admin's role
        if not can_manage_role(current_user.role, target_admin.role):
            raise AuthorizationError("Cannot delete this administrator")
        
        success = self.user_service.delete_user(admin_id)
        if not success:
            self.not_found_error("Administrator")
        
        return self.success_response(
            data={"message": "Administrator deleted successfully"},
            message="Administrator deleted successfully"
        )
    
    def get_permission_summary(self, current_user: User) -> DataResponse[List[Dict[str, Any]]]:
        """Get permission summary for all roles."""
        if not PermissionChecker.has_permission(current_user, Permission.VIEW_ADMIN_PANEL):
            raise AuthorizationError("Insufficient permissions to view permission summary")
        
        summary = self.permission_service.get_all_roles_summary()
        return self.success_response(
            data=summary,
            message="Permission summary retrieved successfully"
        )
    
    def get_user_permissions(self, user_id: int, current_user: User) -> DataResponse[List[str]]:
        """Get specific user's permissions."""
        if not PermissionChecker.has_permission(current_user, Permission.MANAGE_PERMISSIONS):
            raise AuthorizationError("Insufficient permissions to view user permissions")
        
        target_user = self.user_service.get_user_by_id_raw(user_id)
        if not target_user:
            self.not_found_error("User not found")
        
        user_permissions = self.permission_service.get_user_permissions(target_user)
        permission_names = [perm.value for perm in user_permissions]
        
        return self.success_response(
            data=permission_names,
            message="User permissions retrieved successfully"
        )
    
    def get_system_stats(self, current_user: User) -> DataResponse[Dict[str, Any]]:
        """Get system statistics and user counts by role."""
        if not PermissionChecker.has_permission(current_user, Permission.VIEW_ADMIN_PANEL):
            raise AuthorizationError("Insufficient permissions to view system statistics")
        
        stats = self.user_service.get_system_statistics()
        return self.success_response(
            data=stats,
            message="System statistics retrieved successfully"
        )
    
    def change_user_role(self, user_id: int, new_role: str, current_user: User) -> DataResponse[UserItemResponse]:
        """Change a user's role."""
        if not PermissionChecker.has_permission(current_user, Permission.MANAGE_ROLES):
            raise AuthorizationError("Insufficient permissions to manage user roles")
        
        target_user = self.user_service.get_user_by_id_raw(user_id)
        if not target_user:
            self.not_found_error("User not found")
        
        # Validate role change
        if not self.permission_service.validate_role_change(current_user, target_user, new_role):
            raise AuthorizationError("Cannot change user role")
        
        # Validate new role value
        valid_roles = [Role.USER.value, Role.ADMIN.value, Role.SUPER_ADMIN.value]
        if new_role not in valid_roles:
            raise AuthorizationError(f"Invalid role. Must be one of: {', '.join(valid_roles)}")
        
        updated_user = self.user_service.change_user_role(user_id, new_role)
        return self.success_response(
            data=updated_user,
            message=f"User role changed to {new_role} successfully"
        )
