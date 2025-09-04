"""
Asset repository for employee-based asset management queries.
"""
from typing import List, Optional, Dict, Any
from sqlalchemy import and_, or_, func, desc, asc
from sqlalchemy.orm import Session, joinedload

from app.common.base_repository import BaseRepository
from app.models.asset_model import Asset, AssetCategory, AssetAssignment, AssetMaintenance, AssetStatus, AssetCondition
from app.models.employee_model import Employee
from app.models.company_model import Company
from app.models.department_model import Department
from app.helpers.paging import PaginationParams, Page, MetadataSchema


class AssetRepository(BaseRepository[Asset]):
    """Repository for asset management operations."""

    def __init__(self, db: Session):
        super().__init__(db, Asset)

    def get_assets_by_employee(self, employee_id: int, pagination: PaginationParams) -> Page[Asset]:
        """Get assets assigned to a specific employee."""
        query = self.db.query(Asset).filter(
            Asset.assigned_employee_id == employee_id,
            Asset.status != AssetStatus.RETIRED
        ).options(
            joinedload(Asset.category),
            joinedload(Asset.company),
            joinedload(Asset.department)
        )
        
        return self._paginate_query(query, pagination)

    def get_assets_by_company(self, company_id: int, pagination: PaginationParams) -> Page[Asset]:
        """Get all assets for a company."""
        query = self.db.query(Asset).filter(
            Asset.company_id == company_id
        ).options(
            joinedload(Asset.category),
            joinedload(Asset.assigned_employee),
            joinedload(Asset.department)
        )
        
        return self._paginate_query(query, pagination)

    def get_assets_by_department(self, department_id: int, pagination: PaginationParams) -> Page[Asset]:
        """Get assets assigned to a department."""
        query = self.db.query(Asset).filter(
            Asset.department_id == department_id
        ).options(
            joinedload(Asset.category),
            joinedload(Asset.assigned_employee)
        )
        
        return self._paginate_query(query, pagination)

    def get_assets_by_manager(self, manager_employee_id: int, pagination: PaginationParams) -> Page[Asset]:
        """Get assets assigned to employees under a manager."""
        # Get all employees under this manager
        subordinate_ids = self.db.query(Employee.id).filter(
            Employee.direct_manager_id == manager_employee_id
        ).subquery()
        
        query = self.db.query(Asset).filter(
            Asset.assigned_employee_id.in_(subordinate_ids)
        ).options(
            joinedload(Asset.category),
            joinedload(Asset.assigned_employee),
            joinedload(Asset.company)
        )
        
        return self._paginate_query(query, pagination)

    def search_assets(
        self, 
        company_id: int,
        search_term: str = None,
        category_id: int = None,
        status: AssetStatus = None,
        assigned_employee_id: int = None,
        department_id: int = None,
        pagination: PaginationParams = None
    ) -> Page[Asset]:
        """Search assets with multiple filters."""
        query = self.db.query(Asset).filter(Asset.company_id == company_id)
        
        # Apply filters
        if search_term:
            search_filter = or_(
                Asset.name.ilike(f"%{search_term}%"),
                Asset.asset_tag.ilike(f"%{search_term}%"),
                Asset.description.ilike(f"%{search_term}%"),
                Asset.brand.ilike(f"%{search_term}%"),
                Asset.model.ilike(f"%{search_term}%"),
                Asset.serial_number.ilike(f"%{search_term}%")
            )
            query = query.filter(search_filter)
        
        if category_id:
            query = query.filter(Asset.category_id == category_id)
        
        if status:
            query = query.filter(Asset.status == status)
        
        if assigned_employee_id:
            query = query.filter(Asset.assigned_employee_id == assigned_employee_id)
        
        if department_id:
            query = query.filter(Asset.department_id == department_id)
        
        # Add joins for related data
        query = query.options(
            joinedload(Asset.category),
            joinedload(Asset.assigned_employee),
            joinedload(Asset.department)
        )
        
        if pagination:
            return self._paginate_query(query, pagination)
        else:
            assets = query.all()
            return Page.create(
                code=200,
                message="Assets retrieved successfully",
                data=assets,
                metadata=MetadataSchema(
                    current_page=1,
                    page_size=len(assets),
                    total_items=len(assets),
                    total_pages=1
                )
            )

    def get_unassigned_assets(self, company_id: int, pagination: PaginationParams) -> Page[Asset]:
        """Get assets that are not assigned to any employee."""
        query = self.db.query(Asset).filter(
            and_(
                Asset.company_id == company_id,
                Asset.assigned_employee_id.is_(None),
                Asset.status == AssetStatus.ACTIVE
            )
        ).options(
            joinedload(Asset.category),
            joinedload(Asset.department)
        )
        
        return self._paginate_query(query, pagination)

    def get_maintenance_due_assets(self, company_id: int = None) -> List[Asset]:
        """Get assets that are due for maintenance."""
        from datetime import date
        
        query = self.db.query(Asset).filter(
            and_(
                Asset.next_maintenance_date <= date.today(),
                Asset.status == AssetStatus.ACTIVE
            )
        )
        
        if company_id:
            query = query.filter(Asset.company_id == company_id)
        
        return query.options(
            joinedload(Asset.assigned_employee),
            joinedload(Asset.category)
        ).all()

    def get_assets_by_condition(self, company_id: int, condition: AssetCondition, pagination: PaginationParams) -> Page[Asset]:
        """Get assets by condition (e.g., damaged, needs repair)."""
        query = self.db.query(Asset).filter(
            and_(
                Asset.company_id == company_id,
                Asset.condition == condition
            )
        ).options(
            joinedload(Asset.category),
            joinedload(Asset.assigned_employee),
            joinedload(Asset.department)
        )
        
        return self._paginate_query(query, pagination)

    def get_asset_statistics(self, company_id: int = None) -> Dict[str, Any]:
        """Get asset statistics for dashboard."""
        base_query = self.db.query(Asset)
        if company_id:
            base_query = base_query.filter(Asset.company_id == company_id)
        
        # Total assets
        total_assets = base_query.count()
        
        # Assets by status
        status_counts = dict(
            base_query.with_entities(Asset.status, func.count(Asset.id))
            .group_by(Asset.status)
            .all()
        )
        
        # Assets by condition
        condition_counts = dict(
            base_query.with_entities(Asset.condition, func.count(Asset.id))
            .group_by(Asset.condition)
            .all()
        )
        
        # Assigned vs unassigned
        assigned_count = base_query.filter(Asset.assigned_employee_id.isnot(None)).count()
        unassigned_count = total_assets - assigned_count
        
        # Maintenance due
        from datetime import date
        maintenance_due = base_query.filter(
            and_(
                Asset.next_maintenance_date <= date.today(),
                Asset.status == AssetStatus.ACTIVE
            )
        ).count()
        
        # Assets by category (top 10)
        category_counts = (
            self.db.query(AssetCategory.name, func.count(Asset.id))
            .join(Asset, Asset.category_id == AssetCategory.id)
            .filter(Asset.company_id == company_id if company_id else True)
            .group_by(AssetCategory.name)
            .order_by(desc(func.count(Asset.id)))
            .limit(10)
            .all()
        )
        
        # Total asset value
        total_value = (
            base_query.with_entities(func.sum(Asset.current_value))
            .scalar() or 0
        )
        
        return {
            "total_assets": total_assets,
            "assigned_assets": assigned_count,
            "unassigned_assets": unassigned_count,
            "maintenance_due": maintenance_due,
            "total_value": float(total_value),
            "status_distribution": {str(k): v for k, v in status_counts.items()},
            "condition_distribution": {str(k): v for k, v in condition_counts.items()},
            "category_distribution": [{"category": name, "count": count} for name, count in category_counts]
        }

    def get_employee_asset_history(self, employee_id: int) -> List[AssetAssignment]:
        """Get asset assignment history for an employee."""
        return (
            self.db.query(AssetAssignment)
            .filter(AssetAssignment.employee_id == employee_id)
            .options(
                joinedload(AssetAssignment.asset).joinedload(Asset.category),
                joinedload(AssetAssignment.assigned_by)
            )
            .order_by(desc(AssetAssignment.assignment_date))
            .all()
        )

    def assign_asset_to_employee(
        self, 
        asset_id: int, 
        employee_id: int, 
        assigned_by_employee_id: int,
        assignment_reason: str = None,
        expected_return_date = None
    ) -> AssetAssignment:
        """Assign an asset to an employee."""
        from datetime import date
        
        # Get the asset
        asset = self.get_by_id(asset_id)
        if not asset:
            raise ValueError("Asset not found")
        
        # End any existing active assignment
        existing_assignment = (
            self.db.query(AssetAssignment)
            .filter(
                and_(
                    AssetAssignment.asset_id == asset_id,
                    AssetAssignment.is_active == True
                )
            )
            .first()
        )
        
        if existing_assignment:
            existing_assignment.is_active = False
            existing_assignment.actual_return_date = date.today()
            existing_assignment.return_reason = "Reassigned to another employee"
        
        # Create new assignment
        assignment = AssetAssignment(
            asset_id=asset_id,
            employee_id=employee_id,
            assigned_by_employee_id=assigned_by_employee_id,
            assignment_date=date.today(),
            expected_return_date=expected_return_date,
            assignment_reason=assignment_reason,
            condition_at_assignment=asset.condition,
            is_active=True
        )
        
        # Update asset
        asset.assigned_employee_id = employee_id
        asset.status = AssetStatus.ACTIVE
        
        self.db.add(assignment)
        self.db.commit()
        self.db.refresh(assignment)
        
        return assignment

    def return_asset_from_employee(
        self,
        asset_id: int,
        return_reason: str = None,
        condition_at_return: AssetCondition = None,
        return_notes: str = None
    ) -> bool:
        """Return an asset from employee assignment."""
        from datetime import date
        
        # Find active assignment
        assignment = (
            self.db.query(AssetAssignment)
            .filter(
                and_(
                    AssetAssignment.asset_id == asset_id,
                    AssetAssignment.is_active == True
                )
            )
            .first()
        )
        
        if not assignment:
            return False
        
        # Update assignment
        assignment.is_active = False
        assignment.actual_return_date = date.today()
        assignment.return_reason = return_reason
        assignment.condition_at_return = condition_at_return
        assignment.return_notes = return_notes
        
        # Update asset
        asset = self.get_by_id(asset_id)
        asset.assigned_employee_id = None
        if condition_at_return:
            asset.condition = condition_at_return
        
        self.db.commit()
        return True


class AssetCategoryRepository(BaseRepository[AssetCategory]):
    """Repository for asset category operations."""

    def __init__(self, db: Session):
        super().__init__(db, AssetCategory)

    def get_by_company(self, company_id: int) -> List[AssetCategory]:
        """Get all asset categories for a company."""
        return (
            self.db.query(AssetCategory)
            .filter(AssetCategory.company_id == company_id)
            .options(joinedload(AssetCategory.parent_category))
            .order_by(AssetCategory.name)
            .all()
        )

    def get_category_tree(self, company_id: int) -> List[AssetCategory]:
        """Get hierarchical category tree."""
        return (
            self.db.query(AssetCategory)
            .filter(
                and_(
                    AssetCategory.company_id == company_id,
                    AssetCategory.parent_category_id.is_(None)
                )
            )
            .options(
                joinedload(AssetCategory.subcategories),
                joinedload(AssetCategory.assets)
            )
            .order_by(AssetCategory.name)
            .all()
        )


class AssetMaintenanceRepository(BaseRepository[AssetMaintenance]):
    """Repository for asset maintenance operations."""

    def __init__(self, db: Session):
        super().__init__(db, AssetMaintenance)

    def get_by_asset(self, asset_id: int) -> List[AssetMaintenance]:
        """Get maintenance records for an asset."""
        return (
            self.db.query(AssetMaintenance)
            .filter(AssetMaintenance.asset_id == asset_id)
            .options(joinedload(AssetMaintenance.performed_by))
            .order_by(desc(AssetMaintenance.maintenance_date))
            .all()
        )

    def get_upcoming_maintenance(self, company_id: int = None, days_ahead: int = 30) -> List[AssetMaintenance]:
        """Get upcoming scheduled maintenance."""
        from datetime import date, timedelta
        
        future_date = date.today() + timedelta(days=days_ahead)
        
        query = (
            self.db.query(AssetMaintenance)
            .join(Asset)
            .filter(
                and_(
                    AssetMaintenance.scheduled_date.between(date.today(), future_date),
                    AssetMaintenance.status == "scheduled"
                )
            )
        )
        
        if company_id:
            query = query.filter(Asset.company_id == company_id)
        
        return query.options(
            joinedload(AssetMaintenance.asset),
            joinedload(AssetMaintenance.performed_by)
        ).all()
