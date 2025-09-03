from enum import Enum


class Permission(str, Enum):
    """Permission enumeration for 3-tier authorization system."""
    
    # Self permissions (all users can do these)
    READ_SELF = "read_self"
    UPDATE_SELF = "update_self"
    
    # User management permissions (admin and above)
    READ_USER = "read_user"
    CREATE_USER = "create_user"
    UPDATE_USER = "update_user"
    DELETE_USER = "delete_user"
    MANAGE_USERS = "manage_users"
    
    # Admin management permissions (super admin only)
    READ_ADMIN = "read_admin"
    CREATE_ADMIN = "create_admin"
    UPDATE_ADMIN = "update_admin"
    DELETE_ADMIN = "delete_admin"
    MANAGE_ADMINS = "manage_admins"
    
    # System-level permissions
    VIEW_ADMIN_PANEL = "view_admin_panel"
    SYSTEM_CONFIG = "system_config"
    MANAGE_ROLES = "manage_roles"
    MANAGE_PERMISSIONS = "manage_permissions"
    
    # Super admin exclusive permissions
    SYSTEM_MAINTENANCE = "system_maintenance"
    DATABASE_ACCESS = "database_access"
    BACKUP_RESTORE = "backup_restore"
    SECURITY_AUDIT = "security_audit"
