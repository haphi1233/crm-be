from app.common.base_controller import BaseController
from app.common.base_schema import DataResponse
from app.models.user_model import User
from app.schemas.token_schema import TokenResponse, RefreshTokenRequest
from app.services.auth_service import AuthService


class AuthController(BaseController):
    """
    Controller for authentication operations.
    
    Handles login, register, token refresh, and logout operations.
    """
    
    def __init__(self, auth_service: AuthService) -> None:
        """
        Initialize AuthController with AuthService.
        
        Args:
            auth_service: AuthService instance
        """
        self.auth_service = auth_service
    
    def login(self, email: str, password: str, device_info: str = None) -> DataResponse[TokenResponse]:
        """
        Login user and return tokens.
        
        Args:
            email: User email
            password: User password
            device_info: Device information for token tracking
            
        Returns:
            Authentication tokens
        """
        try:
            tokens = self.auth_service.login_with_tokens(email, password, device_info)
            return self.success_response(
                data=tokens,
                message="Login successful"
            )
        except Exception as e:
            if "invalid credentials" in str(e).lower():
                self.unauthorized_error("Invalid email or password")
            self.handle_service_error(e)
    
    def refresh_token(self, refresh_request: RefreshTokenRequest) -> DataResponse[TokenResponse]:
        """
        Refresh access token using refresh token.
        
        Args:
            refresh_request: Refresh token request
            
        Returns:
            New authentication tokens
        """
        try:
            tokens = self.auth_service.refresh_access_token(refresh_request.refresh_token)
            return self.success_response(
                data=tokens,
                message="Token refreshed successfully"
            )
        except Exception as e:
            if "invalid" in str(e).lower() or "expired" in str(e).lower():
                self.unauthorized_error("Invalid or expired refresh token")
            self.handle_service_error(e)
    
    def logout(self, refresh_token: str, current_user: User) -> DataResponse[dict]:
        """
        Logout user by revoking refresh token.
        
        Args:
            refresh_token: Refresh token to revoke
            current_user: Current authenticated user
            
        Returns:
            Success message
        """
        try:
            success = self.auth_service.logout_user(refresh_token, current_user.id)
            if not success:
                self.error_response("Failed to logout", "400")
            
            return self.success_response(
                data={"message": "Logged out successfully"},
                message="Logged out successfully"
            )
        except Exception as e:
            self.handle_service_error(e)
    
    def logout_all(self, current_user: User) -> DataResponse[dict]:
        """
        Logout user from all devices by revoking all refresh tokens.
        
        Args:
            current_user: Current authenticated user
            
        Returns:
            Success message
        """
        try:
            success = self.auth_service.logout_from_all_devices(current_user.id)
            if not success:
                self.error_response("Failed to logout from all devices", "400")
            
            return self.success_response(
                data={"message": "Logged out from all devices successfully"},
                message="Logged out from all devices successfully"
            )
        except Exception as e:
            self.handle_service_error(e)
