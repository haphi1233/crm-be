"""
Asset Management API Routes with employee-based permissions.
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, Query, Path, Body, HTTPException
from sqlalchemy.orm import Session

from app.controllers.asset_controller import AssetController
from app.core.database import get_db
from app.core.auth_utils import get_current_user
from app.core.authorization import require_admin_or_higher
from app.models.user_model import User
from app.models.asset_model import AssetStatus, AssetCondition
from app.schemas.asset_schema import (
    AssetCreateRequest, AssetUpdateRequest, AssetResponse,
    AssetAssignmentCreateRequest, AssetAssignmentResponse,
    AssetMaintenanceCreateRequest, AssetMaintenanceResponse,
    AssetCategoryCreateRequest, AssetCategoryResponse,
    AssetFilterRequest, AssetListResponse,
    AssetStatisticsResponse
)

router = APIRouter(prefix="/assets", tags=["Asset Management"])


@router.post("/", response_model=AssetResponse)
async def create_asset(
    asset_data: AssetCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Create a new asset."""
    controller = AssetController(db)
    return await controller.create_asset(asset_data, current_user)


@router.get("/{asset_id}", response_model=AssetResponse)
async def get_asset(
    asset_id: int = Path(..., gt=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get asset by ID."""
    controller = AssetController(db)
    return await controller.get_asset(asset_id, current_user)


@router.put("/{asset_id}", response_model=AssetResponse)
async def update_asset(
    asset_id: int = Path(..., gt=0),
    asset_data: AssetUpdateRequest = Body(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Update asset information."""
    controller = AssetController(db)
    return await controller.update_asset(asset_id, asset_data, current_user)


@router.post("/assign", response_model=AssetAssignmentResponse)
async def assign_asset(
    assignment_data: AssetAssignmentCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Assign an asset to an employee."""
    controller = AssetController(db)
    return await controller.assign_asset(assignment_data, current_user)


@router.post("/{asset_id}/return", response_model=AssetAssignmentResponse)
async def return_asset(
    asset_id: int = Path(..., gt=0),
    condition: Optional[AssetCondition] = Body(None),
    notes: Optional[str] = Body(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Return an assigned asset."""
    controller = AssetController(db)
    return await controller.return_asset(asset_id, condition, notes, current_user)


@router.post("/maintenance", response_model=AssetMaintenanceResponse)
async def schedule_maintenance(
    maintenance_data: AssetMaintenanceCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Schedule maintenance for an asset."""
    controller = AssetController(db)
    return await controller.schedule_maintenance(maintenance_data, current_user)


@router.post("/maintenance/{maintenance_id}/complete", response_model=AssetMaintenanceResponse)
async def complete_maintenance(
    maintenance_id: int = Path(..., gt=0),
    notes: Optional[str] = Body(None),
    condition: Optional[AssetCondition] = Body(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Mark maintenance as completed."""
    controller = AssetController(db)
    return await controller.complete_maintenance(maintenance_id, notes, condition, current_user)


@router.get("/employee/{employee_id}", response_model=List[AssetResponse])
async def get_employee_assets(
    employee_id: int = Path(..., gt=0),
    include_returned: bool = Query(False),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get assets assigned to an employee."""
    controller = AssetController(db)
    return await controller.get_employee_assets(employee_id, include_returned, current_user)


@router.get("/my/assigned", response_model=List[AssetResponse])
async def get_my_assigned_assets(
    include_returned: bool = Query(False),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get assets assigned to the current user."""
    if not current_user.employee_id:
        raise HTTPException(status_code=403, detail="User must be linked to an employee")
    
    controller = AssetController(db)
    return await controller.get_employee_assets(current_user.employee_id, include_returned, current_user)


@router.get("/company/{company_id}", response_model=AssetListResponse)
async def get_company_assets(
    company_id: int = Path(..., gt=0),
    status: Optional[AssetStatus] = Query(None),
    condition: Optional[AssetCondition] = Query(None),
    category_id: Optional[int] = Query(None, gt=0),
    department_id: Optional[int] = Query(None, gt=0),
    assigned_employee_id: Optional[int] = Query(None, gt=0),
    search: Optional[str] = Query(None, max_length=200),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get assets by company with filtering and pagination."""
    filter_request = AssetFilterRequest(
        status=status,
        condition=condition,
        category_id=category_id,
        company_id=company_id,
        department_id=department_id,
        assigned_employee_id=assigned_employee_id,
        search=search,
        page=page,
        page_size=page_size
    )
    
    controller = AssetController(db)
    return await controller.get_company_assets(company_id, filter_request, current_user)


@router.get("/department/{department_id}", response_model=AssetListResponse)
async def get_department_assets(
    department_id: int = Path(..., gt=0),
    status: Optional[AssetStatus] = Query(None),
    condition: Optional[AssetCondition] = Query(None),
    category_id: Optional[int] = Query(None, gt=0),
    assigned_employee_id: Optional[int] = Query(None, gt=0),
    search: Optional[str] = Query(None, max_length=200),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get assets by department with filtering and pagination."""
    filter_request = AssetFilterRequest(
        status=status,
        condition=condition,
        category_id=category_id,
        department_id=department_id,
        assigned_employee_id=assigned_employee_id,
        search=search,
        page=page,
        page_size=page_size
    )
    
    controller = AssetController(db)
    return await controller.get_department_assets(department_id, filter_request, current_user)


@router.get("/{asset_id}/assignments", response_model=List[AssetAssignmentResponse])
async def get_asset_assignment_history(
    asset_id: int = Path(..., gt=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get assignment history for an asset."""
    controller = AssetController(db)
    return await controller.get_asset_assignment_history(asset_id, current_user)


@router.get("/{asset_id}/maintenance", response_model=List[AssetMaintenanceResponse])
async def get_asset_maintenance_history(
    asset_id: int = Path(..., gt=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get maintenance history for an asset."""
    controller = AssetController(db)
    return await controller.get_asset_maintenance_history(asset_id, current_user)


@router.get("/statistics/overview", response_model=AssetStatisticsResponse)
async def get_asset_statistics(
    company_id: Optional[int] = Query(None, gt=0),
    department_id: Optional[int] = Query(None, gt=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get asset statistics by scope."""
    controller = AssetController(db)
    return await controller.get_asset_statistics(company_id, department_id, current_user)


@router.post("/{asset_id}/retire", response_model=AssetResponse)
async def retire_asset(
    asset_id: int = Path(..., gt=0),
    notes: Optional[str] = Body(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Retire an asset."""
    controller = AssetController(db)
    return await controller.retire_asset(asset_id, notes, current_user)


# Asset Category endpoints
@router.post("/categories", response_model=AssetCategoryResponse)
async def create_asset_category(
    category_data: AssetCategoryCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin_or_higher)
):
    """Create a new asset category (Admin only)."""
    from app.models.asset_model import AssetCategory
    
    category = AssetCategory(
        name=category_data.name,
        description=category_data.description,
        company_id=category_data.company_id
    )
    
    db.add(category)
    db.commit()
    db.refresh(category)
    
    return AssetCategoryResponse.from_orm(category)


@router.get("/categories", response_model=List[AssetCategoryResponse])
async def get_asset_categories(
    company_id: Optional[int] = Query(None, gt=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get asset categories by company."""
    from app.models.asset_model import AssetCategory
    
    query = db.query(AssetCategory)
    
    if company_id:
        query = query.filter(AssetCategory.company_id == company_id)
    elif current_user.employee and current_user.employee.company_id:
        query = query.filter(AssetCategory.company_id == current_user.employee.company_id)
    
    categories = query.all()
    return [AssetCategoryResponse.from_orm(category) for category in categories]


@router.get("/categories/{category_id}", response_model=AssetCategoryResponse)
async def get_asset_category(
    category_id: int = Path(..., gt=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get asset category by ID."""
    from app.models.asset_model import AssetCategory
    from app.core.exceptions import NotFoundError
    
    category = db.query(AssetCategory).filter(AssetCategory.id == category_id).first()
    if not category:
        raise NotFoundError("Asset category not found")
    
    return AssetCategoryResponse.from_orm(category)


# Bulk operations
@router.get("/bulk/expiring-warranties", response_model=List[AssetResponse])
async def get_assets_with_expiring_warranties(
    days_ahead: int = Query(30, ge=1, le=365),
    company_id: Optional[int] = Query(None, gt=0),
    department_id: Optional[int] = Query(None, gt=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get assets with warranties expiring within specified days."""
    from datetime import date, timedelta
    from app.models.asset_model import Asset
    
    cutoff_date = date.today() + timedelta(days=days_ahead)
    query = db.query(Asset).filter(
        Asset.warranty_expiry.isnot(None),
        Asset.warranty_expiry <= cutoff_date,
        Asset.status != AssetStatus.RETIRED
    )
    
    if company_id:
        query = query.filter(Asset.company_id == company_id)
    elif current_user.employee and current_user.employee.company_id:
        query = query.filter(Asset.company_id == current_user.employee.company_id)
    
    if department_id:
        query = query.filter(Asset.department_id == department_id)
    
    assets = query.all()
    return [AssetResponse.from_orm(asset) for asset in assets]


@router.get("/bulk/maintenance-due", response_model=List[AssetResponse])
async def get_assets_due_for_maintenance(
    days_ahead: int = Query(7, ge=1, le=365),
    company_id: Optional[int] = Query(None, gt=0),
    department_id: Optional[int] = Query(None, gt=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get assets with maintenance scheduled within specified days."""
    from datetime import date, timedelta
    from app.models.asset_model import Asset, AssetMaintenance
    
    cutoff_date = date.today() + timedelta(days=days_ahead)
    
    # Get assets with scheduled maintenance that haven't been completed
    query = db.query(Asset).join(AssetMaintenance).filter(
        AssetMaintenance.scheduled_date <= cutoff_date,
        AssetMaintenance.completed_at.is_(None),
        Asset.status != AssetStatus.RETIRED
    )
    
    if company_id:
        query = query.filter(Asset.company_id == company_id)
    elif current_user.employee and current_user.employee.company_id:
        query = query.filter(Asset.company_id == current_user.employee.company_id)
    
    if department_id:
        query = query.filter(Asset.department_id == department_id)
    
    assets = query.distinct().all()
    return [AssetResponse.from_orm(asset) for asset in assets]
