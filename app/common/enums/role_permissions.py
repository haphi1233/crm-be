from app.common.enums.permissions import Permission
from app.common.enums.roles import Role


ROLE_PERMISSIONS = {
    Role.SUPER_ADMIN: [
        # All permissions including exclusive super admin rights
        Permission.READ_SELF,
        Permission.UPDATE_SELF,
        Permission.READ_USER,
        Permission.CREATE_USER,
        Permission.UPDATE_USER,
        Permission.DELETE_USER,
        Permission.MANAGE_USERS,
        Permission.READ_ADMIN,
        Permission.CREATE_ADMIN,
        Permission.UPDATE_ADMIN,
        Permission.DELETE_ADMIN,
        Permission.MANAGE_ADMINS,
        Permission.VIEW_ADMIN_PANEL,
        Permission.SYSTEM_CONFIG,
        Permission.MANAGE_ROLES,
        Permission.MANAGE_PERMISSIONS,
        Permission.SYSTEM_MAINTENANCE,
        Permission.DATABASE_ACCESS,
        Permission.BACKUP_RESTORE,
        Permission.SECURITY_AUDIT,
    ],
    Role.ADMIN: [
        # Admin can manage users but not other admins
        Permission.READ_SELF,
        Permission.UPDATE_SELF,
        Permission.READ_USER,
        Permission.CREATE_USER,
        Permission.UPDATE_USER,
        Permission.DELETE_USER,
        Permission.MANAGE_USERS,
        Permission.VIEW_ADMIN_PANEL,
        Permission.SYSTEM_CONFIG,
    ],
    Role.USER: [
        # Basic user permissions - self management only
        Permission.READ_SELF,
        Permission.UPDATE_SELF,
    ],
}

# Helper functions to check role hierarchy
def is_higher_role(role1: str, role2: str) -> bool:
    """Check if role1 has higher privilege than role2."""
    role_hierarchy = {
        Role.SUPER_ADMIN: 3,
        Role.ADMIN: 2,
        Role.USER: 1,
    }
    return role_hierarchy.get(role1, 0) > role_hierarchy.get(role2, 0)

def can_manage_role(manager_role: str, target_role: str) -> bool:
    """Check if manager_role can manage users with target_role."""
    if manager_role == Role.SUPER_ADMIN:
        return True  # Super admin can manage everyone
    if manager_role == Role.ADMIN:
        return target_role == Role.USER  # Admin can only manage users
    return False  # Users cannot manage anyone

# Default permission for authenticated users
DEFAULT_USER_PERMISSIONS = ROLE_PERMISSIONS[Role.USER]
