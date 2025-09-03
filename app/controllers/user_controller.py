from typing import List
from fastapi import Depends, UploadFile, File

from app.common.base_controller import BaseController
from app.common.base_schema import DataResponse
from app.common.constants.response import SuccessMessages, ErrorMessages
from app.helpers.paging import PaginationParams, Page
from app.models.user_model import User
from app.schemas.user_schema import UserCreateRequest, UserItemResponse, UserUpdateMeRequest, UserUpdateRequest
from app.schemas.upload_schema import ConfirmAvatarUploadRequest, PresignedURLRequest, PresignedURLResponse
from app.services.user_service import UserService
from app.core.authorization import PermissionChecker, AuthorizationError
from app.common.enums.permissions import Permission


class UserController(BaseController):

    def __init__(self, user_service: UserService):
        self.user_service = user_service
    
    def list_users(self, params: PaginationParams, current_user: User) -> Page[UserItemResponse]:
        # Check permission to read users
        if not PermissionChecker.has_permission(current_user, Permission.READ_USER):
            raise AuthorizationError("Insufficient permissions to list users")
        
        users = self.user_service.get_users_paginated(params)
        return users
    
    def create_user(self, user_data: UserCreateRequest, current_user: User) -> DataResponse[UserItemResponse]:
        # Check permission to create users
        if not PermissionChecker.has_permission(current_user, Permission.CREATE_USER):
            raise AuthorizationError("Insufficient permissions to create users")
        
        # Check if user can assign the requested role
        if hasattr(user_data, 'role') and user_data.role:
            if not PermissionChecker.can_manage_user(current_user, User(role=user_data.role)):
                raise AuthorizationError(f"Cannot assign role: {user_data.role}")
        
        new_user = self.user_service.create_user(user_data)
        return self.success_response(
            data=new_user, 
            message=SuccessMessages.USER_CREATED
        )
    
    def get_user_by_id(self, user_id: int, current_user: User) -> DataResponse[UserItemResponse]:
        # Check if user can access target user data
        if not PermissionChecker.can_access_user(current_user, user_id):
            raise AuthorizationError("Insufficient permissions to access user data")
        
        user = self.user_service.get_user_by_id(user_id)
        if not user:
            self.not_found_error(ErrorMessages.USER_NOT_FOUND)
        
        return self.success_response(data=user)
    
    def update_user(self, user_id: int, user_data: UserUpdateRequest, current_user: User) -> DataResponse[UserItemResponse]:
        # Get target user first
        target_user = self.user_service.get_user_by_id_raw(user_id)
        if not target_user:
            self.not_found_error(ErrorMessages.USER_NOT_FOUND)
        
        # Check if current user can manage target user
        if not PermissionChecker.can_manage_user(current_user, target_user):
            raise AuthorizationError("Insufficient permissions to update this user")
        
        # If role is being changed, check additional permissions
        if hasattr(user_data, 'role') and user_data.role and user_data.role != target_user.role:
            from app.services.permission_service import PermissionService
            perm_service = PermissionService(self.user_service.db)
            if not perm_service.validate_role_change(current_user, target_user, user_data.role):
                raise AuthorizationError("Cannot change user role")
        
        updated_user = self.user_service.update_user(user_id, user_data)
        return self.success_response(
            data=updated_user,
            message=SuccessMessages.USER_UPDATED
        )
    
    def delete_user(self, user_id: int, current_user: User) -> DataResponse[dict]:
        # Get target user first
        target_user = self.user_service.get_user_by_id_raw(user_id)
        if not target_user:
            self.not_found_error("User")
        
        # Check if current user can manage target user
        if not PermissionChecker.can_manage_user(current_user, target_user):
            raise AuthorizationError("Insufficient permissions to delete this user")
        
        success = self.user_service.delete_user(user_id)
        if not success:
            self.not_found_error("User")
        
        return self.success_response(
            data={"message": SuccessMessages.USER_DELETED},
            message=SuccessMessages.USER_DELETED
        )
        
    
    def get_current_user_profile(self, current_user: User) -> DataResponse[UserItemResponse]:
        return self.success_response(data=current_user)
    
    def generate_presigned_url(self, current_user: User, data: PresignedURLRequest) -> DataResponse[PresignedURLResponse]:
        """Generate a presigned URL for avatar upload."""
        result = self.user_service.generate_presigned_url(current_user.id, data)
        return self.success_response(
            data=result,
            message="Presigned URL generated successfully"
        )

    def confirm_avatar_upload(self, current_user: User, data: ConfirmAvatarUploadRequest) -> DataResponse[UserItemResponse]:
        """Confirm avatar upload and update user profile."""
        updated_user = self.user_service.confirm_avatar_upload(current_user.id, data)
        return self.success_response(
            data=updated_user,
            message="Avatar updated successfully"
        )
    
    def delete_avatar(self, current_user: User) -> DataResponse[UserItemResponse]:
        """Delete avatar for current user.""" 
        updated_user = self.user_service.delete_avatar(current_user.id)
        return self.success_response(
            data=updated_user,
            message="Avatar deleted successfully"
        )