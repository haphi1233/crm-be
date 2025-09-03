"""
Organization service for managing organizational hierarchy.
"""
from typing import Optional, List, Dict, Any
from sqlalchemy.orm import Session
from datetime import datetime, date

from app.models.company_model import Company
from app.models.department_model import Department
from app.models.employee_model import Employee
from app.repositories.company_repository import CompanyRepository
from app.repositories.department_repository import DepartmentRepository
from app.repositories.employee_repository import EmployeeRepository
from app.schemas.organization_schema import (
    CompanyCreateRequest, CompanyUpdateRequest, CompanyItemResponse,
    DepartmentCreateRequest, DepartmentUpdateRequest, DepartmentItemResponse,
    EmployeeCreateRequest, EmployeeUpdateRequest, EmployeeItemResponse,
    OrganizationTreeNode, OrganizationStatsResponse
)
from app.helpers.paging import PaginationParams, Page
from app.helpers.exception_handler import NotFoundException, ConflictException, ValidationException


class OrganizationService:
    """Service for managing organizational hierarchy and operations."""
    
    def __init__(self, db: Session):
        self.db = db
        self.company_repo = CompanyRepository(db)
        self.department_repo = DepartmentRepository(db)
        self.employee_repo = EmployeeRepository(db)
    
    # Company Management
    def create_company(self, company_data: CompanyCreateRequest) -> CompanyItemResponse:
        """Create a new company."""
        # Check if company code already exists
        if self.company_repo.code_exists(company_data.code):
            raise ConflictException(f"Company code '{company_data.code}' already exists")
        
        # Create company
        company_dict = company_data.model_dump()
        company = self.company_repo.create(**company_dict)
        
        return CompanyItemResponse.model_validate(company)
    
    def get_company_by_id(self, company_id: int) -> CompanyItemResponse:
        """Get company by ID."""
        company = self.company_repo.get_by_id(company_id)
        if not company:
            raise NotFoundException("Company not found")
        return CompanyItemResponse.model_validate(company)
    
    def update_company(self, company_id: int, company_data: CompanyUpdateRequest) -> CompanyItemResponse:
        """Update company information."""
        company = self.company_repo.get_by_id(company_id)
        if not company:
            raise NotFoundException("Company not found")
        
        update_dict = company_data.model_dump(exclude_unset=True)
        updated_company = self.company_repo.update(company_id, **update_dict)
        
        return CompanyItemResponse.model_validate(updated_company)
    
    def delete_company(self, company_id: int) -> bool:
        """Delete company (soft delete)."""
        company = self.company_repo.get_by_id(company_id)
        if not company:
            raise NotFoundException("Company not found")
        
        # Check if company has departments or employees
        departments = self.department_repo.get_departments_by_company(company_id, PaginationParams())
        if departments.data:
            raise ValidationException("Cannot delete company with existing departments")
        
        return self.company_repo.update(company_id, is_active=False)
    
    def get_companies_paginated(self, params: PaginationParams) -> Page[CompanyItemResponse]:
        """Get paginated list of companies."""
        companies = self.company_repo.get_paginated(
            page=params.page,
            page_size=params.page_size,
            sort_by=params.sort_by,
            order=params.order
        )
        return companies
    
    # Department Management
    def create_department(self, department_data: DepartmentCreateRequest) -> DepartmentItemResponse:
        """Create a new department."""
        # Check if department code exists in company
        if self.department_repo.code_exists(department_data.code, department_data.company_id):
            raise ConflictException(f"Department code '{department_data.code}' already exists in this company")
        
        # Validate company exists
        company = self.company_repo.get_by_id(department_data.company_id)
        if not company:
            raise NotFoundException("Company not found")
        
        # Validate parent department if specified
        if department_data.parent_department_id:
            parent_dept = self.department_repo.get_by_id(department_data.parent_department_id)
            if not parent_dept or parent_dept.company_id != department_data.company_id:
                raise NotFoundException("Parent department not found in the same company")
        
        # Create department
        department_dict = department_data.model_dump()
        department = self.department_repo.create(**department_dict)
        
        # Update department path
        self.department_repo.update_department_path(department.id)
        
        return DepartmentItemResponse.model_validate(department)
    
    def get_department_by_id(self, department_id: int) -> DepartmentItemResponse:
        """Get department by ID."""
        department = self.department_repo.get_by_id(department_id)
        if not department:
            raise NotFoundException("Department not found")
        return DepartmentItemResponse.model_validate(department)
    
    def update_department(self, department_id: int, department_data: DepartmentUpdateRequest) -> DepartmentItemResponse:
        """Update department information."""
        department = self.department_repo.get_by_id(department_id)
        if not department:
            raise NotFoundException("Department not found")
        
        update_dict = department_data.model_dump(exclude_unset=True)
        
        # If parent department is being changed, update path
        if 'parent_department_id' in update_dict:
            if update_dict['parent_department_id']:
                parent_dept = self.department_repo.get_by_id(update_dict['parent_department_id'])
                if not parent_dept or parent_dept.company_id != department.company_id:
                    raise NotFoundException("Parent department not found in the same company")
        
        updated_department = self.department_repo.update(department_id, **update_dict)
        
        # Update department path if hierarchy changed
        if 'parent_department_id' in update_dict:
            self.department_repo.update_department_path(department_id)
        
        return DepartmentItemResponse.model_validate(updated_department)
    
    def delete_department(self, department_id: int) -> bool:
        """Delete department (soft delete)."""
        department = self.department_repo.get_by_id(department_id)
        if not department:
            raise NotFoundException("Department not found")
        
        # Check if department has employees
        employees = self.employee_repo.get_employees_by_department(department_id, PaginationParams())
        if employees.data:
            raise ValidationException("Cannot delete department with existing employees")
        
        # Check if department has subdepartments
        subdepartments = self.department_repo.get_child_departments(department_id)
        if subdepartments:
            raise ValidationException("Cannot delete department with existing subdepartments")
        
        return self.department_repo.update(department_id, is_active=False)
    
    def get_departments_by_company(self, company_id: int, params: PaginationParams) -> Page[DepartmentItemResponse]:
        """Get departments for a company."""
        return self.department_repo.get_departments_by_company(company_id, params)
    
    # Employee Management
    def create_employee(self, employee_data: EmployeeCreateRequest) -> EmployeeItemResponse:
        """Create a new employee."""
        # Check if employee code exists
        if self.employee_repo.employee_code_exists(employee_data.employee_code):
            raise ConflictException(f"Employee code '{employee_data.employee_code}' already exists")
        
        # Check if email exists
        if self.employee_repo.email_exists(employee_data.email):
            raise ConflictException(f"Email '{employee_data.email}' already exists")
        
        # Validate company and department exist
        company = self.company_repo.get_by_id(employee_data.company_id)
        if not company:
            raise NotFoundException("Company not found")
        
        department = self.department_repo.get_by_id(employee_data.department_id)
        if not department or department.company_id != employee_data.company_id:
            raise NotFoundException("Department not found in the specified company")
        
        # Validate manager if specified
        if employee_data.direct_manager_id:
            manager = self.employee_repo.get_by_id(employee_data.direct_manager_id)
            if not manager or manager.company_id != employee_data.company_id:
                raise NotFoundException("Manager not found in the same company")
        
        # Generate full name
        employee_dict = employee_data.model_dump()
        employee_dict['full_name'] = f"{employee_data.first_name} {employee_data.last_name}".strip()
        
        employee = self.employee_repo.create(**employee_dict)
        
        return EmployeeItemResponse.model_validate(employee)
    
    def get_employee_by_id(self, employee_id: int) -> EmployeeItemResponse:
        """Get employee by ID."""
        employee = self.employee_repo.get_by_id(employee_id)
        if not employee:
            raise NotFoundException("Employee not found")
        return EmployeeItemResponse.model_validate(employee)
    
    def update_employee(self, employee_id: int, employee_data: EmployeeUpdateRequest) -> EmployeeItemResponse:
        """Update employee information."""
        employee = self.employee_repo.get_by_id(employee_id)
        if not employee:
            raise NotFoundException("Employee not found")
        
        update_dict = employee_data.model_dump(exclude_unset=True)
        
        # Check email uniqueness if changing
        if 'email' in update_dict and update_dict['email'] != employee.email:
            if self.employee_repo.email_exists(update_dict['email'], employee_id):
                raise ConflictException(f"Email '{update_dict['email']}' already exists")
        
        # Update full name if first or last name changed
        if 'first_name' in update_dict or 'last_name' in update_dict:
            first_name = update_dict.get('first_name', employee.first_name)
            last_name = update_dict.get('last_name', employee.last_name)
            update_dict['full_name'] = f"{first_name} {last_name}".strip()
        
        # Validate department if changing
        if 'department_id' in update_dict:
            department = self.department_repo.get_by_id(update_dict['department_id'])
            if not department or department.company_id != employee.company_id:
                raise NotFoundException("Department not found in the same company")
        
        # Validate manager if changing
        if 'direct_manager_id' in update_dict and update_dict['direct_manager_id']:
            manager = self.employee_repo.get_by_id(update_dict['direct_manager_id'])
            if not manager or manager.company_id != employee.company_id:
                raise NotFoundException("Manager not found in the same company")
        
        updated_employee = self.employee_repo.update(employee_id, **update_dict)
        
        return EmployeeItemResponse.model_validate(updated_employee)
    
    def delete_employee(self, employee_id: int) -> bool:
        """Delete employee (soft delete)."""
        employee = self.employee_repo.get_by_id(employee_id)
        if not employee:
            raise NotFoundException("Employee not found")
        
        # Check if employee has direct reports
        direct_reports = self.employee_repo.get_employees_by_manager(employee_id)
        if direct_reports:
            raise ValidationException("Cannot delete employee with direct reports. Reassign reports first.")
        
        # Set termination date and deactivate
        return self.employee_repo.update(employee_id, 
                                       is_active=False, 
                                       termination_date=date.today())
    
    def get_employees_by_company(self, company_id: int, params: PaginationParams) -> Page[EmployeeItemResponse]:
        """Get employees for a company."""
        return self.employee_repo.get_employees_by_company(company_id, params)
    
    def get_employees_by_department(self, department_id: int, params: PaginationParams) -> Page[EmployeeItemResponse]:
        """Get employees for a department."""
        return self.employee_repo.get_employees_by_department(department_id, params)
    
    # Organizational Hierarchy Methods
    def get_organization_tree(self, company_id: int) -> List[OrganizationTreeNode]:
        """Get complete organizational tree for a company."""
        company = self.company_repo.get_by_id(company_id)
        if not company:
            raise NotFoundException("Company not found")
        
        # Build department hierarchy
        dept_hierarchy = self.department_repo.get_department_hierarchy(company_id)
        
        def build_tree_node(dept_data: Dict[str, Any], level: int = 1) -> OrganizationTreeNode:
            # Get employees for this department
            employees = self.employee_repo.get_employees_by_department(dept_data['id'], PaginationParams(page_size=1000))
            
            employee_nodes = []
            for emp in employees.data:
                employee_nodes.append(OrganizationTreeNode(
                    id=emp.id,
                    name=emp.full_name,
                    type="employee",
                    level=level + 1,
                    parent_id=dept_data['id'],
                    metadata={
                        "position": emp.position,
                        "employee_code": emp.employee_code,
                        "is_manager": emp.is_manager,
                        "email": emp.email
                    }
                ))
            
            # Build child department nodes
            child_nodes = [build_tree_node(child, level + 1) for child in dept_data['children']]
            
            return OrganizationTreeNode(
                id=dept_data['id'],
                name=dept_data['name'],
                type="department",
                level=level,
                parent_id=company_id,
                children=employee_nodes + child_nodes,
                employee_count=dept_data['employee_count'],
                department_count=len(dept_data['children']),
                metadata={
                    "code": dept_data['code'],
                    "function_type": dept_data['function_type'],
                    "manager_id": dept_data['manager_id']
                }
            )
        
        # Create company root node
        dept_nodes = [build_tree_node(dept) for dept in dept_hierarchy]
        total_employees = sum(node.employee_count or 0 for node in dept_nodes)
        
        company_node = OrganizationTreeNode(
            id=company_id,
            name=company.name,
            type="company",
            level=0,
            parent_id=None,
            children=dept_nodes,
            employee_count=total_employees,
            department_count=len(dept_nodes),
            metadata={
                "code": company.code,
                "industry": company.industry,
                "market_segment": company.market_segment
            }
        )
        
        return [company_node]
    
    def get_organization_statistics(self, company_id: Optional[int] = None) -> OrganizationStatsResponse:
        """Get comprehensive organizational statistics."""
        if company_id:
            # Company-specific stats
            company_stats = self.company_repo.get_company_statistics(company_id)
            employee_stats = self.employee_repo.get_employee_statistics(company_id=company_id)
            
            return OrganizationStatsResponse(
                total_companies=1,
                total_departments=company_stats["statistics"]["total_departments"],
                total_employees=company_stats["statistics"]["total_employees"],
                active_employees=company_stats["statistics"]["active_employees"],
                departments_by_function=company_stats["department_functions"],
                employees_by_level=employee_stats["job_level_distribution"],
                average_department_size=employee_stats["total_employees"] / max(company_stats["statistics"]["total_departments"], 1),
                management_layers=self._calculate_management_layers(company_id)
            )
        else:
            # Global stats across all companies
            total_companies = self.company_repo.count(filters={'is_active': True})
            total_departments = self.department_repo.count(filters={'is_active': True})
            total_employees = self.employee_repo.count(filters={'is_active': True})
            active_employees = self.employee_repo.count(filters={'is_active': True, 'termination_date': None})
            
            # Aggregate department functions
            all_depts = self.department_repo.find(filters={'is_active': True})
            dept_functions = {}
            for dept in all_depts:
                if dept.function_type:
                    dept_functions[dept.function_type] = dept_functions.get(dept.function_type, 0) + 1
            
            # Aggregate employee levels
            all_employees = self.employee_repo.find(filters={'is_active': True})
            emp_levels = {}
            for emp in all_employees:
                if emp.job_level:
                    emp_levels[emp.job_level] = emp_levels.get(emp.job_level, 0) + 1
            
            return OrganizationStatsResponse(
                total_companies=total_companies,
                total_departments=total_departments,
                total_employees=total_employees,
                active_employees=active_employees,
                departments_by_function=dept_functions,
                employees_by_level=emp_levels,
                average_department_size=total_employees / max(total_departments, 1),
                management_layers=5  # Average estimate
            )
    
    def _calculate_management_layers(self, company_id: int) -> int:
        """Calculate the number of management layers in a company."""
        employees = self.employee_repo.get_employees_by_company(company_id, PaginationParams(page_size=10000))
        
        max_level = 0
        for emp in employees.data:
            level = 0
            current_manager_id = emp.direct_manager_id
            visited = set()
            
            while current_manager_id and current_manager_id not in visited:
                visited.add(current_manager_id)
                manager = self.employee_repo.get_by_id(current_manager_id)
                if manager:
                    level += 1
                    current_manager_id = manager.direct_manager_id
                else:
                    break
            
            max_level = max(max_level, level)
        
        return max_level
    
    def search_organization(self, company_id: int, search_term: str, params: PaginationParams) -> Dict[str, Any]:
        """Search across the organization (departments and employees)."""
        departments = self.department_repo.search_departments(company_id, search_term, params)
        employees = self.employee_repo.search_employees(search_term, company_id, params)
        
        return {
            "departments": departments,
            "employees": employees,
            "search_term": search_term
        }
