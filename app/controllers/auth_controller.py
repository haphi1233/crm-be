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
        try:
            tokens = self.auth_service.login_with_tokens(email, password, device_info)
            response = self.success_response(data=tokens, message="Login successful")
            return response
        except Exception as e:
            if "invalid credentials" in str(e).lower():
                self.unauthorized_error("Invalid email or password")
            self.handle_service_error(e)
    
    def refresh_token(self, refresh_request: RefreshTokenRequest) -> DataResponse[TokenResponse]:
        try:
            tokens = self.auth_service.refresh_access_token(refresh_request.refresh_token)
            return self.success_response(
                data=tokens,
                message="Token refreshed successfully"
            )
        except Exception as e:
            if "invalid" in str(e).lower() or "expired" in str(e).lower():
                self.unauthorized_error("Invalid or expired refresh token")
    
    def logout(self, refresh_token: str, current_user: User) -> DataResponse[dict]:
        try:
            if refresh_token:
                success = self.auth_service.logout_user(refresh_token, current_user.id)
                if not success:
                    self.error_response("Failed to logout", "400")
            
            return self.success_response(
                data={"message": "Logged out successfully"},
                message="Logged out successfully"
            )
        except Exception as e:
            self.handle_service_error(e)
