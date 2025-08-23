from enum import Enum


class Permission(str, Enum):
    """Permission enumeration."""
    # User management permissions
    READ_USER = "read_user"
    UPDATE_USER = "update_user"
    DELETE_USER = "delete_user"
    CREATE_USER = "create_user"
    
    # Admin permissions
    MANAGE_USERS = "manage_users"
    VIEW_ADMIN_PANEL = "view_admin_panel"
    SYSTEM_CONFIG = "system_config"
    
    # Self permissions
    UPDATE_SELF = "update_self"
    READ_SELF = "read_self"
