from typing import List
from fastapi import Depends, UploadFile, File

from app.common.base_controller import BaseController
from app.common.base_schema import DataResponse
from app.common.constants.response import SuccessMessages, ErrorMessages
from app.helpers.paging import PaginationParams, Page
from app.models.user_model import User
from app.schemas.user_schema import UserCreateRequest, UserItemResponse, UserUpdateMeRequest, UserUpdateRequest
from app.services.user_service import UserService


class UserController(BaseController):

    def __init__(self, user_service: UserService):
        self.user_service = user_service
    
    def list_users(self, params: PaginationParams) -> Page[UserItemResponse]:
        users = self.user_service.get_users_paginated(params)
        return users
    
    def create_user(self, user_data: UserCreateRequest) -> DataResponse[UserItemResponse]:
        new_user = self.user_service.create_user(user_data)
        return self.success_response(
            data=new_user, 
            message=SuccessMessages.USER_CREATED
        )
    
    def get_user_by_id(self, user_id: int) -> DataResponse[UserItemResponse]:
        user = self.user_service.get_user_by_id(user_id)
        if not user:
            self.not_found_error(ErrorMessages.USER_NOT_FOUND)
        
        return self.success_response(data=user)
    
    def update_user(self, user_id: int, user_data: UserUpdateRequest) -> DataResponse[UserItemResponse]:
        updated_user = self.user_service.update_user(user_id, user_data)
        return self.success_response(
            data=updated_user,
            message=SuccessMessages.USER_UPDATED
        )
    
    def delete_user(self, user_id: int) -> DataResponse[dict]:
        success = self.user_service.delete_user(user_id)
        if not success:
            self.not_found_error("User")
        
        return self.success_response(
            data={"message": SuccessMessages.USER_DELETED},
            message=SuccessMessages.USER_DELETED
        )
        
    
    def get_current_user_profile(self, current_user: User) -> DataResponse[UserItemResponse]:
        return self.success_response(data=current_user)
    
    def upload_avatar(self, current_user: User, file: UploadFile = File(...)) -> DataResponse[UserItemResponse]:
        """Upload avatar for current user."""
        updated_user = self.user_service.upload_avatar(current_user.id, file)
        return self.success_response(
            data=updated_user,
            message="Avatar uploaded successfully"
        )
    
    def delete_avatar(self, current_user: User) -> DataResponse[UserItemResponse]:
        """Delete avatar for current user.""" 
        updated_user = self.user_service.delete_avatar(current_user.id)
        return self.success_response(
            data=updated_user,
            message="Avatar deleted successfully"
        )