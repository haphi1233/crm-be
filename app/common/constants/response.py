"""
Message constants for API responses
"""
from enum import Enum


class ErrorMessages:
    """Error message constants"""
    # General errors
    NOT_FOUND = "Resource not found"
    UNAUTHORIZED = "Authentication required"
    FORBIDDEN = "Access forbidden"
    VALIDATION_ERROR = "Invalid data provided"
    CONFLICT = "Resource already exists"
    INTERNAL_ERROR = "Internal server error"
    
    # User specific errors
    USER_NOT_FOUND = "User not found"
    USER_ALREADY_EXISTS = "User already exists"
    EMAIL_ALREADY_REGISTERED = "Email already registered"
    INVALID_CREDENTIALS = "Invalid email or password"
    INVALID_TOKEN = "Invalid or expired token"
    
    # Authentication errors
    INVALID_LOGIN = "Invalid email or password"
    TOKEN_EXPIRED = "Token has expired"
    REFRESH_TOKEN_INVALID = "Invalid refresh token"
    LOGIN_REQUIRED = "Login required"
    
    # Validation errors
    INVALID_EMAIL_FORMAT = "Invalid email format"
    PASSWORD_TOO_WEAK = "Password must be at least 8 characters"
    REQUIRED_FIELD_MISSING = "Required field is missing"
    INVALID_ID_FORMAT = "Invalid ID format"
    
    # Business logic errors
    CANNOT_DELETE_ADMIN = "Cannot delete admin user"
    INSUFFICIENT_PERMISSIONS = "Insufficient permissions"
    OPERATION_NOT_ALLOWED = "Operation not allowed"


class SuccessMessages:
    """Success message constants"""
    # General
    SUCCESS = "Success"
    CREATED = "Resource created successfully"
    UPDATED = "Resource updated successfully"  
    DELETED = "Resource deleted successfully"
    
    # User operations
    USER_CREATED = "User created successfully"
    USER_UPDATED = "User updated successfully"
    USER_DELETED = "User deleted successfully"
    PROFILE_UPDATED = "Profile updated successfully"
    
    # Authentication
    LOGIN_SUCCESS = "Login successful"
    LOGOUT_SUCCESS = "Logout successful"
    TOKEN_REFRESHED = "Token refreshed successfully"
    
    # Admin operations
    ADMIN_CREATED = "Admin user created successfully"


class ResponseCodes(Enum):
    SUCCESS = 200
    CREATED = 201
    NO_CONTENT = 204
    BAD_REQUEST = 400
    UNAUTHORIZED = 401
    FORBIDDEN = 403
    NOT_FOUND = 404
    CONFLICT = 409
    VALIDATION_ERROR = 422
    INTERNAL_ERROR = 500


class LogMessages:
    """Log message constants"""
    # User operations
    USER_LOGIN_ATTEMPT = "User login attempt: {email}"
    USER_LOGIN_SUCCESS = "User login successful: {email}"
    USER_LOGIN_FAILED = "User login failed: {email}"
    USER_CREATED_LOG = "New user created: {email}"
    USER_UPDATED_LOG = "User updated: {user_id}"
    USER_DELETED_LOG = "User deleted: {user_id}"
    
    # System operations
    DB_CONNECTION_ERROR = "Database connection error: {error}"
    API_REQUEST_LOG = "API request: {method} {path}"
    VALIDATION_ERROR_LOG = "Validation error: {error}"
    EXCEPTION_CAUGHT = "Exception caught: {exception}"
