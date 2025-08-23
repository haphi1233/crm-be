from app.common.base_controller import BaseController
from app.common.base_schema import DataResponse
from app.schemas.user_schema import (
    UserItemResponse, 
    UserCreateRequest, 
    UserUpdateRequest, 
    UserUpdateMeRequest
)
from app.services.user_service import UserService
from app.models.user_model import User
from app.helpers.paging import Page, PaginationParams


class UserController(BaseController):
    """
    Controller for user management operations.
    
    Handles HTTP requests and delegates business logic to UserService.
    """
    
    def __init__(self, user_service: UserService):
        """
        Initialize UserController with UserService.
        
        Args:
            user_service: UserService instance
        """
        self.user_service = user_service
    
    def list_users(self, params: PaginationParams) -> Page[UserItemResponse]:
        """
        Get paginated list of all users.
        
        Args:
            params: Pagination parameters
            
        Returns:
            Paginated list of users
        """
        try:
            users = self.user_service.get_users_paginated(params)
            return users
        except Exception as e:
            self.handle_service_error(e)
    
    def create_user(self, user_data: UserCreateRequest) -> DataResponse[UserItemResponse]:
        """
        Create a new user.
        
        Args:
            user_data: User creation data
            
        Returns:
            Created user data
        """
        try:
            new_user = self.user_service.create_user(user_data)
            return self.success_response(
                data=new_user, 
                message="User created successfully"
            )
        except Exception as e:
            self.handle_service_error(e)
    
    def get_user_by_id(self, user_id: int) -> DataResponse[UserItemResponse]:
        """
        Get user by ID.
        
        Args:
            user_id: User ID
            
        Returns:
            User data
        """
        try:
            user = self.user_service.get_user_by_id(user_id)
            if not user:
                self.not_found_error("User")
            
            return self.success_response(data=user)
        except Exception as e:
            self.handle_service_error(e)
    
    def update_user(self, user_id: int, user_data: UserUpdateRequest) -> DataResponse[UserItemResponse]:
        """
        Update user by ID.
        
        Args:
            user_id: User ID
            user_data: User update data
            
        Returns:
            Updated user data
        """
        try:
            updated_user = self.user_service.update_user(user_id, user_data)
            return self.success_response(
                data=updated_user,
                message="User updated successfully"
            )
        except Exception as e:
            self.handle_service_error(e)
    
    def delete_user(self, user_id: int) -> DataResponse[dict]:
        """
        Delete user by ID.
        
        Args:
            user_id: User ID
            
        Returns:
            Success message
        """
        try:
            success = self.user_service.delete_user(user_id)
            if not success:
                self.not_found_error("User")
            
            return self.success_response(
                data={"message": "User deleted successfully"},
                message="User deleted successfully"
            )
        except Exception as e:
            self.handle_service_error(e)
    
    def get_current_user_profile(self, current_user: User) -> DataResponse[UserItemResponse]:
        """
        Get current user's profile.
        
        Args:
            current_user: Current authenticated user
            
        Returns:
            User profile data
        """
        return self.success_response(data=current_user)
    
    def update_current_user_profile(
        self, 
        user_data: UserUpdateMeRequest, 
        current_user: User
    ) -> DataResponse[UserItemResponse]:
        """
        Update current user's profile.
        
        Args:
            user_data: Profile update data
            current_user: Current authenticated user
            
        Returns:
            Updated user profile
        """
        try:
            updated_user = self.user_service.update_current_user(user_data, current_user)
            return self.success_response(
                data=updated_user,
                message="Profile updated successfully"
            )
        except Exception as e:
            self.handle_service_error(e)
