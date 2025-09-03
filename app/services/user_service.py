from typing import Optional, List, Dict, Any
from sqlalchemy.orm import Session

from app.schemas.upload_schema import ConfirmAvatarUploadRequest, PresignedURLRequest, PresignedURLResponse
from app.models.user_model import User
from app.core.auth_utils import get_password_hash
from app.schemas.user_schema import UserCreateRequest, UserUpdateMeRequest, UserUpdateRequest
from app.repositories.user_repository import UserRepository
from app.helpers.paging import PaginationParams, Page
from app.helpers.file_storage import file_storage
from app.common.constants.response import ErrorMessages
from app.common.enums.roles import Role
from app.helpers.exception_handler import (
    NotFoundException, 
    ConflictException, 
    ValidationException
)


class UserService:
    
    def __init__(self, db: Session) -> None:
        self.db = db
        self.user_repository = UserRepository(db)
    
    def get_users_paginated(self, params: PaginationParams) -> Page[User]:
        return self.user_repository.find(
            page=params.page,
            page_size=params.page_size,
            sort_by=params.sort_by,
            order=params.order
        )
    
    def get_user_by_id(self, user_id: int) -> Optional[User]:
        return self.user_repository.get_by_id(user_id)
    
    def get_user_by_id_raw(self, user_id: int) -> Optional[User]:
        """Get user by ID without any transformations."""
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
    
    def generate_presigned_url(self, user_id: int, data: PresignedURLRequest) -> PresignedURLResponse:
        """Generate a presigned URL for avatar upload."""
        user = self.user_repository.get_by_id(user_id)
        if not user:
            raise NotFoundException(ErrorMessages.USER_NOT_FOUND)
        
        result = file_storage.generate_presigned_avatar_upload_url(
            user_id=user_id,
            content_type=data.content_type
        )
        return PresignedURLResponse(**result)

    def confirm_avatar_upload(self, user_id: int, data: ConfirmAvatarUploadRequest) -> User:
        """Confirm avatar upload and update user profile."""
        user = self.user_repository.get_by_id(user_id)
        if not user:
            raise NotFoundException(ErrorMessages.USER_NOT_FOUND)

        # Delete old avatar if it exists
        if user.avatar:
            file_storage.delete_avatar(user.avatar)

        # Update user record with the new public URL
        return self.user_repository.update(user_id, avatar=data.public_url)
    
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
    
    def get_users_by_roles(self, roles: List[Role], params: PaginationParams) -> Page[User]:
        """Get paginated users filtered by roles."""
        role_values = [role.value for role in roles]
        return self.user_repository.get_users_by_roles(role_values, params)
    
    def change_user_role(self, user_id: int, new_role: str) -> User:
        """Change a user's role."""
        user = self.user_repository.get_by_id(user_id)
        if not user:
            raise NotFoundException(ErrorMessages.USER_NOT_FOUND)
        
        return self.user_repository.update(user_id, role=new_role)
    
    def get_system_statistics(self) -> Dict[str, Any]:
        """Get system statistics including user counts by role."""
        from sqlalchemy import func
        from app.models.user_model import User
        
        # Count users by role
        role_counts = self.db.query(
            User.role,
            func.count(User.id).label('count')
        ).group_by(User.role).all()
        
        # Count total users
        total_users = self.db.query(func.count(User.id)).scalar()
        
        # Count active users
        active_users = self.db.query(func.count(User.id)).filter(User.is_active == True).scalar()
        
        role_stats = {}
        for role, count in role_counts:
            role_stats[role] = count
        
        return {
            "total_users": total_users,
            "active_users": active_users,
            "inactive_users": total_users - active_users,
            "role_distribution": role_stats,
            "roles": {
                "super_admin": role_stats.get(Role.SUPER_ADMIN.value, 0),
                "admin": role_stats.get(Role.ADMIN.value, 0),
                "user": role_stats.get(Role.USER.value, 0)
            }
        }
