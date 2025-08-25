from typing import Optional
from fastapi import UploadFile

from app.models.user_model import User
from app.core.auth_utils import get_password_hash
from app.schemas.user_schema import UserCreateRequest, UserUpdateMeRequest, UserUpdateRequest
from app.repositories.user_repository import UserRepository
from app.helpers.paging import PaginationParams, Page
from app.helpers.file_storage import file_storage
from app.common.constants.response import ErrorMessages
from app.helpers.exception_handler import (
    NotFoundException, 
    ConflictException, 
    ValidationException
)


class UserService:
    
    def __init__(self, user_repository: UserRepository) -> None:
        self.user_repository = user_repository
    
    def get_users_paginated(self, params: PaginationParams) -> Page[User]:
        return self.user_repository.find(
            page=params.page,
            page_size=params.page_size,
            sort_by=params.sort_by,
            order=params.order
        )
    
    def get_user_by_id(self, user_id: int) -> Optional[User]:
        return self.user_repository.get_by_id(user_id)
    
    def create_user(self, user_data: UserCreateRequest) -> User:
        # Check if email already exists
        existing_user = self.user_repository.get_by_email(user_data.email)
        if existing_user:
            raise ConflictException(ErrorMessages.EMAIL_ALREADY_REGISTERED)
        # Hash password
        hashed_password = get_password_hash(user_data.password)

        user_dict = user_data.model_dump(exclude={'password', 'role_name'})
        user_dict['hashed_password'] = hashed_password
        user_dict['role'] = user_data.role_name.lower()  # Convert role_name to role field
        
        return self.user_repository.create(**user_dict)
    
    def update_user(self, user_id: int, user_data: UserUpdateRequest) -> User:
        user = self.user_repository.get_by_id(user_id)
        if not user:
            raise NotFoundException(ErrorMessages.USER_NOT_FOUND)
        
        # Check email uniqueness if changing email
        if user_data.email and user_data.email != user.email:
            existing_user = self.user_repository.get_by_email(user_data.email)
            if existing_user:
                raise ConflictException(ErrorMessages.EMAIL_ALREADY_REGISTERED)
        
        # Hash password if provided
        update_dict = user_data.model_dump(exclude_unset=True, exclude={'password'})
        if user_data.password:
            update_dict['hashed_password'] = get_password_hash(user_data.password)
        
        return self.user_repository.update(user_id, **update_dict)
    
    def delete_user(self, user_id: int) -> bool:
        return self.user_repository.delete(user_id)
    
    def upload_avatar(self, user_id: int, file: UploadFile) -> User:
        """Upload avatar for user."""
        user = self.user_repository.get_by_id(user_id)
        if not user:
            raise NotFoundException(ErrorMessages.USER_NOT_FOUND)
        
        # Delete old avatar if exists
        if user.avatar:
            file_storage.delete_avatar(user.avatar)
        
        # Save new avatar
        avatar_path = file_storage.save_avatar(file, user_id)
        
        # Update user record
        return self.user_repository.update(user_id, avatar=avatar_path)
    
    def delete_avatar(self, user_id: int) -> User:
        """Delete avatar for user."""
        user = self.user_repository.get_by_id(user_id)
        if not user:
            raise NotFoundException(ErrorMessages.USER_NOT_FOUND)
        
        # Delete avatar file if exists
        if user.avatar:
            file_storage.delete_avatar(user.avatar)
        
        # Update user record
        return self.user_repository.update(user_id, avatar=None)
