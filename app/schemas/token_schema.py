from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class Token(BaseModel):
    access_token: str
    token_type: str = 'bearer'


class TokenPayload(BaseModel):
    user_id: Optional[int] = None


class TokenResponse(BaseModel):
    """Schema for comprehensive token response with both access and refresh tokens."""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int  # seconds until access token expires


class RefreshTokenBase(BaseModel):
    """Base schema for RefreshToken."""
    user_id: int
    device_info: Optional[str] = None


class RefreshTokenCreate(RefreshTokenBase):
    """Schema for creating a refresh token."""
    token: str
    expires_at: datetime


class RefreshTokenResponse(BaseModel):
    """Schema for refresh token response."""
    id: int
    token: str
    user_id: int
    expires_at: datetime
    is_revoked: bool
    device_info: Optional[str]
    created_at: datetime
    
    class Config:
        from_attributes = True


class RefreshTokenRequest(BaseModel):
    """Schema for refresh token request."""
    refresh_token: str


class RefreshTokenValidation(BaseModel):
    """Schema for refresh token validation."""
    is_valid: bool
    user_id: Optional[int] = None
    error_message: Optional[str] = None
