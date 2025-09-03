"""
Schemas for organizational hierarchy management.
"""
from typing import List, Optional, Dict, Any
from datetime import datetime, date
from decimal import Decimal
from pydantic import BaseModel, Field, field_validator
from pydantic_core import ValidationError


# Company Schemas
class CompanyCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    code: str = Field(..., min_length=1, max_length=50)
    description: Optional[str] = None
    industry: Optional[str] = None
    address: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    website: Optional[str] = None
    tax_code: Optional[str] = None
    registration_number: Optional[str] = None
    established_date: Optional[datetime] = None
    legal_form: Optional[str] = None
    capital: Optional[str] = None
    market_segment: Optional[str] = None
    target_market: Optional[str] = None
    distribution_channels: Optional[str] = None
    
    @field_validator('email')
    @classmethod
    def validate_email(cls, v):
        if v and '@' not in v:
            raise ValueError('Invalid email format')
        return v


class CompanyUpdateRequest(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    industry: Optional[str] = None
    address: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    website: Optional[str] = None
    tax_code: Optional[str] = None
    registration_number: Optional[str] = None
    established_date: Optional[datetime] = None
    legal_form: Optional[str] = None
    capital: Optional[str] = None
    market_segment: Optional[str] = None
    target_market: Optional[str] = None
    distribution_channels: Optional[str] = None
    is_active: Optional[bool] = None


class CompanyItemResponse(BaseModel):
    id: int
    name: str
    code: str
    description: Optional[str]
    industry: Optional[str]
    address: Optional[str]
    phone: Optional[str]
    email: Optional[str]
    website: Optional[str]
    tax_code: Optional[str]
    registration_number: Optional[str]
    established_date: Optional[datetime]
    legal_form: Optional[str]
    capital: Optional[str]
    market_segment: Optional[str]
    target_market: Optional[str]
    distribution_channels: Optional[str]
    is_active: bool
    is_parent_company: bool
    parent_company_id: Optional[int]
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


# Department Schemas
class DepartmentCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    code: str = Field(..., min_length=1, max_length=50)
    description: Optional[str] = None
    company_id: int
    parent_department_id: Optional[int] = None
    manager_employee_id: Optional[int] = None
    cost_center: Optional[str] = None
    budget: Optional[Decimal] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    location: Optional[str] = None
    function_type: Optional[str] = None
    responsibilities: Optional[str] = None
    kpi_targets: Optional[str] = None


class DepartmentUpdateRequest(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    parent_department_id: Optional[int] = None
    manager_employee_id: Optional[int] = None
    cost_center: Optional[str] = None
    budget: Optional[Decimal] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    location: Optional[str] = None
    function_type: Optional[str] = None
    responsibilities: Optional[str] = None
    kpi_targets: Optional[str] = None
    is_active: Optional[bool] = None


class DepartmentItemResponse(BaseModel):
    id: int
    name: str
    code: str
    description: Optional[str]
    company_id: int
    parent_department_id: Optional[int]
    level: int
    department_path: Optional[str]
    manager_employee_id: Optional[int]
    cost_center: Optional[str]
    budget: Optional[Decimal]
    phone: Optional[str]
    email: Optional[str]
    location: Optional[str]
    function_type: Optional[str]
    responsibilities: Optional[str]
    kpi_targets: Optional[str]
    is_active: bool
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


# Employee Schemas
class EmployeeCreateRequest(BaseModel):
    employee_code: str = Field(..., min_length=1, max_length=50)
    first_name: str = Field(..., min_length=1, max_length=100)
    last_name: str = Field(..., min_length=1, max_length=100)
    full_name: Optional[str] = None  # Will be auto-generated
    email: str = Field(..., pattern=r'^[^@]+@[^@]+\.[^@]+$')
    phone: Optional[str] = None
    company_id: int
    department_id: int
    user_id: Optional[int] = None
    position: str = Field(..., min_length=1, max_length=255)
    job_level: Optional[str] = None
    employment_type: Optional[str] = None
    direct_manager_id: Optional[int] = None
    hire_date: date
    probation_end_date: Optional[date] = None
    contract_end_date: Optional[date] = None
    salary: Optional[Decimal] = None
    salary_currency: str = "VND"
    date_of_birth: Optional[date] = None
    gender: Optional[str] = None
    nationality: Optional[str] = None
    address: Optional[str] = None
    emergency_contact_name: Optional[str] = None
    emergency_contact_phone: Optional[str] = None
    skills: Optional[str] = None
    certifications: Optional[str] = None
    sales_territory: Optional[str] = None
    product_expertise: Optional[str] = None
    customer_portfolio: Optional[str] = None
    performance_metrics: Optional[str] = None
    
    @field_validator('full_name', mode='before')
    @classmethod
    def generate_full_name(cls, v, info):
        if info.data:
            first_name = info.data.get('first_name', '')
            last_name = info.data.get('last_name', '')
            return f"{first_name} {last_name}".strip()
        return v


class EmployeeUpdateRequest(BaseModel):
    first_name: Optional[str] = Field(None, min_length=1, max_length=100)
    last_name: Optional[str] = Field(None, min_length=1, max_length=100)
    email: Optional[str] = None
    phone: Optional[str] = None
    department_id: Optional[int] = None
    position: Optional[str] = None
    job_level: Optional[str] = None
    employment_type: Optional[str] = None
    direct_manager_id: Optional[int] = None
    probation_end_date: Optional[date] = None
    contract_end_date: Optional[date] = None
    termination_date: Optional[date] = None
    salary: Optional[Decimal] = None
    salary_currency: Optional[str] = None
    date_of_birth: Optional[date] = None
    gender: Optional[str] = None
    nationality: Optional[str] = None
    id_number: Optional[str] = None
    address: Optional[str] = None
    emergency_contact: Optional[str] = None
    work_location: Optional[str] = None
    work_schedule: Optional[str] = None
    skills: Optional[str] = None
    certifications: Optional[str] = None
    is_active: Optional[bool] = None
    is_manager: Optional[bool] = None
    sales_territory: Optional[str] = None
    product_expertise: Optional[str] = None
    customer_portfolio: Optional[str] = None
    performance_metrics: Optional[str] = None


class EmployeeItemResponse(BaseModel):
    id: int
    employee_code: str
    first_name: str
    last_name: str
    full_name: str
    email: str
    phone: Optional[str]
    company_id: int
    department_id: int
    user_id: Optional[int]
    position: str
    job_level: Optional[str]
    employment_type: Optional[str]
    direct_manager_id: Optional[int]
    hire_date: date
    probation_end_date: Optional[date]
    contract_end_date: Optional[date]
    termination_date: Optional[date]
    salary: Optional[Decimal]
    salary_currency: str
    date_of_birth: Optional[date]
    gender: Optional[str]
    nationality: Optional[str]
    id_number: Optional[str]
    address: Optional[str]
    emergency_contact: Optional[str]
    work_location: Optional[str]
    work_schedule: Optional[str]
    skills: Optional[str]
    certifications: Optional[str]
    is_active: bool
    is_manager: bool
    sales_territory: Optional[str]
    product_expertise: Optional[str]
    customer_portfolio: Optional[str]
    performance_metrics: Optional[str]
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


# Organizational Hierarchy Schemas
class OrganizationTreeNode(BaseModel):
    """Represents a node in organizational tree structure."""
    id: int
    name: str
    type: str  # "company", "department", "employee"
    level: int
    parent_id: Optional[int]
    children: List["OrganizationTreeNode"] = []
    employee_count: Optional[int] = None
    department_count: Optional[int] = None
    metadata: Dict[str, Any] = {}


class OrganizationStatsResponse(BaseModel):
    """Organizational statistics response."""
    total_companies: int
    total_departments: int
    total_employees: int
    active_employees: int
    departments_by_function: Dict[str, int]
    employees_by_level: Dict[str, int]
    average_department_size: float
    management_layers: int


# Update forward references
OrganizationTreeNode.model_rebuild()
