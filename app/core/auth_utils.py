import jwt
from typing import Any, Union, Dict, Optional
from datetime import datetime, timedelta
from passlib.context import CryptContext

from app.core.config import settings
from app.models.user_model import User

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def create_access_token(user: User, expires_delta: Optional[timedelta] = None) -> str:
    """
    Create JWT access token.
    
    Args:
        user_id: User ID to encode in token
        expires_delta: Optional custom expiration time
        
    Returns:
        Encoded JWT token string
    """
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(seconds=settings.ACCESS_TOKEN_EXPIRE_SECONDS)
    
    to_encode = {
        "exp": expire, 
        'role': user.role,
        "user_id": str(user.id),
        "type": "access"
    }
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.SECURITY_ALGORITHM)
    return encoded_jwt


def create_refresh_token(user: User) -> str:
    """
    Create JWT refresh token with longer expiration.
    
    Args:
        user: User object to encode in token
        
    Returns:
        Encoded JWT refresh token string
    """
    expire = datetime.utcnow() + timedelta(days=30)  # Refresh tokens expire in 30 days
    to_encode = {
        "exp": expire,
        "user_id": str(user.id),
        "role": user.role,
        "type": "refresh"
    }
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.SECURITY_ALGORITHM)
    return encoded_jwt


def decode_token(token: str) -> Optional[Dict[str, Any]]:
    """
    Decode JWT token and return payload.
    
    Args:
        token: JWT token string to decode
        
    Returns:
        Token payload if valid, None if invalid
    """
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.SECURITY_ALGORITHM])
        return payload
    except jwt.PyJWTError:
        return None


def verify_token_type(token: str, expected_type: str) -> bool:
    """
    Verify that token is of expected type (access/refresh).
    
    Args:
        token: JWT token string
        expected_type: Expected token type ('access' or 'refresh')
        
    Returns:
        True if token type matches, False otherwise
    """
    payload = decode_token(token)
    if not payload:
        return False
    return payload.get("type") == expected_type


def get_token_expiry_time() -> int:
    """
    Get access token expiry time in seconds.
    
    Returns:
        Token expiry time in seconds
    """
    return settings.ACCESS_TOKEN_EXPIRE_SECONDS


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verify a plain password against hashed password.
    
    Args:
        plain_password: Plain text password
        hashed_password: Hashed password from database
        
    Returns:
        True if password matches, False otherwise
    """
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    """
    Hash a password using bcrypt.
    
    Args:
        password: Plain text password
        
    Returns:
        Hashed password string
    """
    return pwd_context.hash(password)
