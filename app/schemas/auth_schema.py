from pydantic import EmailStr, BaseModel

class LoginRequest(BaseModel):
    username: EmailStr = 'pqhoa'
    password: str = '123456'

class LogoutRequest(BaseModel):
    refresh_token: str
