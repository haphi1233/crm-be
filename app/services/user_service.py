from typing import Optional

from app.models.user_model import User
from app.core.auth_utils import get_password_hash
from app.schemas.user_schema import UserCreateRequest, UserUpdateMeRequest, UserUpdateRequest
from app.repositories.user_repository import UserRepository
from app.helpers.paging import PaginationParams, Page


class UserService:
    """
    Service layer for user management business logic.
    
    Handles user CRUD operations and profile management.
    """
    
    def __init__(self, user_repository: UserRepository) -> None:
        self.user_repository = user_repository
    
    def get_users_paginated(self, params: PaginationParams) -> Page[User]:
        """
        Get paginated list of users.
        
        Args:
            params: Pagination parameters
            
        Returns:
            Paginated user list
        """
        return self.user_repository.get_paginated(params)
    
    def get_user_by_id(self, user_id: int) -> Optional[User]:
        """
        Get user by ID.
        
        Args:
            user_id: User ID
            
        Returns:
            User object if found, None otherwise
        """
        return self.user_repository.get(user_id)
    
    def create_user(self, user_data: UserCreateRequest) -> User:
        """
        Create a new user with business validation.
        
        Args:
            user_data: User creation data
            
        Returns:
            Created user object
            
        Raises:
            ValueError: If email already exists or validation fails
        """
        # Check if email already exists
        existing_user = self.user_repository.get_by_email(user_data.email)
        if existing_user:
            raise ValueError("Email already registered")
        
        # Hash password
        hashed_password = get_password_hash(user_data.password)
        
        # Create user
        user_dict = user_data.dict(exclude={'password'})
        user_dict['hashed_password'] = hashed_password
        
        return self.user_repository.create(user_dict)
    
    def update_user(self, user_id: int, user_data: UserUpdateRequest) -> Optional[User]:
        """
        Update user with business validation.
        
        Args:
            user_id: User ID to update
            user_data: Update data
            
        Returns:
            Updated user object
            
        Raises:
            ValueError: If user not found or validation fails
        """
        user = self.user_repository.get(user_id)
        if not user:
            raise ValueError("User not found")
        
        # Check email uniqueness if changing email
        if user_data.email and user_data.email != user.email:
            existing_user = self.user_repository.get_by_email(user_data.email)
            if existing_user:
                raise ValueError("Email already registered")
        
        # Hash password if provided
        update_dict = user_data.dict(exclude_unset=True, exclude={'password'})
        if user_data.password:
            update_dict['hashed_password'] = get_password_hash(user_data.password)
        
        return self.user_repository.update(user_id, update_dict)
    
    def update_current_user(self, user_data: UserUpdateMeRequest, current_user: User) -> User:
        """
        Update current user's profile.
        
        Args:
            user_data: Profile update data
            current_user: Current authenticated user
            
        Returns:
            Updated user object
            
        Raises:
            ValueError: If validation fails
        """
        # Check email uniqueness if changing email
        if user_data.email and user_data.email != current_user.email:
            existing_user = self.user_repository.get_by_email(user_data.email)
            if existing_user:
                raise ValueError("Email already registered")
        
        # Hash password if provided
        update_dict = user_data.dict(exclude_unset=True, exclude={'password'})
        if user_data.password:
            update_dict['hashed_password'] = get_password_hash(user_data.password)
        
        return self.user_repository.update(current_user.id, update_dict)
    
    def delete_user(self, user_id: int) -> bool:
        """
        Delete user by ID.
        
        Args:
            user_id: User ID to delete
            
        Returns:
            True if deletion successful, False otherwise
        """
        return self.user_repository.delete(user_id)
