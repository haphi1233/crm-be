from typing import Optional
from pydantic import EmailStr, BaseModel

class LoginRequest(BaseModel):
    username: EmailStr = 'admin@fastapi-base.com'
    password: str = 'admin123456'

class LogoutRequest(BaseModel):
    refresh_token: Optional[str] = None
