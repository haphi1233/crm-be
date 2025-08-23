from fastapi import Request
from fastapi.responses import JSONResponse
from app.common.constants.response import ErrorMessages, ResponseCodes

class APIException(Exception):
    def __init__(self, status_code: int, message: str):
        self.status_code = status_code
        self.message = message

class NotFoundException(APIException):
    def __init__(self, message: str = ErrorMessages.NOT_FOUND):
        super().__init__(ResponseCodes.NOT_FOUND.value, message)

class ValidationException(APIException):
    def __init__(self, message: str = ErrorMessages.VALIDATION_ERROR):
        super().__init__(ResponseCodes.VALIDATION_ERROR.value, message)

class UnauthorizedException(APIException):
    def __init__(self, message: str = ErrorMessages.UNAUTHORIZED):
        super().__init__(ResponseCodes.UNAUTHORIZED.value, message)

class ForbiddenException(APIException):
    def __init__(self, message: str = ErrorMessages.FORBIDDEN):
        super().__init__(ResponseCodes.FORBIDDEN.value, message)

class ConflictException(APIException):
    def __init__(self, message: str = ErrorMessages.CONFLICT):
        super().__init__(ResponseCodes.CONFLICT.value, message)

class BusinessLogicException(APIException):
    def __init__(self, message: str):
        super().__init__(ResponseCodes.BAD_REQUEST.value, message)

# Legacy support
class CustomException(Exception):
    def __init__(self, http_code: int, code: str, message: str):
        self.http_code = http_code
        self.code = code
        self.message = message

# === RESPONSE FORMAT ===
def error_response(status_code: int, message: str, code: str = None):
    return {
        "success": False,
        "code": status_code,
        "message": message,
        "data": None
    }

# === EXCEPTION HANDLERS ===
def exception_handler(request: Request, exc: APIException) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "code": exc.status_code,
            "message": exc.message,
            "data": None
        }
    )
