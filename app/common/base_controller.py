from abc import ABC
from typing import Any
from fastapi import status

from app.common.base_schema import DataResponse


class BaseController(ABC):
    """
    Abstract base controller class.
    
    Provides common functionality for HTTP request handling,
    response formatting, and error management.
    """
    
    @staticmethod
    def success_response(data: Any = None, message: str = "Success") -> DataResponse:
        """
        Create a successful response.
        
        Args:
            data: Response data
            message: Success message
            
        Returns:
            DataResponse with success status
        """
        return DataResponse().success_response(data=data, message=message)
    
    @staticmethod
    def error_response(message: str, code: str = "400", http_code: int = 400) -> None:
        """
        Raise an HTTP exception with error details.
        
        Args:
            message: Error message
            code: Error code
            http_code: HTTP status code
            
        Raises:
            HTTPException: With specified error details
        """
        from app.helpers.exception_handler import CustomException
        raise CustomException(http_code=http_code, code=code, message=message)
    
    @staticmethod
    def not_found_error(resource: str = "Resource") -> None:
        """
        Raise a 404 not found error.
        
        Args:
            resource: Name of the resource not found
        """
        BaseController.error_response(
            message=f"{resource} not found",
            code="404",
            http_code=status.HTTP_404_NOT_FOUND
        )
    
    @staticmethod
    def forbidden_error(message: str = "Access forbidden") -> None:
        """
        Raise a 403 forbidden error.
        
        Args:
            message: Forbidden message
        """
        BaseController.error_response(
            message=message,
            code="403",
            http_code=status.HTTP_403_FORBIDDEN
        )
    
    @staticmethod
    def unauthorized_error(message: str = "Unauthorized access") -> None:
        """
        Raise a 401 unauthorized error.
        
        Args:
            message: Unauthorized message
        """
        BaseController.error_response(
            message=message,
            code="401",
            http_code=status.HTTP_401_UNAUTHORIZED
        )
    
    @staticmethod
    def validation_error(message: str = "Validation failed") -> None:
        """
        Raise a 422 validation error.
        
        Args:
            message: Validation message
        """
        BaseController.error_response(
            message=message,
            code="422",
            http_code=status.HTTP_422_UNPROCESSABLE_ENTITY
        )
    
    def handle_service_error(self, error: Exception) -> None:
        """
        Handle service layer errors and convert to appropriate HTTP errors.
        
        Args:
            error: Exception from service layer
        """
        error_message = str(error)
        
        # Common service error patterns
        if "not found" in error_message.lower():
            self.not_found_error()
        elif "already exists" in error_message.lower():
            self.error_response(
                message=error_message,
                code="409",
                http_code=status.HTTP_409_CONFLICT
            )
        elif "invalid" in error_message.lower() or "validation" in error_message.lower():
            self.validation_error(error_message)
        else:
            # Generic server error
            self.error_response(
                message="Internal server error",
                code="500",
                http_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
