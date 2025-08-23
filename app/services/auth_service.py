from typing import Optional
from datetime import datetime

from app.models.user_model import User
from app.core.auth_utils import verify_password, get_password_hash, create_access_token, get_token_expiry_time
from app.schemas.user_schema import UserRegisterRequest
from app.schemas.token_schema import TokenResponse
from app.repositories.user_repository import UserRepository
from app.repositories.refresh_token_repository import RefreshTokenRepository
from app.common.constants.response import ErrorMessages
from app.helpers.exception_handler import (
    UnauthorizedException,
    ConflictException,
)


class AuthService:
    """
    Service layer for authentication business logic.
    
    Handles authentication, token management, and user registration operations.
    """
    
    def __init__(self, user_repository: UserRepository, refresh_token_repository: RefreshTokenRepository) -> None:
        self.user_repository = user_repository
        self.refresh_token_repository = refresh_token_repository

    def authenticate(self, email: str, password: str) -> User:
        """
        Authenticate user with email and password.
        
        Args:
            email: User email
            password: Plain text password
            
        Returns:
            User object if authentication successful
            
        Raises:
            UnauthorizedException: If credentials are invalid
        """
        user = self.user_repository.get_by_email(email)
        if not user:
            raise UnauthorizedException(ErrorMessages.INVALID_CREDENTIALS)
        if not verify_password(password, user.hashed_password):
            raise UnauthorizedException(ErrorMessages.INVALID_CREDENTIALS)
        return user

    def register_user_with_tokens(self, user_data: UserRegisterRequest) -> TokenResponse:
        """
        Register a new user and return authentication tokens.
        
        Args:
            user_data: User registration data
            
        Returns:
            TokenResponse with access and refresh tokens
            
        Raises:
            ValueError: If email already exists or validation fails
        """
        # Check if email already exists
        existing_user = self.user_repository.get_by_email(user_data.email)
        if existing_user:
            raise ConflictException(ErrorMessages.EMAIL_ALREADY_REGISTERED)
        
        # Hash password and create user
        hashed_password = get_password_hash(user_data.password)
        user_dict = user_data.model_dump(exclude={'password'})
        user_dict['hashed_password'] = hashed_password
        user_dict['is_active'] = True  # New users are active by default
        
        user = self.user_repository.create(user_dict)
        
        # Create tokens for the new user
        access_token = create_access_token(user)
        refresh_token = self.refresh_token_repository.create_refresh_token(
            user=user,
            device_info="Registration"
        )
        
        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token.token,
            expires_in=get_token_expiry_time()
        )

    def login_with_tokens(self, email: str, password: str, device_info: Optional[str] = None) -> TokenResponse:
        """
        Authenticate user and return both access and refresh tokens.
        
        Args:
            email: User email
            password: User password  
            device_info: Optional device information
            
        Returns:
            TokenResponse with access and refresh tokens
            
        Raises:
            UnauthorizedException: If authentication fails
        """
        # Authenticate user - will throw UnauthorizedException if invalid
        user = self.authenticate(email, password)
            
        if not user.is_active:
            raise UnauthorizedException("Account is deactivated")
            
        # Update last login
        self.user_repository.update_last_login(user.id, datetime.now())
        
        # Create tokens
        access_token = create_access_token(user)
        refresh_token = self.refresh_token_repository.create_refresh_token(
            user=user,
            device_info=device_info
        )
        
        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token.token,
            expires_in=get_token_expiry_time()
        )

    def refresh_access_token(self, refresh_token: str) -> TokenResponse:
        """
        Generate new access token using refresh token.
        
        Args:
            refresh_token: Refresh token string
            
        Returns:
            TokenResponse with new access token
            
        Raises:
            ValueError: If refresh token is invalid or expired
        """
        is_valid, token_obj = self.refresh_token_repository.validate_token(refresh_token)
        
        if not is_valid or not token_obj:
            raise UnauthorizedException(ErrorMessages.REFRESH_TOKEN_INVALID)
            
        # Create new access token
        access_token = create_access_token(token_obj.user)
        
        # Create new refresh token for security (token rotation)
        new_refresh_token = self.refresh_token_repository.create_refresh_token(
            user=token_obj.user,
            device_info=token_obj.device_info
        )
        
        # Revoke old token
        self.refresh_token_repository.revoke_token(refresh_token)
        
        return TokenResponse(
            access_token=access_token,
            refresh_token=new_refresh_token.token,
            expires_in=get_token_expiry_time()
        )

    def logout_user(self, refresh_token: str, user_id: int) -> bool:
        """
        Logout user by revoking refresh token.
        
        Args:
            refresh_token: Refresh token to revoke
            user_id: User ID for additional validation
            
        Returns:
            True if logout successful
            
        Raises:
            ValueError: If token is invalid
        """
        is_valid, token_obj = self.refresh_token_repository.validate_token(refresh_token)
        
        if not is_valid or not token_obj or token_obj.user_id != user_id:
            raise UnauthorizedException(ErrorMessages.REFRESH_TOKEN_INVALID)
            
        return self.refresh_token_repository.revoke_token(refresh_token)
