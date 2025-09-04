"""
Organizational permissions service for context-aware authorization.
"""
from typing import List, Optional, Set
from sqlalchemy.orm import Session

from app.models.user_model import User
from app.models.employee_model import Employee
from app.models.department_model import Department
from app.models.company_model import Company
from app.common.enums.permissions import Permission
from app.common.enums.roles import Role
from app.repositories.employee_repository import EmployeeRepository
from app.repositories.department_repository import DepartmentRepository
from app.repositories.company_repository import CompanyRepository


class OrganizationalPermissionsService:
    """Service for organizational context-aware permissions."""

    def __init__(self, db: Session):
        self.db = db
        self.employee_repo = EmployeeRepository(db)
        self.department_repo = DepartmentRepository(db)
        self.company_repo = CompanyRepository(db)

    def get_user_organizational_context(self, user: User) -> dict:
        """Get organizational context for a user."""
        if not user.employee_id:
            return {
                "has_employee": False,
                "company_id": None,
                "department_id": None,
                "is_manager": False,
                "managed_departments": [],
                "managed_employees": [],
                "organizational_level": "external"
            }

        employee = self.employee_repo.get_by_id(user.employee_id)
        if not employee:
            return {"has_employee": False}

        # Get managed departments
        managed_departments = self.department_repo.get_departments_by_manager(employee.id)
        
        # Get direct reports
        managed_employees = self.employee_repo.get_direct_reports(employee.id)

        return {
            "has_employee": True,
            "employee_id": employee.id,
            "company_id": employee.company_id,
            "department_id": employee.department_id,
            "is_manager": len(managed_departments) > 0 or len(managed_employees) > 0,
            "managed_departments": [dept.id for dept in managed_departments],
            "managed_employees": [emp.id for emp in managed_employees],
            "organizational_level": self._determine_organizational_level(employee),
            "job_level": employee.job_level,
            "employee_code": employee.employee_code
        }

    def _determine_organizational_level(self, employee: Employee) -> str:
        """Determine organizational level based on job level and management status."""
        if not employee.job_level:
            return "staff"
        
        job_level = employee.job_level.lower()
        
        if any(level in job_level for level in ["ceo", "president", "executive", "c-level"]):
            return "executive"
        elif any(level in job_level for level in ["director", "vp", "vice president"]):
            return "director"
        elif any(level in job_level for level in ["manager", "head", "lead", "supervisor"]):
            return "manager"
        elif any(level in job_level for level in ["senior", "principal", "specialist"]):
            return "senior"
        else:
            return "staff"

    def can_access_employee(self, user: User, target_employee_id: int) -> bool:
        """Check if user can access employee information."""
        # Super admin can access all
        if user.role == Role.SUPER_ADMIN:
            return True
        
        # Admin can access all in their scope
        if user.role == Role.ADMIN:
            return True

        context = self.get_user_organizational_context(user)
        
        # If user has no employee record, only self access for users
        if not context["has_employee"]:
            return user.role != Role.USER
        
        # Can always access own employee record
        if context["employee_id"] == target_employee_id:
            return True
        
        # Managers can access their direct reports
        if target_employee_id in context["managed_employees"]:
            return True
        
        # Department managers can access employees in their departments
        target_employee = self.employee_repo.get_by_id(target_employee_id)
        if target_employee and target_employee.department_id in context["managed_departments"]:
            return True
        
        # Same company access for certain roles
        if (target_employee and 
            target_employee.company_id == context["company_id"] and
            context["organizational_level"] in ["executive", "director"]):
            return True
        
        return False

    def can_access_department(self, user: User, department_id: int) -> bool:
        """Check if user can access department information."""
        if user.role == Role.SUPER_ADMIN:
            return True
        
        if user.role == Role.ADMIN:
            return True

        context = self.get_user_organizational_context(user)
        
        if not context["has_employee"]:
            return False
        
        # Can access own department
        if context["department_id"] == department_id:
            return True
        
        # Can access managed departments
        if department_id in context["managed_departments"]:
            return True
        
        # Executives can access all departments in their company
        department = self.department_repo.get_by_id(department_id)
        if (department and 
            department.company_id == context["company_id"] and
            context["organizational_level"] == "executive"):
            return True
        
        return False

    def can_access_company(self, user: User, company_id: int) -> bool:
        """Check if user can access company information."""
        if user.role == Role.SUPER_ADMIN:
            return True
        
        if user.role == Role.ADMIN:
            return True

        context = self.get_user_organizational_context(user)
        
        if not context["has_employee"]:
            return False
        
        # Can access own company
        if context["company_id"] == company_id:
            return True
        
        return False

    def can_manage_employee(self, user: User, target_employee_id: int) -> bool:
        """Check if user can manage (edit/delete) employee."""
        if user.role == Role.SUPER_ADMIN:
            return True
        
        # Admin can manage based on organizational hierarchy
        if user.role == Role.ADMIN:
            context = self.get_user_organizational_context(user)
            if context["has_employee"]:
                # Admin employees can manage within their scope
                return self._can_manage_within_scope(context, target_employee_id)
            else:
                # System admin can manage all
                return True
        
        context = self.get_user_organizational_context(user)
        
        if not context["has_employee"]:
            return False
        
        # Cannot manage self through this method
        if context["employee_id"] == target_employee_id:
            return False
        
        # Direct managers can manage their reports
        if target_employee_id in context["managed_employees"]:
            return True
        
        return False

    def _can_manage_within_scope(self, context: dict, target_employee_id: int) -> bool:
        """Check if user can manage employee within organizational scope."""
        target_employee = self.employee_repo.get_by_id(target_employee_id)
        if not target_employee:
            return False
        
        # Same company executives can manage most employees
        if (target_employee.company_id == context["company_id"] and
            context["organizational_level"] == "executive"):
            # Cannot manage other executives or higher level employees
            target_level = self._determine_organizational_level(target_employee)
            return target_level not in ["executive"]
        
        # Directors can manage within their scope
        if context["organizational_level"] == "director":
            target_level = self._determine_organizational_level(target_employee)
            return target_level in ["manager", "senior", "staff"]
        
        # Managers can manage their direct reports
        return target_employee_id in context["managed_employees"]

    def get_accessible_company_ids(self, user: User) -> List[int]:
        """Get list of company IDs user can access."""
        if user.role == Role.SUPER_ADMIN:
            companies = self.company_repo.get_all()
            return [company.id for company in companies]
        
        if user.role == Role.ADMIN:
            context = self.get_user_organizational_context(user)
            if context["has_employee"]:
                return [context["company_id"]] if context["company_id"] else []
            else:
                # System admin can access all
                companies = self.company_repo.get_all()
                return [company.id for company in companies]
        
        context = self.get_user_organizational_context(user)
        if context["has_employee"] and context["company_id"]:
            return [context["company_id"]]
        
        return []

    def get_accessible_department_ids(self, user: User, company_id: Optional[int] = None) -> List[int]:
        """Get list of department IDs user can access."""
        if user.role == Role.SUPER_ADMIN:
            if company_id:
                departments = self.department_repo.get_by_company_id(company_id)
            else:
                departments = self.department_repo.get_all()
            return [dept.id for dept in departments]
        
        context = self.get_user_organizational_context(user)
        
        if not context["has_employee"]:
            if user.role == Role.ADMIN:
                # System admin
                if company_id:
                    departments = self.department_repo.get_by_company_id(company_id)
                else:
                    departments = self.department_repo.get_all()
                return [dept.id for dept in departments]
            return []
        
        accessible_departments = set()
        
        # Own department
        if context["department_id"]:
            accessible_departments.add(context["department_id"])
        
        # Managed departments
        accessible_departments.update(context["managed_departments"])
        
        # If executive, all departments in company
        if context["organizational_level"] == "executive" and context["company_id"]:
            company_departments = self.department_repo.get_by_company_id(context["company_id"])
            accessible_departments.update([dept.id for dept in company_departments])
        
        # Filter by company if specified
        if company_id:
            filtered_departments = []
            for dept_id in accessible_departments:
                dept = self.department_repo.get_by_id(dept_id)
                if dept and dept.company_id == company_id:
                    filtered_departments.append(dept_id)
            return filtered_departments
        
        return list(accessible_departments)

    def get_user_permissions_in_context(self, user: User, context_type: str, context_id: int) -> Set[Permission]:
        """Get user permissions within specific organizational context."""
        base_permissions = set()
        
        # Get base role permissions
        from app.common.enums.role_permissions import ROLE_PERMISSIONS
        base_permissions.update(ROLE_PERMISSIONS.get(user.role, []))
        
        org_context = self.get_user_organizational_context(user)
        
        if context_type == "company":
            if self.can_access_company(user, context_id):
                if org_context["organizational_level"] == "executive":
                    base_permissions.update([
                        Permission.VIEW_ADMIN_PANEL,
                        Permission.MANAGE_USERS,
                        Permission.READ_USER,
                        Permission.UPDATE_USER
                    ])
        
        elif context_type == "department":
            if self.can_access_department(user, context_id):
                if context_id in org_context.get("managed_departments", []):
                    base_permissions.update([
                        Permission.MANAGE_USERS,
                        Permission.READ_USER,
                        Permission.UPDATE_USER,
                        Permission.VIEW_ADMIN_PANEL
                    ])
        
        elif context_type == "employee":
            if self.can_access_employee(user, context_id):
                if context_id in org_context.get("managed_employees", []):
                    base_permissions.update([
                        Permission.READ_USER,
                        Permission.UPDATE_USER
                    ])
        
        return base_permissions

    # Asset-related permissions
    async def can_view_asset(self, employee_id: int, asset_id: int) -> bool:
        """Check if employee can view a specific asset."""
        from app.models.asset_model import Asset
        
        asset = self.db.query(Asset).filter(Asset.id == asset_id).first()
        if not asset:
            return False
        
        employee = self.employee_repo.get_by_id(employee_id)
        if not employee:
            return False
        
        # Can view own assigned assets
        if asset.current_assigned_employee_id == employee_id:
            return True
        
        # Can view assets in same company
        if asset.company_id == employee.company_id:
            return True
        
        # Can view assets in managed departments
        if asset.department_id and asset.department_id in self._get_managed_department_ids(employee_id):
            return True
        
        return False
    
    async def can_manage_asset(self, employee_id: int, asset_id: int) -> bool:
        """Check if employee can manage (assign/update) a specific asset."""
        from app.models.asset_model import Asset
        
        asset = self.db.query(Asset).filter(Asset.id == asset_id).first()
        if not asset:
            return False
        
        employee = self.employee_repo.get_by_id(employee_id)
        if not employee:
            return False
        
        # Asset creators can manage their assets
        if asset.created_by_employee_id == employee_id:
            return True
        
        # Department managers can manage department assets
        if asset.department_id and asset.department_id in self._get_managed_department_ids(employee_id):
            return True
        
        # Company executives can manage company assets
        org_level = self._determine_organizational_level(employee)
        if asset.company_id == employee.company_id and org_level in ["executive", "director"]:
            return True
        
        return False
    
    async def can_view_company_assets(self, employee_id: int, company_id: int) -> bool:
        """Check if employee can view company assets."""
        employee = self.employee_repo.get_by_id(employee_id)
        if not employee:
            return False
        
        # Can view assets in own company
        if employee.company_id == company_id:
            return True
        
        return False
    
    async def can_manage_company_assets(self, employee_id: int, company_id: int) -> bool:
        """Check if employee can manage company assets."""
        employee = self.employee_repo.get_by_id(employee_id)
        if not employee:
            return False
        
        # Only same company employees with management roles
        if employee.company_id != company_id:
            return False
        
        org_level = self._determine_organizational_level(employee)
        return org_level in ["executive", "director", "manager"]
    
    async def can_view_department_assets(self, employee_id: int, department_id: int) -> bool:
        """Check if employee can view department assets."""
        employee = self.employee_repo.get_by_id(employee_id)
        if not employee:
            return False
        
        # Can view own department assets
        if employee.department_id == department_id:
            return True
        
        # Can view managed department assets
        if department_id in self._get_managed_department_ids(employee_id):
            return True
        
        # Company executives can view all department assets in their company
        department = self.department_repo.get_by_id(department_id)
        if department and department.company_id == employee.company_id:
            org_level = self._determine_organizational_level(employee)
            return org_level in ["executive", "director"]
        
        return False
    
    async def can_view_employee_assets(self, employee_id: int, target_employee_id: int) -> bool:
        """Check if employee can view another employee's assets."""
        employee = self.employee_repo.get_by_id(employee_id)
        target_employee = self.employee_repo.get_by_id(target_employee_id)
        
        if not employee or not target_employee:
            return False
        
        # Can view own assets
        if employee_id == target_employee_id:
            return True
        
        # Managers can view their direct reports' assets
        if target_employee_id in self._get_managed_employee_ids(employee_id):
            return True
        
        # Same company management can view subordinate assets
        if employee.company_id == target_employee.company_id:
            org_level = self._determine_organizational_level(employee)
            target_level = self._determine_organizational_level(target_employee)
            
            level_hierarchy = ["staff", "senior", "manager", "director", "executive"]
            if (org_level in level_hierarchy and target_level in level_hierarchy and 
                level_hierarchy.index(org_level) > level_hierarchy.index(target_level)):
                return True
        
        return False

    # Task-related permissions
    async def can_view_task(self, employee_id: int, task_id: int) -> bool:
        """Check if employee can view a specific task."""
        from app.models.task_model import Task
        
        task = self.db.query(Task).filter(Task.id == task_id).first()
        if not task:
            return False
        
        employee = self.employee_repo.get_by_id(employee_id)
        if not employee:
            return False
        
        # Can view own assigned tasks
        if task.assigned_to_employee_id == employee_id:
            return True
        
        # Can view own created tasks
        if task.created_by_employee_id == employee_id:
            return True
        
        # Can view tasks in same company
        if task.company_id == employee.company_id:
            return True
        
        # Can view tasks in managed departments
        if task.department_id and task.department_id in self._get_managed_department_ids(employee_id):
            return True
        
        return False
    
    async def can_manage_task(self, employee_id: int, task_id: int) -> bool:
        """Check if employee can manage (assign/update) a specific task."""
        from app.models.task_model import Task
        
        task = self.db.query(Task).filter(Task.id == task_id).first()
        if not task:
            return False
        
        employee = self.employee_repo.get_by_id(employee_id)
        if not employee:
            return False
        
        # Task creators can manage their tasks
        if task.created_by_employee_id == employee_id:
            return True
        
        # Department managers can manage department tasks
        if task.department_id and task.department_id in self._get_managed_department_ids(employee_id):
            return True
        
        # Company executives can manage company tasks
        org_level = self._determine_organizational_level(employee)
        if task.company_id == employee.company_id and org_level in ["executive", "director"]:
            return True
        
        return False
    
    async def can_approve_task(self, employee_id: int, task_id: int) -> bool:
        """Check if employee can approve a task."""
        from app.models.task_model import Task
        
        task = self.db.query(Task).filter(Task.id == task_id).first()
        if not task:
            return False
        
        employee = self.employee_repo.get_by_id(employee_id)
        if not employee:
            return False
        
        # Cannot approve own tasks
        if task.assigned_to_employee_id == employee_id or task.created_by_employee_id == employee_id:
            return False
        
        # Department managers can approve department tasks
        if task.department_id and task.department_id in self._get_managed_department_ids(employee_id):
            return True
        
        # Company management can approve company tasks
        org_level = self._determine_organizational_level(employee)
        if task.company_id == employee.company_id and org_level in ["executive", "director", "manager"]:
            return True
        
        return False
    
    async def can_log_task_time(self, employee_id: int, task_id: int) -> bool:
        """Check if employee can log time for a task."""
        from app.models.task_model import Task
        
        task = self.db.query(Task).filter(Task.id == task_id).first()
        if not task:
            return False
        
        # Can log time for own assigned tasks
        if task.assigned_to_employee_id == employee_id:
            return True
        
        # Can log time for own created tasks
        if task.created_by_employee_id == employee_id:
            return True
        
        return False
    
    async def can_view_company_tasks(self, employee_id: int, company_id: int) -> bool:
        """Check if employee can view company tasks."""
        employee = self.employee_repo.get_by_id(employee_id)
        if not employee:
            return False
        
        # Can view tasks in own company
        if employee.company_id == company_id:
            return True
        
        return False
    
    async def can_manage_company_tasks(self, employee_id: int, company_id: int) -> bool:
        """Check if employee can manage company tasks."""
        employee = self.employee_repo.get_by_id(employee_id)
        if not employee:
            return False
        
        # Only same company employees with management roles
        if employee.company_id != company_id:
            return False
        
        org_level = self._determine_organizational_level(employee)
        return org_level in ["executive", "director", "manager"]
    
    async def can_view_department_tasks(self, employee_id: int, department_id: int) -> bool:
        """Check if employee can view department tasks."""
        employee = self.employee_repo.get_by_id(employee_id)
        if not employee:
            return False
        
        # Can view own department tasks
        if employee.department_id == department_id:
            return True
        
        # Can view managed department tasks
        if department_id in self._get_managed_department_ids(employee_id):
            return True
        
        # Company executives can view all department tasks in their company
        department = self.department_repo.get_by_id(department_id)
        if department and department.company_id == employee.company_id:
            org_level = self._determine_organizational_level(employee)
            return org_level in ["executive", "director"]
        
        return False
    
    async def can_view_employee_tasks(self, employee_id: int, target_employee_id: int) -> bool:
        """Check if employee can view another employee's tasks."""
        employee = self.employee_repo.get_by_id(employee_id)
        target_employee = self.employee_repo.get_by_id(target_employee_id)
        
        if not employee or not target_employee:
            return False
        
        # Can view own tasks
        if employee_id == target_employee_id:
            return True
        
        # Managers can view their direct reports' tasks
        if target_employee_id in self._get_managed_employee_ids(employee_id):
            return True
        
        # Same company management can view subordinate tasks
        if employee.company_id == target_employee.company_id:
            org_level = self._determine_organizational_level(employee)
            target_level = self._determine_organizational_level(target_employee)
            
            level_hierarchy = ["staff", "senior", "manager", "director", "executive"]
            if (org_level in level_hierarchy and target_level in level_hierarchy and 
                level_hierarchy.index(org_level) > level_hierarchy.index(target_level)):
                return True
        
        return False

    # Helper methods for getting managed entities
    def _get_managed_department_ids(self, employee_id: int) -> List[int]:
        """Get list of department IDs managed by employee."""
        managed_departments = self.department_repo.get_departments_by_manager(employee_id)
        return [dept.id for dept in managed_departments]
    
    def _get_managed_employee_ids(self, employee_id: int) -> List[int]:
        """Get list of employee IDs managed by employee."""
        managed_employees = self.employee_repo.get_direct_reports(employee_id)
        return [emp.id for emp in managed_employees]
