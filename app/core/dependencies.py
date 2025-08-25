import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer
from pydantic import ValidationError
from starlette import status

from app.core.config import settings
from app.core.database import get_db
from app.models.user_model import User
from app.repositories.user_repository import UserRepository
from app.repositories.refresh_token_repository import RefreshTokenRepository
from app.services.user_service import UserService
from app.services.auth_service import AuthService
from app.controllers import UserController, AuthController
from app.schemas.token_schema import TokenPayload


# -----------------------------------------------------------------------------------------
# Database Dependencies
def get_user_repository(db_session=Depends(get_db)) -> UserRepository:
    """Get UserRepository with proper database session."""
    return UserRepository(db_session)


def get_refresh_token_repository(db_session=Depends(get_db)) -> RefreshTokenRepository:
    """Get RefreshTokenRepository with proper database session."""
    return RefreshTokenRepository(db_session)

# -----------------------------------------------------------------------------------------
# Service Dependencies  
def get_user_service(
    user_repository: UserRepository = Depends(get_user_repository)
) -> UserService:
    """Get UserService with injected repository."""
    return UserService(user_repository)


def get_auth_service(
    user_repository: UserRepository = Depends(get_user_repository),
    refresh_token_repository: RefreshTokenRepository = Depends(get_refresh_token_repository)
) -> AuthService:
    """Get AuthService with injected repositories."""
    return AuthService(user_repository, refresh_token_repository)

# -----------------------------------------------------------------------------------------
# Controller Dependencies
def get_user_controller(
    user_service: UserService = Depends(get_user_service)
) -> UserController:
    """Get UserController with injected service."""
    return UserController(user_service)


def get_auth_controller(
    auth_service: AuthService = Depends(get_auth_service)
) -> AuthController:
    """Get AuthController with injected service."""
    return AuthController(auth_service)


# -----------------------------------------------------------------------------------------
# Authentication Dependencies
reusable_oauth2 = HTTPBearer(scheme_name='Authorization')


def get_token_payload(
    http_authorization_credentials=Depends(reusable_oauth2)
) -> TokenPayload:
    """
    Get token payload from JWT without database lookup.
    
    Args:
        http_authorization_credentials: HTTP Bearer token
        
    Returns:
        Token payload with user_id, role, type
        
    Raises:
        HTTPException: If token is invalid
    """
    try:
        payload = jwt.decode(
            http_authorization_credentials.credentials, 
            settings.SECRET_KEY,
            algorithms=[settings.SECURITY_ALGORITHM]
        )
        token_data = TokenPayload(**payload)
        return token_data
    except (jwt.PyJWTError, ValidationError):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Could not validate credentials",
        )


def get_current_user(
    token_payload: TokenPayload = Depends(get_token_payload),
    user_repository: UserRepository = Depends(get_user_repository)
) -> User:
    """
    Get current authenticated user from token payload.
    
    Args:
        token_payload: JWT token payload
        user_repository: User repository instance
        
    Returns:
        Current user instance
        
    Raises:
        HTTPException: If user not found or inactive
    """
    user = user_repository.get_by_id(token_payload.user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Inactive user"
        )
    
    return user

