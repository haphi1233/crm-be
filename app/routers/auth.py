import logging
from typing import Optional

from fastapi import APIRouter, Depends, Request

from app.common.base_schema import DataResponse
from app.schemas.token_schema import TokenResponse, RefreshTokenRequest
from app.schemas.user_schema import UserRegisterRequest
from app.schemas.auth_schema import LoginRequest, LogoutRequest
from app.controllers import AuthController
from app.models import User
from app.core.dependencies import get_token_payload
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
    
    return controller.login(
        email=form_data.username, 
        password=form_data.password,
        device_info=device_info
    )


@router.post('/refresh_token', response_model=DataResponse[TokenResponse])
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
    token_payload = Depends(get_token_payload),
    controller: AuthController = Depends(get_auth_controller)
):
    """
    Logout endpoint that revokes the refresh token.
    """
    return controller.logout(request_data.refresh_token, token_payload.user_id)
