"""
Organizational context-aware authorization decorators and dependencies.
"""
from functools import wraps
from typing import List, Optional, Callable, Any
from fastapi import HTTPException, Depends, status
from sqlalchemy.orm import Session

from app.core.auth_utils import get_current_user
from app.core.dependencies import get_db
from app.models.user_model import User
from app.common.enums.permissions import Permission
from app.common.enums.roles import Role
from app.services.organizational_permissions_service import OrganizationalPermissionsService


class OrganizationalAuthorizationError(HTTPException):
    """Organizational authorization error."""
    
    def __init__(self, detail: str = "Insufficient organizational permissions"):
        super().__init__(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=detail
        )


def get_organizational_permissions_service(db: Session = Depends(get_db)) -> OrganizationalPermissionsService:
    """Get organizational permissions service instance."""
    return OrganizationalPermissionsService(db)


def require_employee_access(target_employee_id: int):
    """
    Dependency to check if user can access specific employee.
    """
    def dependency(
        current_user: User = Depends(get_current_user),
        org_service: OrganizationalPermissionsService = Depends(get_organizational_permissions_service)
    ):
        if not org_service.can_access_employee(current_user, target_employee_id):
            raise OrganizationalAuthorizationError(
                f"Cannot access employee {target_employee_id}"
            )
        return current_user
    
    return dependency


def require_department_access(target_department_id: int):
    """
    Dependency to check if user can access specific department.
    """
    def dependency(
        current_user: User = Depends(get_current_user),
        org_service: OrganizationalPermissionsService = Depends(get_organizational_permissions_service)
    ):
        if not org_service.can_access_department(current_user, target_department_id):
            raise OrganizationalAuthorizationError(
                f"Cannot access department {target_department_id}"
            )
        return current_user
    
    return dependency


def require_company_access(target_company_id: int):
    """
    Dependency to check if user can access specific company.
    """
    def dependency(
        current_user: User = Depends(get_current_user),
        org_service: OrganizationalPermissionsService = Depends(get_organizational_permissions_service)
    ):
        if not org_service.can_access_company(current_user, target_company_id):
            raise OrganizationalAuthorizationError(
                f"Cannot access company {target_company_id}"
            )
        return current_user
    
    return dependency


def require_employee_management(target_employee_id: int):
    """
    Dependency to check if user can manage specific employee.
    """
    def dependency(
        current_user: User = Depends(get_current_user),
        org_service: OrganizationalPermissionsService = Depends(get_organizational_permissions_service)
    ):
        if not org_service.can_manage_employee(current_user, target_employee_id):
            raise OrganizationalAuthorizationError(
                f"Cannot manage employee {target_employee_id}"
            )
        return current_user
    
    return dependency


def require_organizational_permission(permission: Permission, context_type: str = None, context_id: int = None):
    """
    Decorator to check organizational permission in specific context.
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # Extract current_user and org_service from kwargs or dependencies
            current_user = kwargs.get('current_user')
            org_service = kwargs.get('org_service')
            
            if not current_user or not org_service:
                raise OrganizationalAuthorizationError("Missing authentication context")
            
            # Check base permission first
            from app.common.enums.role_permissions import has_permission as base_has_permission
            if not base_has_permission(current_user, permission):
                raise OrganizationalAuthorizationError(f"Missing permission: {permission.value}")
            
            # Check organizational context if specified
            if context_type and context_id:
                context_permissions = org_service.get_user_permissions_in_context(
                    current_user, context_type, context_id
                )
                if permission not in context_permissions:
                    raise OrganizationalAuthorizationError(
                        f"Missing permission {permission.value} in {context_type} context"
                    )
            
            return await func(*args, **kwargs)
        
        return wrapper
    return decorator


class OrganizationalPermissionChecker:
    """Enhanced permission checker with organizational context."""
    
    def __init__(self, org_service: OrganizationalPermissionsService):
        self.org_service = org_service
    
    def can_access_employee_data(self, user: User, employee_id: int) -> bool:
        """Check if user can access employee data."""
        return self.org_service.can_access_employee(user, employee_id)
    
    def can_manage_employee_data(self, user: User, employee_id: int) -> bool:
        """Check if user can manage employee data."""
        return self.org_service.can_manage_employee(user, employee_id)
    
    def can_access_department_data(self, user: User, department_id: int) -> bool:
        """Check if user can access department data."""
        return self.org_service.can_access_department(user, department_id)
    
    def can_access_company_data(self, user: User, company_id: int) -> bool:
        """Check if user can access company data."""
        return self.org_service.can_access_company(user, company_id)
    
    def get_user_scope(self, user: User) -> dict:
        """Get user's organizational scope."""
        return {
            "accessible_companies": self.org_service.get_accessible_company_ids(user),
            "accessible_departments": self.org_service.get_accessible_department_ids(user),
            "organizational_context": self.org_service.get_user_organizational_context(user)
        }
    
    def filter_accessible_companies(self, user: User, company_ids: List[int]) -> List[int]:
        """Filter company IDs to only those user can access."""
        accessible = self.org_service.get_accessible_company_ids(user)
        return [cid for cid in company_ids if cid in accessible]
    
    def filter_accessible_departments(self, user: User, department_ids: List[int], company_id: int = None) -> List[int]:
        """Filter department IDs to only those user can access."""
        accessible = self.org_service.get_accessible_department_ids(user, company_id)
        return [did for did in department_ids if did in accessible]


# Enhanced FastAPI dependencies for organizational access control
async def require_company_scope_access(
    current_user: User = Depends(get_current_user),
    org_service: OrganizationalPermissionsService = Depends(get_organizational_permissions_service)
) -> tuple[User, List[int]]:
    """
    Dependency that returns user and their accessible company IDs.
    """
    accessible_companies = org_service.get_accessible_company_ids(current_user)
    if not accessible_companies:
        raise OrganizationalAuthorizationError("No accessible companies")
    
    return current_user, accessible_companies


async def require_department_scope_access(
    company_id: Optional[int] = None,
    current_user: User = Depends(get_current_user),
    org_service: OrganizationalPermissionsService = Depends(get_organizational_permissions_service)
) -> tuple[User, List[int]]:
    """
    Dependency that returns user and their accessible department IDs.
    """
    accessible_departments = org_service.get_accessible_department_ids(current_user, company_id)
    if not accessible_departments:
        raise OrganizationalAuthorizationError("No accessible departments")
    
    return current_user, accessible_departments


async def get_organizational_context(
    current_user: User = Depends(get_current_user),
    org_service: OrganizationalPermissionsService = Depends(get_organizational_permissions_service)
) -> dict:
    """
    Dependency that returns user's full organizational context.
    """
    return org_service.get_user_organizational_context(current_user)


# Utility functions for route-level access control
def validate_company_access(user: User, company_id: int, org_service: OrganizationalPermissionsService):
    """Validate company access and raise error if denied."""
    if not org_service.can_access_company(user, company_id):
        raise OrganizationalAuthorizationError(f"Access denied to company {company_id}")


def validate_department_access(user: User, department_id: int, org_service: OrganizationalPermissionsService):
    """Validate department access and raise error if denied."""
    if not org_service.can_access_department(user, department_id):
        raise OrganizationalAuthorizationError(f"Access denied to department {department_id}")


def validate_employee_access(user: User, employee_id: int, org_service: OrganizationalPermissionsService):
    """Validate employee access and raise error if denied."""
    if not org_service.can_access_employee(user, employee_id):
        raise OrganizationalAuthorizationError(f"Access denied to employee {employee_id}")


def validate_employee_management(user: User, employee_id: int, org_service: OrganizationalPermissionsService):
    """Validate employee management access and raise error if denied."""
    if not org_service.can_manage_employee(user, employee_id):
        raise OrganizationalAuthorizationError(f"Cannot manage employee {employee_id}")
