"""
Organization controller for managing organizational hierarchy.
"""
from typing import List, Dict, Any, Optional
from fastapi import Depends, Query

from app.common.base_controller import BaseController
from app.common.base_schema import DataResponse
from app.helpers.paging import PaginationParams, Page
from app.models.user_model import User
from app.schemas.organization_schema import (
    CompanyCreateRequest, CompanyUpdateRequest, CompanyItemResponse,
    DepartmentCreateRequest, DepartmentUpdateRequest, DepartmentItemResponse,
    EmployeeCreateRequest, EmployeeUpdateRequest, EmployeeItemResponse,
    OrganizationTreeNode, OrganizationStatsResponse
)
from app.services.organization_service import OrganizationService
from app.core.authorization import PermissionChecker, AuthorizationError
from app.common.enums.permissions import Permission


class OrganizationController(BaseController):
    """Controller for organizational hierarchy management."""

    def __init__(self, organization_service: OrganizationService):
        self.organization_service = organization_service
    
    # Company Management
    def create_company(self, company_data: CompanyCreateRequest, current_user: User) -> DataResponse[CompanyItemResponse]:
        """Create a new company."""
        if not PermissionChecker.has_permission(current_user, Permission.SYSTEM_CONFIG):
            raise AuthorizationError("Insufficient permissions to create companies")
        
        new_company = self.organization_service.create_company(company_data)
        return self.success_response(
            data=new_company,
            message="Company created successfully"
        )
    
    def get_company_by_id(self, company_id: int, current_user: User) -> DataResponse[CompanyItemResponse]:
        """Get company by ID."""
        if not PermissionChecker.has_permission(current_user, Permission.VIEW_ADMIN_PANEL):
            raise AuthorizationError("Insufficient permissions to view company details")
        
        company = self.organization_service.get_company_by_id(company_id)
        return self.success_response(data=company)
    
    def update_company(self, company_id: int, company_data: CompanyUpdateRequest, current_user: User) -> DataResponse[CompanyItemResponse]:
        """Update company information."""
        if not PermissionChecker.has_permission(current_user, Permission.SYSTEM_CONFIG):
            raise AuthorizationError("Insufficient permissions to update companies")
        
        updated_company = self.organization_service.update_company(company_id, company_data)
        return self.success_response(
            data=updated_company,
            message="Company updated successfully"
        )
    
    def delete_company(self, company_id: int, current_user: User) -> DataResponse[dict]:
        """Delete company."""
        if not PermissionChecker.has_permission(current_user, Permission.SYSTEM_CONFIG):
            raise AuthorizationError("Insufficient permissions to delete companies")
        
        success = self.organization_service.delete_company(company_id)
        return self.success_response(
            data={"deleted": success},
            message="Company deleted successfully"
        )
    
    def list_companies(self, params: PaginationParams, current_user: User) -> Page[CompanyItemResponse]:
        """Get paginated list of companies."""
        if not PermissionChecker.has_permission(current_user, Permission.VIEW_ADMIN_PANEL):
            raise AuthorizationError("Insufficient permissions to list companies")
        
        return self.organization_service.get_companies_paginated(params)
    
    # Department Management
    def create_department(self, department_data: DepartmentCreateRequest, current_user: User) -> DataResponse[DepartmentItemResponse]:
        """Create a new department."""
        if not PermissionChecker.has_permission(current_user, Permission.MANAGE_USERS):
            raise AuthorizationError("Insufficient permissions to create departments")
        
        new_department = self.organization_service.create_department(department_data)
        return self.success_response(
            data=new_department,
            message="Department created successfully"
        )
    
    def get_department_by_id(self, department_id: int, current_user: User) -> DataResponse[DepartmentItemResponse]:
        """Get department by ID."""
        if not PermissionChecker.has_permission(current_user, Permission.READ_USER):
            raise AuthorizationError("Insufficient permissions to view department details")
        
        department = self.organization_service.get_department_by_id(department_id)
        return self.success_response(data=department)
    
    def update_department(self, department_id: int, department_data: DepartmentUpdateRequest, current_user: User) -> DataResponse[DepartmentItemResponse]:
        """Update department information."""
        if not PermissionChecker.has_permission(current_user, Permission.MANAGE_USERS):
            raise AuthorizationError("Insufficient permissions to update departments")
        
        updated_department = self.organization_service.update_department(department_id, department_data)
        return self.success_response(
            data=updated_department,
            message="Department updated successfully"
        )
    
    def delete_department(self, department_id: int, current_user: User) -> DataResponse[dict]:
        """Delete department."""
        if not PermissionChecker.has_permission(current_user, Permission.MANAGE_USERS):
            raise AuthorizationError("Insufficient permissions to delete departments")
        
        success = self.organization_service.delete_department(department_id)
        return self.success_response(
            data={"deleted": success},
            message="Department deleted successfully"
        )
    
    def list_departments_by_company(self, company_id: int, params: PaginationParams, current_user: User) -> Page[DepartmentItemResponse]:
        """Get departments for a company."""
        if not PermissionChecker.has_permission(current_user, Permission.READ_USER):
            raise AuthorizationError("Insufficient permissions to list departments")
        
        return self.organization_service.get_departments_by_company(company_id, params)
    
    # Employee Management
    def create_employee(self, employee_data: EmployeeCreateRequest, current_user: User) -> DataResponse[EmployeeItemResponse]:
        """Create a new employee."""
        if not PermissionChecker.has_permission(current_user, Permission.CREATE_USER):
            raise AuthorizationError("Insufficient permissions to create employees")
        
        new_employee = self.organization_service.create_employee(employee_data)
        return self.success_response(
            data=new_employee,
            message="Employee created successfully"
        )
    
    def get_employee_by_id(self, employee_id: int, current_user: User) -> DataResponse[EmployeeItemResponse]:
        """Get employee by ID."""
        if not PermissionChecker.has_permission(current_user, Permission.READ_USER):
            raise AuthorizationError("Insufficient permissions to view employee details")
        
        employee = self.organization_service.get_employee_by_id(employee_id)
        return self.success_response(data=employee)
    
    def update_employee(self, employee_id: int, employee_data: EmployeeUpdateRequest, current_user: User) -> DataResponse[EmployeeItemResponse]:
        """Update employee information."""
        if not PermissionChecker.has_permission(current_user, Permission.UPDATE_USER):
            raise AuthorizationError("Insufficient permissions to update employees")
        
        updated_employee = self.organization_service.update_employee(employee_id, employee_data)
        return self.success_response(
            data=updated_employee,
            message="Employee updated successfully"
        )
    
    def delete_employee(self, employee_id: int, current_user: User) -> DataResponse[dict]:
        """Delete employee."""
        if not PermissionChecker.has_permission(current_user, Permission.DELETE_USER):
            raise AuthorizationError("Insufficient permissions to delete employees")
        
        success = self.organization_service.delete_employee(employee_id)
        return self.success_response(
            data={"deleted": success},
            message="Employee deleted successfully"
        )
    
    def list_employees_by_company(self, company_id: int, params: PaginationParams, current_user: User) -> Page[EmployeeItemResponse]:
        """Get employees for a company."""
        if not PermissionChecker.has_permission(current_user, Permission.READ_USER):
            raise AuthorizationError("Insufficient permissions to list employees")
        
        return self.organization_service.get_employees_by_company(company_id, params)
    
    def list_employees_by_department(self, department_id: int, params: PaginationParams, current_user: User) -> Page[EmployeeItemResponse]:
        """Get employees for a department."""
        if not PermissionChecker.has_permission(current_user, Permission.READ_USER):
            raise AuthorizationError("Insufficient permissions to list employees")
        
        return self.organization_service.get_employees_by_department(department_id, params)
    
    # Organizational Hierarchy
    def get_organization_tree(self, company_id: int, current_user: User) -> DataResponse[List[OrganizationTreeNode]]:
        """Get complete organizational tree for a company."""
        if not PermissionChecker.has_permission(current_user, Permission.VIEW_ADMIN_PANEL):
            raise AuthorizationError("Insufficient permissions to view organizational tree")
        
        tree = self.organization_service.get_organization_tree(company_id)
        return self.success_response(
            data=tree,
            message="Organizational tree retrieved successfully"
        )
    
    def get_organization_statistics(self, company_id: Optional[int], current_user: User) -> DataResponse[OrganizationStatsResponse]:
        """Get organizational statistics."""
        if not PermissionChecker.has_permission(current_user, Permission.VIEW_ADMIN_PANEL):
            raise AuthorizationError("Insufficient permissions to view organizational statistics")
        
        stats = self.organization_service.get_organization_statistics(company_id)
        return self.success_response(
            data=stats,
            message="Organizational statistics retrieved successfully"
        )
    
    def search_organization(self, company_id: int, search_term: str, params: PaginationParams, current_user: User) -> DataResponse[Dict[str, Any]]:
        """Search across the organization."""
        if not PermissionChecker.has_permission(current_user, Permission.READ_USER):
            raise AuthorizationError("Insufficient permissions to search organization")
        
        results = self.organization_service.search_organization(company_id, search_term, params)
        return self.success_response(
            data=results,
            message="Search completed successfully"
        )
    
    # Beverage Industry Specific Methods
    def get_beverage_companies(self, params: PaginationParams, current_user: User) -> DataResponse[List[CompanyItemResponse]]:
        """Get companies in beverage industry."""
        if not PermissionChecker.has_permission(current_user, Permission.VIEW_ADMIN_PANEL):
            raise AuthorizationError("Insufficient permissions to view beverage companies")
        
        # This would use a specialized method to filter beverage companies
        companies = self.organization_service.get_companies_paginated(params)
        # Filter for beverage industry (implement in service layer)
        
        return self.success_response(
            data=companies.data,
            message="Beverage companies retrieved successfully"
        )
    
    def get_sales_territories(self, company_id: int, current_user: User) -> DataResponse[List[Dict[str, Any]]]:
        """Get sales territories for a beverage company."""
        if not PermissionChecker.has_permission(current_user, Permission.READ_USER):
            raise AuthorizationError("Insufficient permissions to view sales territories")
        
        # This would implement territory-specific logic
        # For now, return departments with sales function
        departments = self.organization_service.get_departments_by_company(company_id, PaginationParams(page_size=1000))
        sales_departments = [dept for dept in departments.data if dept.function_type and 'sales' in dept.function_type.lower()]
        
        territories = []
        for dept in sales_departments:
            employees = self.organization_service.get_employees_by_department(dept.id, PaginationParams(page_size=1000))
            territories.append({
                "department_id": dept.id,
                "department_name": dept.name,
                "territory_type": dept.function_type,
                "employee_count": len(employees.data),
                "manager_id": dept.manager_employee_id,
                "location": dept.location
            })
        
        return self.success_response(
            data=territories,
            message="Sales territories retrieved successfully"
        )
    
    def get_market_coverage(self, company_id: int, current_user: User) -> DataResponse[Dict[str, Any]]:
        """Get market coverage analysis for beverage company."""
        if not PermissionChecker.has_permission(current_user, Permission.VIEW_ADMIN_PANEL):
            raise AuthorizationError("Insufficient permissions to view market coverage")
        
        # Get all sales employees
        employees = self.organization_service.get_employees_by_company(company_id, PaginationParams(page_size=10000))
        sales_employees = [emp for emp in employees.data if 'sales' in emp.position.lower()]
        
        # Analyze territories and coverage
        territories = set()
        product_expertise = set()
        for emp in sales_employees:
            if emp.sales_territory:
                territories.add(emp.sales_territory)
            if emp.product_expertise:
                product_expertise.add(emp.product_expertise)
        
        coverage_analysis = {
            "total_sales_staff": len(sales_employees),
            "territories_covered": len(territories),
            "product_expertise_areas": len(product_expertise),
            "territory_list": list(territories),
            "coverage_density": len(sales_employees) / max(len(territories), 1),
            "specialization_ratio": len(product_expertise) / max(len(sales_employees), 1)
        }
        
        return self.success_response(
            data=coverage_analysis,
            message="Market coverage analysis completed"
        )
