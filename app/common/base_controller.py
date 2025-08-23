from abc import ABC
from typing import Any
from fastapi import status

from app.common.base_schema import DataResponse
from app.common.constants.response import ErrorMessages, SuccessMessages
from app.helpers.exception_handler import (
    NotFoundException,
    UnauthorizedException, 
    ForbiddenException,
    ValidationException,
    ConflictException,
    BusinessLogicException
)


class BaseController(ABC):
    """
    Abstract base controller class.
    
    Provides common functionality for HTTP request handling,
    response formatting, and error management.
    """
    
    @staticmethod
    def success_response(data: Any = None, message: str = SuccessMessages.SUCCESS) -> DataResponse:
        """
        Create a successful response.
        
        Args:
            data: Response data
            message: Success message
            
        Returns:
            DataResponse with success status
        """
        response = DataResponse().success_response(data=data)
        if message != SuccessMessages.SUCCESS:
            response.message = message
        return response
    
    @staticmethod
    def not_found_error(message: str = ErrorMessages.NOT_FOUND) -> None:
        raise NotFoundException(message)
    
    @staticmethod
    def forbidden_error(message: str = ErrorMessages.FORBIDDEN) -> None:
        raise ForbiddenException(message)
    
    @staticmethod
    def unauthorized_error(message: str = ErrorMessages.UNAUTHORIZED) -> None:
        raise UnauthorizedException(message)
    
    @staticmethod
    def validation_error(message: str = ErrorMessages.VALIDATION_ERROR) -> None:
        raise ValidationException(message)
    
    @staticmethod
    def conflict_error(message: str = ErrorMessages.CONFLICT) -> None:
        raise ConflictException(message)
