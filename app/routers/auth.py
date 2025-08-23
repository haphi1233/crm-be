import logging
from typing import Optional

from fastapi import APIRouter, Depends, Request

from app.common.base_schema import DataResponse
from app.schemas.token_schema import TokenResponse, RefreshTokenRequest
from app.schemas.user_schema import UserRegisterRequest
from app.schemas.auth_schema import LoginRequest, LogoutRequest
from app.controllers import AuthController
from app.models import User
from app.core.dependencies import get_current_user
from app.core.dependencies import get_auth_controller

logger = logging.getLogger()
router = APIRouter()


@router.post('/login', response_model=DataResponse[TokenResponse])
def login_access_token(
    form_data: LoginRequest, 
    request: Request,
    controller: AuthController = Depends(get_auth_controller)
):
    """
    Login endpoint that returns both access and refresh tokens.
    """
    # Extract device info from request headers
    device_info = f"{request.headers.get('user-agent', 'Unknown')} - {request.client.host}"
    
    return controller.login_user(
        email=form_data.username, 
        password=form_data.password,
        device_info=device_info
    )


@router.post('/refresh', response_model=DataResponse[TokenResponse])
def refresh_token(
    request_data: RefreshTokenRequest,
    controller: AuthController = Depends(get_auth_controller)
):
    """
    Refresh access token using refresh token.
    """
    return controller.refresh_token(request_data)


@router.post('/logout', response_model=DataResponse[dict])
def logout(
    request_data: LogoutRequest,
    current_user: User = Depends(get_current_user),
    controller: AuthController = Depends(get_auth_controller)
):
    """
    Logout endpoint that revokes the refresh token.
    """
    return controller.logout_user(request_data.refresh_token, current_user)


@router.post('/logout-all', response_model=DataResponse[dict])
def logout_all_devices(
    current_user: User = Depends(get_current_user),
    controller: AuthController = Depends(get_auth_controller)
):
    """
    Logout from all devices by revoking all refresh tokens.
    """
    return controller.logout_all_devices(current_user)


@router.post('/register', response_model=DataResponse[TokenResponse])
def register(
    register_data: UserRegisterRequest, 
    controller: AuthController = Depends(get_auth_controller)
):
    """
    Register a new user and return authentication tokens.
    """
    return controller.register_user(register_data)
