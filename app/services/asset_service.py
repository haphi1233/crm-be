"""
Asset Service for managing asset lifecycle with employee-based operations.
"""
from datetime import datetime, date
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_

from app.repositories.asset_repository import AssetRepository
from app.models.asset_model import Asset, AssetAssignment, AssetMaintenance, AssetStatus, AssetCondition
from app.models.employee_model import Employee
from app.schemas.asset_schema import (
    AssetCreateRequest, AssetUpdateRequest, AssetResponse,
    AssetAssignmentCreateRequest, AssetAssignmentResponse,
    AssetMaintenanceCreateRequest, AssetMaintenanceResponse
)
from app.core.exceptions import ValidationError, NotFoundError, BusinessLogicError


class AssetService:
    """Service for managing asset lifecycle and employee assignments."""
    
    def __init__(self, db: Session):
        self.db = db
        self.asset_repository = AssetRepository(db)
    
    async def create_asset(self, asset_data: AssetCreateRequest, created_by_employee_id: int) -> AssetResponse:
        """Create a new asset."""
        # Verify employee exists and has permission
        employee = self.db.query(Employee).filter(Employee.id == created_by_employee_id).first()
        if not employee:
            raise NotFoundError("Employee not found")
        
        # Create asset
        asset = Asset(
            name=asset_data.name,
            asset_tag=asset_data.asset_tag,
            description=asset_data.description,
            category_id=asset_data.category_id,
            company_id=asset_data.company_id,
            department_id=asset_data.department_id,
            serial_number=asset_data.serial_number,
            model=asset_data.model,
            manufacturer=asset_data.manufacturer,
            purchase_date=asset_data.purchase_date,
            purchase_cost=asset_data.purchase_cost,
            warranty_expiry=asset_data.warranty_expiry,
            status=AssetStatus.AVAILABLE,
            condition=asset_data.condition or AssetCondition.GOOD,
            location=asset_data.location,
            notes=asset_data.notes,
            created_by_employee_id=created_by_employee_id
        )
        
        self.db.add(asset)
        self.db.commit()
        self.db.refresh(asset)
        
        return AssetResponse.from_orm(asset)
    
    async def assign_asset(self, assignment_data: AssetAssignmentCreateRequest, assigned_by_employee_id: int) -> AssetAssignmentResponse:
        """Assign an asset to an employee."""
        # Verify asset exists and is available
        asset = self.db.query(Asset).filter(Asset.id == assignment_data.asset_id).first()
        if not asset:
            raise NotFoundError("Asset not found")
        
        if asset.status != AssetStatus.AVAILABLE:
            raise BusinessLogicError(f"Asset is not available for assignment. Current status: {asset.status}")
        
        # Verify employee exists
        assigned_employee = self.db.query(Employee).filter(Employee.id == assignment_data.assigned_to_employee_id).first()
        if not assigned_employee:
            raise NotFoundError("Employee to assign asset to not found")
        
        assigning_employee = self.db.query(Employee).filter(Employee.id == assigned_by_employee_id).first()
        if not assigning_employee:
            raise NotFoundError("Assigning employee not found")
        
        # Check if asset is already assigned to someone else
        existing_assignment = self.db.query(AssetAssignment).filter(
            and_(
                AssetAssignment.asset_id == assignment_data.asset_id,
                AssetAssignment.returned_at.is_(None)
            )
        ).first()
        
        if existing_assignment:
            raise BusinessLogicError("Asset is already assigned to another employee")
        
        # Create assignment
        assignment = AssetAssignment(
            asset_id=assignment_data.asset_id,
            assigned_to_employee_id=assignment_data.assigned_to_employee_id,
            assigned_by_employee_id=assigned_by_employee_id,
            assigned_at=datetime.utcnow(),
            notes=assignment_data.notes
        )
        
        # Update asset status
        asset.status = AssetStatus.ASSIGNED
        asset.current_assigned_employee_id = assignment_data.assigned_to_employee_id
        
        self.db.add(assignment)
        self.db.commit()
        self.db.refresh(assignment)
        
        return AssetAssignmentResponse.from_orm(assignment)
    
    async def return_asset(self, asset_id: int, returned_by_employee_id: int, condition: Optional[AssetCondition] = None, notes: Optional[str] = None) -> AssetAssignmentResponse:
        """Return an assigned asset."""
        # Find active assignment
        assignment = self.db.query(AssetAssignment).filter(
            and_(
                AssetAssignment.asset_id == asset_id,
                AssetAssignment.returned_at.is_(None)
            )
        ).first()
        
        if not assignment:
            raise NotFoundError("No active assignment found for this asset")
        
        # Verify the employee returning the asset
        returning_employee = self.db.query(Employee).filter(Employee.id == returned_by_employee_id).first()
        if not returning_employee:
            raise NotFoundError("Returning employee not found")
        
        # Update assignment
        assignment.returned_at = datetime.utcnow()
        assignment.returned_by_employee_id = returned_by_employee_id
        if notes:
            assignment.return_notes = notes
        
        # Update asset
        asset = assignment.asset
        asset.status = AssetStatus.AVAILABLE
        asset.current_assigned_employee_id = None
        
        if condition:
            asset.condition = condition
        
        self.db.commit()
        self.db.refresh(assignment)
        
        return AssetAssignmentResponse.from_orm(assignment)
    
    async def schedule_maintenance(self, maintenance_data: AssetMaintenanceCreateRequest, scheduled_by_employee_id: int) -> AssetMaintenanceResponse:
        """Schedule maintenance for an asset."""
        # Verify asset exists
        asset = self.db.query(Asset).filter(Asset.id == maintenance_data.asset_id).first()
        if not asset:
            raise NotFoundError("Asset not found")
        
        # Verify employee exists
        employee = self.db.query(Employee).filter(Employee.id == scheduled_by_employee_id).first()
        if not employee:
            raise NotFoundError("Employee not found")
        
        # Create maintenance record
        maintenance = AssetMaintenance(
            asset_id=maintenance_data.asset_id,
            maintenance_type=maintenance_data.maintenance_type,
            description=maintenance_data.description,
            scheduled_date=maintenance_data.scheduled_date,
            performed_by=maintenance_data.performed_by,
            cost=maintenance_data.cost,
            notes=maintenance_data.notes,
            scheduled_by_employee_id=scheduled_by_employee_id
        )
        
        # If maintenance is immediate, update asset status
        if maintenance_data.scheduled_date <= date.today():
            asset.status = AssetStatus.MAINTENANCE
        
        self.db.add(maintenance)
        self.db.commit()
        self.db.refresh(maintenance)
        
        return AssetMaintenanceResponse.from_orm(maintenance)
    
    async def complete_maintenance(self, maintenance_id: int, completed_by_employee_id: int, notes: Optional[str] = None, condition: Optional[AssetCondition] = None) -> AssetMaintenanceResponse:
        """Mark maintenance as completed."""
        maintenance = self.db.query(AssetMaintenance).filter(AssetMaintenance.id == maintenance_id).first()
        if not maintenance:
            raise NotFoundError("Maintenance record not found")
        
        if maintenance.completed_at:
            raise BusinessLogicError("Maintenance is already completed")
        
        # Verify employee exists
        employee = self.db.query(Employee).filter(Employee.id == completed_by_employee_id).first()
        if not employee:
            raise NotFoundError("Employee not found")
        
        # Update maintenance record
        maintenance.completed_at = datetime.utcnow()
        maintenance.completed_by_employee_id = completed_by_employee_id
        if notes:
            maintenance.completion_notes = notes
        
        # Update asset status and condition
        asset = maintenance.asset
        if asset.status == AssetStatus.MAINTENANCE:
            asset.status = AssetStatus.AVAILABLE
        
        if condition:
            asset.condition = condition
        
        self.db.commit()
        self.db.refresh(maintenance)
        
        return AssetMaintenanceResponse.from_orm(maintenance)
    
    async def get_asset_by_id(self, asset_id: int) -> Optional[AssetResponse]:
        """Get asset by ID."""
        asset = await self.asset_repository.get_asset_by_id(asset_id)
        return AssetResponse.from_orm(asset) if asset else None
    
    async def get_employee_assigned_assets(self, employee_id: int, include_returned: bool = False) -> List[AssetResponse]:
        """Get all assets assigned to an employee."""
        assets = await self.asset_repository.get_assets_by_assigned_employee(employee_id, include_returned)
        return [AssetResponse.from_orm(asset) for asset in assets]
    
    async def get_company_assets(self, company_id: int, status: Optional[AssetStatus] = None, page: int = 1, page_size: int = 50) -> Dict[str, Any]:
        """Get assets by company with pagination."""
        assets, total_count = await self.asset_repository.get_assets_by_company(company_id, status, page, page_size)
        
        return {
            "assets": [AssetResponse.from_orm(asset) for asset in assets],
            "total_count": total_count,
            "page": page,
            "page_size": page_size,
            "total_pages": (total_count + page_size - 1) // page_size
        }
    
    async def get_department_assets(self, department_id: int, status: Optional[AssetStatus] = None, page: int = 1, page_size: int = 50) -> Dict[str, Any]:
        """Get assets by department with pagination."""
        assets, total_count = await self.asset_repository.get_assets_by_department(department_id, status, page, page_size)
        
        return {
            "assets": [AssetResponse.from_orm(asset) for asset in assets],
            "total_count": total_count,
            "page": page,
            "page_size": page_size,
            "total_pages": (total_count + page_size - 1) // page_size
        }
    
    async def get_asset_assignment_history(self, asset_id: int) -> List[AssetAssignmentResponse]:
        """Get assignment history for an asset."""
        assignments = await self.asset_repository.get_asset_assignment_history(asset_id)
        return [AssetAssignmentResponse.from_orm(assignment) for assignment in assignments]
    
    async def get_asset_maintenance_history(self, asset_id: int) -> List[AssetMaintenanceResponse]:
        """Get maintenance history for an asset."""
        maintenance_records = await self.asset_repository.get_asset_maintenance_history(asset_id)
        return [AssetMaintenanceResponse.from_orm(record) for record in maintenance_records]
    
    async def get_asset_statistics(self, company_id: Optional[int] = None, department_id: Optional[int] = None) -> Dict[str, Any]:
        """Get asset statistics."""
        return await self.asset_repository.get_asset_statistics(company_id, department_id)
    
    async def update_asset(self, asset_id: int, asset_data: AssetUpdateRequest, updated_by_employee_id: int) -> AssetResponse:
        """Update asset information."""
        asset = self.db.query(Asset).filter(Asset.id == asset_id).first()
        if not asset:
            raise NotFoundError("Asset not found")
        
        # Verify employee exists
        employee = self.db.query(Employee).filter(Employee.id == updated_by_employee_id).first()
        if not employee:
            raise NotFoundError("Employee not found")
        
        # Update asset fields
        update_data = asset_data.dict(exclude_unset=True)
        for field, value in update_data.items():
            setattr(asset, field, value)
        
        asset.updated_at = datetime.utcnow()
        
        self.db.commit()
        self.db.refresh(asset)
        
        return AssetResponse.from_orm(asset)
    
    async def retire_asset(self, asset_id: int, retired_by_employee_id: int, notes: Optional[str] = None) -> AssetResponse:
        """Retire an asset."""
        asset = self.db.query(Asset).filter(Asset.id == asset_id).first()
        if not asset:
            raise NotFoundError("Asset not found")
        
        if asset.status == AssetStatus.ASSIGNED:
            raise BusinessLogicError("Cannot retire an assigned asset. Please return it first.")
        
        # Verify employee exists
        employee = self.db.query(Employee).filter(Employee.id == retired_by_employee_id).first()
        if not employee:
            raise NotFoundError("Employee not found")
        
        asset.status = AssetStatus.RETIRED
        asset.updated_at = datetime.utcnow()
        
        if notes:
            asset.notes = f"{asset.notes or ''}\nRetired: {notes}".strip()
        
        self.db.commit()
        self.db.refresh(asset)
        
        return AssetResponse.from_orm(asset)
