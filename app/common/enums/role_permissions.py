from app.common.enums.permissions import Permission
from app.common.enums.roles import Role


ROLE_PERMISSIONS = {    
    Role.ADMIN: [
        Permission.READ_USER,
        Permission.UPDATE_USER,
        Permission.DELETE_USER,
        Permission.CREATE_USER,
        Permission.MANAGE_USERS,
        Permission.VIEW_ADMIN_PANEL,
        Permission.SYSTEM_CONFIG,
        Permission.UPDATE_SELF,
        Permission.READ_SELF,
    ],
    Role.USER: [
        Permission.UPDATE_SELF,
        Permission.READ_SELF,
    ],
    Role.GUEST: [
        # No permissions for guest users
    ]
}

# Default permission for authenticated users
DEFAULT_USER_PERMISSIONS = ROLE_PERMISSIONS[Role.USER]
