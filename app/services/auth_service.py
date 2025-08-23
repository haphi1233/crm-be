from typing import Optional
from datetime import datetime

from app.models.user_model import User
from app.core.auth_utils import verify_password, get_password_hash, create_access_token, get_token_expiry_time
from app.schemas.user_schema import UserRegisterRequest
from app.schemas.token_schema import TokenResponse
from app.repositories.user_repository import UserRepository
from app.repositories.refresh_token_repository import RefreshTokenRepository


class AuthService:
    """
    Service layer for authentication business logic.
    
    Handles authentication, token management, and user registration operations.
    """
    
    def __init__(self, user_repository: UserRepository, refresh_token_repository: RefreshTokenRepository) -> None:
        self.user_repository = user_repository
        self.refresh_token_repository = refresh_token_repository

    def authenticate(self, email: str, password: str) -> Optional[User]:
        """
        Authenticate user with email and password.
        
        Args:
            email: User email
            password: Plain text password
            
        Returns:
            User object if authentication successful, None otherwise
        """
        user = self.user_repository.get_by_email(email)
        if not user:
            return None
        if not verify_password(password, user.hashed_password):
            return None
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
            raise ValueError("Email already registered")
        
        # Hash password and create user
        hashed_password = get_password_hash(user_data.password)
        user_dict = user_data.dict(exclude={'password'})
        user_dict['hashed_password'] = hashed_password
        user_dict['is_active'] = True  # New users are active by default
        
        user = self.user_repository.create(user_dict)
        
        # Create tokens for the new user
        access_token = create_access_token(user.id)
        refresh_token = self.refresh_token_repository.create_refresh_token(
            user_id=user.id,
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
            ValueError: If authentication fails
        """
        user = self.authenticate(email=email, password=password)
        if not user:
            raise ValueError("Invalid credentials")
            
        if not user.is_active:
            raise ValueError("Account is deactivated")
            
        # Update last login
        self.user_repository.update_last_login(user.id, datetime.now())
        
        # Create tokens
        access_token = create_access_token(user.id)
        refresh_token = self.refresh_token_repository.create_refresh_token(
            user_id=user.id,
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
            raise ValueError("Invalid or expired refresh token")
            
        # Create new access token
        access_token = create_access_token(token_obj.user_id)
        
        # Create new refresh token for security (token rotation)
        new_refresh_token = self.refresh_token_repository.create_refresh_token(
            user_id=token_obj.user_id,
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
            raise ValueError("Invalid refresh token")
            
        return self.refresh_token_repository.revoke_token(refresh_token)

    def logout_from_all_devices(self, user_id: int) -> bool:
        """
        Revoke all refresh tokens for a user.
        
        Args:
            user_id: User ID
            
        Returns:
            True if logout successful
        """
        revoked_count = self.refresh_token_repository.revoke_all_user_tokens(user_id)
        return revoked_count > 0
