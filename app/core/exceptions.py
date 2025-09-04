"""
Core exception classes for the application.
"""

# Import existing exception classes and create aliases for consistency
from app.helpers.exception_handler import (
    NotFoundException as NotFoundError,
    ValidationException as ValidationError,
    BusinessLogicException as BusinessLogicError,
    ForbiddenException as ForbiddenError,
    UnauthorizedException as UnauthorizedError,
    ConflictException as ConflictError,
    APIException
)

# Export all exception classes
__all__ = [
    'NotFoundError',
    'ValidationError', 
    'BusinessLogicError',
    'ForbiddenError',
    'UnauthorizedError',
    'ConflictError',
    'APIException'
]
