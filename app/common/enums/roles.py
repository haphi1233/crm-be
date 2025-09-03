from enum import Enum


class Role(str, Enum):
    """User role enumeration with 3-tier hierarchy: SUPER_ADMIN > ADMIN > USER."""
    SUPER_ADMIN = "super_admin"
    ADMIN = "admin"
    USER = "user"
