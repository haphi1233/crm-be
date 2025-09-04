"""
Asset Management Schemas for API requests and responses.
"""
from datetime import datetime, date
from typing import Optional, List
from decimal import Decimal
from pydantic import BaseModel, Field
from enum import Enum


class AssetStatus(str, Enum):
    """Asset status enumeration."""
    AVAILABLE = "available"
    IN_USE = "in_use"
    MAINTENANCE = "maintenance"
    RETIRED = "retired"
    LOST = "lost"
    DAMAGED = "damaged"


class AssetCondition(str, Enum):
    """Asset condition enumeration."""
    EXCELLENT = "excellent"
    GOOD = "good"
    FAIR = "fair"
    POOR = "poor"
    BROKEN = "broken"


class MaintenanceType(str, Enum):
    """Maintenance type enumeration."""
    PREVENTIVE = "preventive"
    CORRECTIVE = "corrective"
    EMERGENCY = "emergency"
    INSPECTION = "inspection"


class AssetCategoryResponse(BaseModel):
    """Asset category response schema."""
    id: int
    name: str
    description: Optional[str] = None
    company_id: int
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class AssetCategoryCreateRequest(BaseModel):
    """Asset category creation request schema."""
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    company_id: int = Field(..., gt=0)


class AssetCreateRequest(BaseModel):
    """Asset creation request schema."""
    name: str = Field(..., min_length=1, max_length=200)
    asset_tag: str = Field(..., min_length=1, max_length=50)
    description: Optional[str] = Field(None, max_length=1000)
    category_id: int = Field(..., gt=0)
    company_id: int = Field(..., gt=0)
    department_id: Optional[int] = Field(None, gt=0)
    serial_number: Optional[str] = Field(None, max_length=100)
    model: Optional[str] = Field(None, max_length=100)
    manufacturer: Optional[str] = Field(None, max_length=100)
    purchase_date: Optional[date] = None
    purchase_cost: Optional[Decimal] = Field(None, ge=0)
    warranty_expiry: Optional[date] = None
    condition: Optional[AssetCondition] = AssetCondition.GOOD
    location: Optional[str] = Field(None, max_length=200)
    notes: Optional[str] = Field(None, max_length=1000)


class AssetUpdateRequest(BaseModel):
    """Asset update request schema."""
    name: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=1000)
    department_id: Optional[int] = Field(None, gt=0)
    serial_number: Optional[str] = Field(None, max_length=100)
    model: Optional[str] = Field(None, max_length=100)
    manufacturer: Optional[str] = Field(None, max_length=100)
    purchase_date: Optional[date] = None
    purchase_cost: Optional[Decimal] = Field(None, ge=0)
    warranty_expiry: Optional[date] = None
    condition: Optional[AssetCondition] = None
    location: Optional[str] = Field(None, max_length=200)
    notes: Optional[str] = Field(None, max_length=1000)


class AssetResponse(BaseModel):
    """Asset response schema."""
    id: int
    name: str
    asset_tag: str
    description: Optional[str] = None
    category_id: int
    category: Optional[AssetCategoryResponse] = None
    company_id: int
    department_id: Optional[int] = None
    serial_number: Optional[str] = None
    model: Optional[str] = None
    manufacturer: Optional[str] = None
    purchase_date: Optional[date] = None
    purchase_cost: Optional[Decimal] = None
    warranty_expiry: Optional[date] = None
    status: AssetStatus
    condition: AssetCondition
    location: Optional[str] = None
    notes: Optional[str] = None
    assigned_to_employee_id: Optional[int] = None
    current_assigned_employee_id: Optional[int] = None
    created_by_employee_id: int
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class AssetAssignmentCreateRequest(BaseModel):
    """Asset assignment creation request schema."""
    asset_id: int = Field(..., gt=0)
    assigned_to_employee_id: int = Field(..., gt=0)
    notes: Optional[str] = Field(None, max_length=500)


class AssetAssignmentResponse(BaseModel):
    """Asset assignment response schema."""
    id: int
    asset_id: int
    asset: Optional[AssetResponse] = None
    assigned_to_employee_id: int
    assigned_by_employee_id: int
    assigned_at: datetime
    returned_at: Optional[datetime] = None
    returned_by_employee_id: Optional[int] = None
    notes: Optional[str] = None
    return_notes: Optional[str] = None

    class Config:
        from_attributes = True


class AssetMaintenanceCreateRequest(BaseModel):
    """Asset maintenance creation request schema."""
    asset_id: int = Field(..., gt=0)
    maintenance_type: MaintenanceType
    description: str = Field(..., min_length=1, max_length=1000)
    scheduled_date: date
    performed_by: Optional[str] = Field(None, max_length=200)
    cost: Optional[Decimal] = Field(None, ge=0)
    notes: Optional[str] = Field(None, max_length=1000)


class AssetMaintenanceResponse(BaseModel):
    """Asset maintenance response schema."""
    id: int
    asset_id: int
    asset: Optional[AssetResponse] = None
    maintenance_type: MaintenanceType
    description: str
    scheduled_date: date
    performed_by: Optional[str] = None
    cost: Optional[Decimal] = None
    notes: Optional[str] = None
    scheduled_by_employee_id: int
    completed_at: Optional[datetime] = None
    completed_by_employee_id: Optional[int] = None
    completion_notes: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class AssetAssignmentFilterRequest(BaseModel):
    """Asset assignment filter request schema."""
    employee_id: Optional[int] = Field(None, gt=0)
    company_id: Optional[int] = Field(None, gt=0)
    department_id: Optional[int] = Field(None, gt=0)
    include_returned: bool = False
    page: int = Field(1, ge=1)
    page_size: int = Field(50, ge=1, le=100)


class AssetFilterRequest(BaseModel):
    """Asset filter request schema."""
    status: Optional[AssetStatus] = None
    condition: Optional[AssetCondition] = None
    category_id: Optional[int] = Field(None, gt=0)
    company_id: Optional[int] = Field(None, gt=0)
    department_id: Optional[int] = Field(None, gt=0)
    assigned_employee_id: Optional[int] = Field(None, gt=0)
    search: Optional[str] = Field(None, max_length=200)
    page: int = Field(1, ge=1)
    page_size: int = Field(50, ge=1, le=100)


class AssetStatisticsResponse(BaseModel):
    """Asset statistics response schema."""
    total_assets: int
    available_assets: int
    assigned_assets: int
    maintenance_assets: int
    retired_assets: int
    assets_by_category: dict
    assets_by_department: dict
    assets_by_condition: dict
    total_value: Optional[Decimal] = None
    maintenance_due_count: int


class AssetListResponse(BaseModel):
    """Paginated asset list response schema."""
    assets: List[AssetResponse]
    total_count: int
    page: int
    page_size: int
    total_pages: int


class AssetAssignmentListResponse(BaseModel):
    """Paginated asset assignment list response schema."""
    assignments: List[AssetAssignmentResponse]
    total_count: int
    page: int
    page_size: int
    total_pages: int


class AssetMaintenanceListResponse(BaseModel):
    """Paginated asset maintenance list response schema."""
    maintenance_records: List[AssetMaintenanceResponse]
    total_count: int
    page: int
    page_size: int
    total_pages: int
