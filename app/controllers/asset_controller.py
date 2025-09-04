"""
Asset Controller for handling asset management operations.
"""
from typing import List, Optional
from sqlalchemy.orm import Session

from app.services.asset_service import AssetService
from app.services.organizational_permissions_service import OrganizationalPermissionsService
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
from app.core.exceptions import ValidationError, NotFoundError, BusinessLogicError, ForbiddenError


class AssetController:
    """Controller for asset management operations."""
    
    def __init__(self, db: Session):
        self.db = db
        self.asset_service = AssetService(db)
        self.permissions_service = OrganizationalPermissionsService(db)
    
    async def create_asset(self, asset_data: AssetCreateRequest, current_user: User) -> AssetResponse:
        """Create a new asset."""
        if not current_user.employee_id:
            raise ForbiddenError("User must be linked to an employee")
        
        # Check if user can create assets for the specified company
        can_create = await self.permissions_service.can_manage_company_assets(
            current_user.employee_id, asset_data.company_id
        )
        if not can_create:
            raise ForbiddenError("You don't have permission to create assets for this company")
        
        return await self.asset_service.create_asset(asset_data, current_user.employee_id)
    
    async def get_asset(self, asset_id: int, current_user: User) -> AssetResponse:
        """Get asset by ID."""
        if not current_user.employee_id:
            raise ForbiddenError("User must be linked to an employee")
        
        asset = await self.asset_service.get_asset_by_id(asset_id)
        if not asset:
            raise NotFoundError("Asset not found")
        
        # Check if user can view this asset
        can_view = await self.permissions_service.can_view_asset(current_user.employee_id, asset_id)
        if not can_view:
            raise ForbiddenError("You don't have permission to view this asset")
        
        return asset
    
    async def update_asset(self, asset_id: int, asset_data: AssetUpdateRequest, current_user: User) -> AssetResponse:
        """Update asset information."""
        if not current_user.employee_id:
            raise ForbiddenError("User must be linked to an employee")
        
        # Check if user can manage this asset
        can_manage = await self.permissions_service.can_manage_asset(current_user.employee_id, asset_id)
        if not can_manage:
            raise ForbiddenError("You don't have permission to update this asset")
        
        return await self.asset_service.update_asset(asset_id, asset_data, current_user.employee_id)
    
    async def assign_asset(self, assignment_data: AssetAssignmentCreateRequest, current_user: User) -> AssetAssignmentResponse:
        """Assign an asset to an employee."""
        if not current_user.employee_id:
            raise ForbiddenError("User must be linked to an employee")
        
        # Check if user can assign this asset
        can_assign = await self.permissions_service.can_manage_asset(
            current_user.employee_id, assignment_data.asset_id
        )
        if not can_assign:
            raise ForbiddenError("You don't have permission to assign this asset")
        
        # Check if user can assign to the target employee
        can_assign_to = await self.permissions_service.can_manage_employee(
            current_user.employee_id, assignment_data.assigned_to_employee_id
        )
        if not can_assign_to:
            raise ForbiddenError("You don't have permission to assign assets to this employee")
        
        return await self.asset_service.assign_asset(assignment_data, current_user.employee_id)
    
    async def return_asset(self, asset_id: int, condition: Optional[AssetCondition], notes: Optional[str], current_user: User) -> AssetAssignmentResponse:
        """Return an assigned asset."""
        if not current_user.employee_id:
            raise ForbiddenError("User must be linked to an employee")
        
        # Check if user can return this asset (either assigned to them or they can manage it)
        asset = await self.asset_service.get_asset_by_id(asset_id)
        if not asset:
            raise NotFoundError("Asset not found")
        
        can_return = (
            asset.current_assigned_employee_id == current_user.employee_id or
            await self.permissions_service.can_manage_asset(current_user.employee_id, asset_id)
        )
        
        if not can_return:
            raise ForbiddenError("You don't have permission to return this asset")
        
        return await self.asset_service.return_asset(asset_id, current_user.employee_id, condition, notes)
    
    async def schedule_maintenance(self, maintenance_data: AssetMaintenanceCreateRequest, current_user: User) -> AssetMaintenanceResponse:
        """Schedule maintenance for an asset."""
        if not current_user.employee_id:
            raise ForbiddenError("User must be linked to an employee")
        
        # Check if user can schedule maintenance for this asset
        can_maintain = await self.permissions_service.can_manage_asset(
            current_user.employee_id, maintenance_data.asset_id
        )
        if not can_maintain:
            raise ForbiddenError("You don't have permission to schedule maintenance for this asset")
        
        return await self.asset_service.schedule_maintenance(maintenance_data, current_user.employee_id)
    
    async def complete_maintenance(self, maintenance_id: int, notes: Optional[str], condition: Optional[AssetCondition], current_user: User) -> AssetMaintenanceResponse:
        """Mark maintenance as completed."""
        if not current_user.employee_id:
            raise ForbiddenError("User must be linked to an employee")
        
        # For now, allow any authenticated employee to complete maintenance
        # In a real system, you might want to restrict this further
        return await self.asset_service.complete_maintenance(maintenance_id, current_user.employee_id, notes, condition)
    
    async def get_employee_assets(self, employee_id: int, include_returned: bool, current_user: User) -> List[AssetResponse]:
        """Get assets assigned to an employee."""
        if not current_user.employee_id:
            raise ForbiddenError("User must be linked to an employee")
        
        # Check if user can view assets for this employee
        can_view = (
            employee_id == current_user.employee_id or
            await self.permissions_service.can_view_employee_assets(current_user.employee_id, employee_id)
        )
        if not can_view:
            raise ForbiddenError("You don't have permission to view assets for this employee")
        
        return await self.asset_service.get_employee_assigned_assets(employee_id, include_returned)
    
    async def get_company_assets(self, company_id: int, filter_request: AssetFilterRequest, current_user: User) -> AssetListResponse:
        """Get assets by company with filtering."""
        if not current_user.employee_id:
            raise ForbiddenError("User must be linked to an employee")
        
        # Check if user can view company assets
        can_view = await self.permissions_service.can_view_company_assets(current_user.employee_id, company_id)
        if not can_view:
            raise ForbiddenError("You don't have permission to view assets for this company")
        
        result = await self.asset_service.get_company_assets(
            company_id, filter_request.status, filter_request.page, filter_request.page_size
        )
        
        return AssetListResponse(**result)
    
    async def get_department_assets(self, department_id: int, filter_request: AssetFilterRequest, current_user: User) -> AssetListResponse:
        """Get assets by department with filtering."""
        if not current_user.employee_id:
            raise ForbiddenError("User must be linked to an employee")
        
        # Check if user can view department assets
        can_view = await self.permissions_service.can_view_department_assets(current_user.employee_id, department_id)
        if not can_view:
            raise ForbiddenError("You don't have permission to view assets for this department")
        
        result = await self.asset_service.get_department_assets(
            department_id, filter_request.status, filter_request.page, filter_request.page_size
        )
        
        return AssetListResponse(**result)
    
    async def get_asset_assignment_history(self, asset_id: int, current_user: User) -> List[AssetAssignmentResponse]:
        """Get assignment history for an asset."""
        if not current_user.employee_id:
            raise ForbiddenError("User must be linked to an employee")
        
        # Check if user can view this asset's history
        can_view = await self.permissions_service.can_view_asset(current_user.employee_id, asset_id)
        if not can_view:
            raise ForbiddenError("You don't have permission to view this asset's history")
        
        return await self.asset_service.get_asset_assignment_history(asset_id)
    
    async def get_asset_maintenance_history(self, asset_id: int, current_user: User) -> List[AssetMaintenanceResponse]:
        """Get maintenance history for an asset."""
        if not current_user.employee_id:
            raise ForbiddenError("User must be linked to an employee")
        
        # Check if user can view this asset's maintenance history
        can_view = await self.permissions_service.can_view_asset(current_user.employee_id, asset_id)
        if not can_view:
            raise ForbiddenError("You don't have permission to view this asset's maintenance history")
        
        return await self.asset_service.get_asset_maintenance_history(asset_id)
    
    async def get_asset_statistics(self, company_id: Optional[int], department_id: Optional[int], current_user: User) -> AssetStatisticsResponse:
        """Get asset statistics."""
        if not current_user.employee_id:
            raise ForbiddenError("User must be linked to an employee")
        
        # Check permissions based on requested scope
        if company_id:
            can_view = await self.permissions_service.can_view_company_assets(current_user.employee_id, company_id)
            if not can_view:
                raise ForbiddenError("You don't have permission to view statistics for this company")
        elif department_id:
            can_view = await self.permissions_service.can_view_department_assets(current_user.employee_id, department_id)
            if not can_view:
                raise ForbiddenError("You don't have permission to view statistics for this department")
        else:
            # For global statistics, check if user is admin
            if current_user.role.value not in ['ADMIN', 'SUPER_ADMIN']:
                raise ForbiddenError("You don't have permission to view global asset statistics")
        
        stats = await self.asset_service.get_asset_statistics(company_id, department_id)
        return AssetStatisticsResponse(**stats)
    
    async def retire_asset(self, asset_id: int, notes: Optional[str], current_user: User) -> AssetResponse:
        """Retire an asset."""
        if not current_user.employee_id:
            raise ForbiddenError("User must be linked to an employee")
        
        # Check if user can manage this asset
        can_manage = await self.permissions_service.can_manage_asset(current_user.employee_id, asset_id)
        if not can_manage:
            raise ForbiddenError("You don't have permission to retire this asset")
        
        return await self.asset_service.retire_asset(asset_id, current_user.employee_id, notes)
