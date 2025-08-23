from app.common.base_controller import BaseController
from app.common.base_schema import DataResponse
from app.common.constants.response import SuccessMessages, ErrorMessages
from app.models.user_model import User
from app.schemas.token_schema import TokenResponse, RefreshTokenRequest
from app.services.auth_service import AuthService


class AuthController(BaseController):

    def __init__(self, auth_service: AuthService) -> None:
        self.auth_service = auth_service
    
    def login(self, email: str, password: str, device_info: str = None) -> DataResponse[TokenResponse]:
        tokens = self.auth_service.login_with_tokens(email, password, device_info)
        return self.success_response(data=tokens, message=SuccessMessages.LOGIN_SUCCESS)
    
    def refresh_token(self, refresh_request: RefreshTokenRequest) -> DataResponse[TokenResponse]:
        tokens = self.auth_service.refresh_access_token(refresh_request.refresh_token)
        return self.success_response(
            data=tokens,
            message=SuccessMessages.TOKEN_REFRESHED
        )
    
    def logout(self, refresh_token: str, user_id: int) -> DataResponse[dict]:
        if refresh_token:
            success = self.auth_service.logout_user(refresh_token, user_id)
            if not success:
                self.validation_error("Failed to logout")
        
        return self.success_response(
            data={"message": SuccessMessages.LOGOUT_SUCCESS},
            message=SuccessMessages.LOGOUT_SUCCESS
        )
