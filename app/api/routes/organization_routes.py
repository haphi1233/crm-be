"""
Organizational hierarchy management API routes.
"""
from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Depends, Query

from app.controllers.organization_controller import OrganizationController
from app.core.auth_utils import get_current_user
from app.core.authorization import require_admin_or_higher, require_super_admin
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
from app.core.dependencies import get_db
from sqlalchemy.orm import Session


router = APIRouter(prefix="/organization", tags=["Organization Management"])


def get_organization_controller(db: Session = Depends(get_db)) -> OrganizationController:
    """Dependency to get organization controller instance."""
    organization_service = OrganizationService(db)
    return OrganizationController(organization_service)


# Company Management Routes
@router.post("/companies", response_model=DataResponse[CompanyItemResponse])
async def create_company(
    company_data: CompanyCreateRequest,
    current_user: User = Depends(require_super_admin),
    controller: OrganizationController = Depends(get_organization_controller)
):
    """
    Create a new company.
    Requires SUPER_ADMIN role.
    """
    return controller.create_company(company_data, current_user)


@router.get("/companies", response_model=Page[CompanyItemResponse])
async def list_companies(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    sort_by: str = Query("name"),
    order: str = Query("asc"),
    current_user: User = Depends(require_admin_or_higher),
    controller: OrganizationController = Depends(get_organization_controller)
):
    """
    Get paginated list of companies.
    Requires ADMIN role or higher.
    """
    params = PaginationParams(
        page=page,
        page_size=page_size,
        sort_by=sort_by,
        order=order
    )
    return controller.list_companies(params, current_user)


@router.get("/companies/{company_id}", response_model=DataResponse[CompanyItemResponse])
async def get_company(
    company_id: int,
    current_user: User = Depends(require_admin_or_higher),
    controller: OrganizationController = Depends(get_organization_controller)
):
    """
    Get company by ID.
    Requires ADMIN role or higher.
    """
    return controller.get_company_by_id(company_id, current_user)


@router.put("/companies/{company_id}", response_model=DataResponse[CompanyItemResponse])
async def update_company(
    company_id: int,
    company_data: CompanyUpdateRequest,
    current_user: User = Depends(require_super_admin),
    controller: OrganizationController = Depends(get_organization_controller)
):
    """
    Update company information.
    Requires SUPER_ADMIN role.
    """
    return controller.update_company(company_id, company_data, current_user)


@router.delete("/companies/{company_id}", response_model=DataResponse[dict])
async def delete_company(
    company_id: int,
    current_user: User = Depends(require_super_admin),
    controller: OrganizationController = Depends(get_organization_controller)
):
    """
    Delete company.
    Requires SUPER_ADMIN role.
    """
    return controller.delete_company(company_id, current_user)


# Department Management Routes
@router.post("/departments", response_model=DataResponse[DepartmentItemResponse])
async def create_department(
    department_data: DepartmentCreateRequest,
    current_user: User = Depends(require_admin_or_higher),
    controller: OrganizationController = Depends(get_organization_controller)
):
    """
    Create a new department.
    Requires ADMIN role or higher.
    """
    return controller.create_department(department_data, current_user)


@router.get("/companies/{company_id}/departments", response_model=Page[DepartmentItemResponse])
async def list_departments(
    company_id: int,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    sort_by: str = Query("name"),
    order: str = Query("asc"),
    current_user: User = Depends(require_admin_or_higher),
    controller: OrganizationController = Depends(get_organization_controller)
):
    """
    Get departments for a company.
    Requires ADMIN role or higher.
    """
    params = PaginationParams(
        page=page,
        page_size=page_size,
        sort_by=sort_by,
        order=order
    )
    return controller.list_departments_by_company(company_id, params, current_user)


@router.get("/departments/{department_id}", response_model=DataResponse[DepartmentItemResponse])
async def get_department(
    department_id: int,
    current_user: User = Depends(require_admin_or_higher),
    controller: OrganizationController = Depends(get_organization_controller)
):
    """
    Get department by ID.
    Requires ADMIN role or higher.
    """
    return controller.get_department_by_id(department_id, current_user)


@router.put("/departments/{department_id}", response_model=DataResponse[DepartmentItemResponse])
async def update_department(
    department_id: int,
    department_data: DepartmentUpdateRequest,
    current_user: User = Depends(require_admin_or_higher),
    controller: OrganizationController = Depends(get_organization_controller)
):
    """
    Update department information.
    Requires ADMIN role or higher.
    """
    return controller.update_department(department_id, department_data, current_user)


@router.delete("/departments/{department_id}", response_model=DataResponse[dict])
async def delete_department(
    department_id: int,
    current_user: User = Depends(require_admin_or_higher),
    controller: OrganizationController = Depends(get_organization_controller)
):
    """
    Delete department.
    Requires ADMIN role or higher.
    """
    return controller.delete_department(department_id, current_user)


# Employee Management Routes
@router.post("/employees", response_model=DataResponse[EmployeeItemResponse])
async def create_employee(
    employee_data: EmployeeCreateRequest,
    current_user: User = Depends(require_admin_or_higher),
    controller: OrganizationController = Depends(get_organization_controller)
):
    """
    Create a new employee.
    Requires ADMIN role or higher.
    """
    return controller.create_employee(employee_data, current_user)


@router.get("/companies/{company_id}/employees", response_model=Page[EmployeeItemResponse])
async def list_employees_by_company(
    company_id: int,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    sort_by: str = Query("full_name"),
    order: str = Query("asc"),
    current_user: User = Depends(require_admin_or_higher),
    controller: OrganizationController = Depends(get_organization_controller)
):
    """
    Get employees for a company.
    Requires ADMIN role or higher.
    """
    params = PaginationParams(
        page=page,
        page_size=page_size,
        sort_by=sort_by,
        order=order
    )
    return controller.list_employees_by_company(company_id, params, current_user)


@router.get("/departments/{department_id}/employees", response_model=Page[EmployeeItemResponse])
async def list_employees_by_department(
    department_id: int,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    sort_by: str = Query("full_name"),
    order: str = Query("asc"),
    current_user: User = Depends(require_admin_or_higher),
    controller: OrganizationController = Depends(get_organization_controller)
):
    """
    Get employees for a department.
    Requires ADMIN role or higher.
    """
    params = PaginationParams(
        page=page,
        page_size=page_size,
        sort_by=sort_by,
        order=order
    )
    return controller.list_employees_by_department(department_id, params, current_user)


@router.get("/employees/{employee_id}", response_model=DataResponse[EmployeeItemResponse])
async def get_employee(
    employee_id: int,
    current_user: User = Depends(require_admin_or_higher),
    controller: OrganizationController = Depends(get_organization_controller)
):
    """
    Get employee by ID.
    Requires ADMIN role or higher.
    """
    return controller.get_employee_by_id(employee_id, current_user)


@router.put("/employees/{employee_id}", response_model=DataResponse[EmployeeItemResponse])
async def update_employee(
    employee_id: int,
    employee_data: EmployeeUpdateRequest,
    current_user: User = Depends(require_admin_or_higher),
    controller: OrganizationController = Depends(get_organization_controller)
):
    """
    Update employee information.
    Requires ADMIN role or higher.
    """
    return controller.update_employee(employee_id, employee_data, current_user)


@router.delete("/employees/{employee_id}", response_model=DataResponse[dict])
async def delete_employee(
    employee_id: int,
    current_user: User = Depends(require_admin_or_higher),
    controller: OrganizationController = Depends(get_organization_controller)
):
    """
    Delete employee.
    Requires ADMIN role or higher.
    """
    return controller.delete_employee(employee_id, current_user)


# Organizational Hierarchy Routes
@router.get("/companies/{company_id}/tree", response_model=DataResponse[List[OrganizationTreeNode]])
async def get_organization_tree(
    company_id: int,
    current_user: User = Depends(require_admin_or_higher),
    controller: OrganizationController = Depends(get_organization_controller)
):
    """
    Get complete organizational tree for a company.
    Requires ADMIN role or higher.
    """
    return controller.get_organization_tree(company_id, current_user)


@router.get("/statistics", response_model=DataResponse[OrganizationStatsResponse])
async def get_organization_statistics(
    company_id: Optional[int] = Query(None),
    current_user: User = Depends(require_admin_or_higher),
    controller: OrganizationController = Depends(get_organization_controller)
):
    """
    Get organizational statistics.
    Requires ADMIN role or higher.
    """
    return controller.get_organization_statistics(company_id, current_user)


@router.get("/companies/{company_id}/search", response_model=DataResponse[Dict[str, Any]])
async def search_organization(
    company_id: int,
    search_term: str = Query(..., min_length=2),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(require_admin_or_higher),
    controller: OrganizationController = Depends(get_organization_controller)
):
    """
    Search across the organization.
    Requires ADMIN role or higher.
    """
    params = PaginationParams(
        page=page,
        page_size=page_size,
        sort_by="name",
        order="asc"
    )
    return controller.search_organization(company_id, search_term, params, current_user)


# Beverage Industry Specific Routes
@router.get("/beverage/companies", response_model=DataResponse[List[CompanyItemResponse]])
async def get_beverage_companies(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    sort_by: str = Query("name"),
    order: str = Query("asc"),
    current_user: User = Depends(require_admin_or_higher),
    controller: OrganizationController = Depends(get_organization_controller)
):
    """
    Get companies in beverage industry.
    Requires ADMIN role or higher.
    """
    params = PaginationParams(
        page=page,
        page_size=page_size,
        sort_by=sort_by,
        order=order
    )
    return controller.get_beverage_companies(params, current_user)


@router.get("/companies/{company_id}/sales-territories", response_model=DataResponse[List[Dict[str, Any]]])
async def get_sales_territories(
    company_id: int,
    current_user: User = Depends(require_admin_or_higher),
    controller: OrganizationController = Depends(get_organization_controller)
):
    """
    Get sales territories for a beverage company.
    Requires ADMIN role or higher.
    """
    return controller.get_sales_territories(company_id, current_user)


@router.get("/companies/{company_id}/market-coverage", response_model=DataResponse[Dict[str, Any]])
async def get_market_coverage(
    company_id: int,
    current_user: User = Depends(require_admin_or_higher),
    controller: OrganizationController = Depends(get_organization_controller)
):
    """
    Get market coverage analysis for beverage company.
    Requires ADMIN role or higher.
    """
    return controller.get_market_coverage(company_id, current_user)
