"""
Asset management models for employee-based asset tracking.
"""
from sqlalchemy import Column, String, Text, Boolean, Integer, ForeignKey, DateTime, Date, Numeric, Enum
from sqlalchemy.orm import relationship
from enum import Enum as PyEnum

from app.common.base_model import BareBaseModel


class AssetStatus(PyEnum):
    """Asset status enumeration."""
    ACTIVE = "active"
    INACTIVE = "inactive"
    MAINTENANCE = "maintenance"
    RETIRED = "retired"
    LOST = "lost"
    DAMAGED = "damaged"


class AssetCondition(PyEnum):
    """Asset condition enumeration."""
    EXCELLENT = "excellent"
    GOOD = "good"
    FAIR = "fair"
    POOR = "poor"
    BROKEN = "broken"


class MaintenanceType(PyEnum):
    """Maintenance type enumeration."""
    PREVENTIVE = "preventive"
    CORRECTIVE = "corrective"
    EMERGENCY = "emergency"
    INSPECTION = "inspection"
    CALIBRATION = "calibration"


class AssetCategory(BareBaseModel):
    """Asset category model for organizing assets."""
    __tablename__ = "asset_categories"
    
    name = Column(String(255), nullable=False, index=True)
    code = Column(String(50), unique=True, nullable=False, index=True)
    description = Column(Text, nullable=True)
    parent_category_id = Column(Integer, ForeignKey("asset_categories.id"), nullable=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False)
    
    # Category properties
    depreciation_rate = Column(Numeric(5, 2), nullable=True)  # Annual depreciation percentage
    useful_life_years = Column(Integer, nullable=True)  # Expected useful life in years
    requires_maintenance = Column(Boolean, default=False)
    maintenance_interval_days = Column(Integer, nullable=True)
    
    # Relationships
    company = relationship("Company", back_populates="asset_categories")
    parent_category = relationship("AssetCategory", remote_side="AssetCategory.id", back_populates="subcategories")
    subcategories = relationship("AssetCategory", back_populates="parent_category")
    assets = relationship("Asset", back_populates="category")
    
    def __repr__(self) -> str:
        return f"<AssetCategory(id={self.id}, name='{self.name}', code='{self.code}')>"


class Asset(BareBaseModel):
    """Asset model for employee-assigned assets."""
    __tablename__ = "assets"
    
    # Basic info
    name = Column(String(255), nullable=False, index=True)
    asset_tag = Column(String(100), unique=True, nullable=False, index=True)  # Unique asset identifier
    description = Column(Text, nullable=True)
    category_id = Column(Integer, ForeignKey("asset_categories.id"), nullable=False)
    
    # Organizational assignment
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False)
    assigned_employee_id = Column(Integer, ForeignKey("employees.id"), nullable=True)
    location_description = Column(String(500), nullable=True)  # Current location description
    department_id = Column(Integer, ForeignKey("departments.id"), nullable=True)
    
    # Asset details
    brand = Column(String(100), nullable=True)
    model = Column(String(100), nullable=True)
    serial_number = Column(String(200), nullable=True)
    purchase_date = Column(Date, nullable=True)
    purchase_cost = Column(Numeric(15, 2), nullable=True)
    purchase_currency = Column(String(3), default="VND")
    supplier = Column(String(255), nullable=True)
    warranty_expiry_date = Column(Date, nullable=True)
    
    # Status and condition
    status = Column(Enum(AssetStatus), default=AssetStatus.ACTIVE, nullable=False)
    condition = Column(Enum(AssetCondition), default=AssetCondition.GOOD, nullable=False)
    last_maintenance_date = Column(Date, nullable=True)
    next_maintenance_date = Column(Date, nullable=True)
    
    # Financial info
    current_value = Column(Numeric(15, 2), nullable=True)  # Current depreciated value
    depreciation_method = Column(String(50), nullable=True)  # straight_line, declining_balance, etc.
    accumulated_depreciation = Column(Numeric(15, 2), nullable=True)
    
    # Additional info
    notes = Column(Text, nullable=True)
    image_url = Column(String(500), nullable=True)
    qr_code = Column(String(500), nullable=True)  # QR code for quick access
    is_critical = Column(Boolean, default=False)  # Mark as critical asset
    
    # Insurance info
    insurance_provider = Column(String(255), nullable=True)
    insurance_policy_number = Column(String(100), nullable=True)
    insurance_expiry_date = Column(Date, nullable=True)
    insurance_value = Column(Numeric(15, 2), nullable=True)
    
    # Relationships
    category = relationship("AssetCategory", back_populates="assets")
    company = relationship("Company", back_populates="assets")
    assigned_employee = relationship("Employee", back_populates="assigned_assets", foreign_keys=[assigned_employee_id])
    department = relationship("Department", back_populates="assets")
    assignment_history = relationship("AssetAssignment", back_populates="asset", cascade="all, delete-orphan")
    maintenance_records = relationship("AssetMaintenance", back_populates="asset", cascade="all, delete-orphan")
    
    def __repr__(self) -> str:
        return f"<Asset(id={self.id}, tag='{self.asset_tag}', name='{self.name}')>"
    
    @property
    def is_maintenance_due(self) -> bool:
        """Check if asset maintenance is due."""
        if not self.next_maintenance_date:
            return False
        from datetime import date
        return date.today() >= self.next_maintenance_date
    
    @property
    def days_until_maintenance(self) -> int:
        """Get days until next maintenance."""
        if not self.next_maintenance_date:
            return -1
        from datetime import date
        delta = self.next_maintenance_date - date.today()
        return delta.days


class AssetAssignment(BareBaseModel):
    """Asset assignment history model."""
    __tablename__ = "asset_assignments"
    
    asset_id = Column(Integer, ForeignKey("assets.id"), nullable=False)
    employee_id = Column(Integer, ForeignKey("employees.id"), nullable=False)
    assigned_by_employee_id = Column(Integer, ForeignKey("employees.id"), nullable=False)
    
    # Assignment details
    assignment_date = Column(Date, nullable=False)
    expected_return_date = Column(Date, nullable=True)
    actual_return_date = Column(Date, nullable=True)
    assignment_reason = Column(String(500), nullable=True)
    return_reason = Column(String(500), nullable=True)
    
    # Asset condition at assignment/return
    condition_at_assignment = Column(Enum(AssetCondition), nullable=False)
    condition_at_return = Column(Enum(AssetCondition), nullable=True)
    
    # Status
    is_active = Column(Boolean, default=True)
    
    # Notes
    assignment_notes = Column(Text, nullable=True)
    return_notes = Column(Text, nullable=True)
    
    # Relationships
    asset = relationship("Asset", back_populates="assignment_history")
    employee = relationship("Employee", foreign_keys=[employee_id], back_populates="asset_assignments")
    assigned_by = relationship("Employee", foreign_keys=[assigned_by_employee_id])
    
    def __repr__(self) -> str:
        return f"<AssetAssignment(id={self.id}, asset_id={self.asset_id}, employee_id={self.employee_id})>"


class AssetMaintenance(BareBaseModel):
    """Asset maintenance records model."""
    __tablename__ = "asset_maintenance"
    
    asset_id = Column(Integer, ForeignKey("assets.id"), nullable=False)
    performed_by_employee_id = Column(Integer, ForeignKey("employees.id"), nullable=True)
    vendor_name = Column(String(255), nullable=True)  # External maintenance vendor
    
    # Maintenance details
    maintenance_type = Column(String(100), nullable=False)  # preventive, corrective, emergency
    description = Column(Text, nullable=False)
    maintenance_date = Column(Date, nullable=False)
    scheduled_date = Column(Date, nullable=True)
    completion_date = Column(Date, nullable=True)
    
    # Cost and time
    labor_hours = Column(Numeric(8, 2), nullable=True)
    labor_cost = Column(Numeric(12, 2), nullable=True)
    parts_cost = Column(Numeric(12, 2), nullable=True)
    total_cost = Column(Numeric(12, 2), nullable=True)
    currency = Column(String(3), default="VND")
    
    # Condition before/after
    condition_before = Column(Enum(AssetCondition), nullable=False)
    condition_after = Column(Enum(AssetCondition), nullable=False)
    
    # Status
    status = Column(String(50), default="completed")  # scheduled, in_progress, completed, cancelled
    
    # Documentation
    maintenance_notes = Column(Text, nullable=True)
    parts_replaced = Column(Text, nullable=True)  # JSON string of parts
    attachments = Column(Text, nullable=True)  # JSON string of file URLs
    
    # Next maintenance
    next_maintenance_date = Column(Date, nullable=True)
    next_maintenance_type = Column(String(100), nullable=True)
    
    # Relationships
    asset = relationship("Asset", back_populates="maintenance_records")
    performed_by = relationship("Employee", foreign_keys=[performed_by_employee_id])
    
    def __repr__(self) -> str:
        return f"<AssetMaintenance(id={self.id}, asset_id={self.asset_id}, type='{self.maintenance_type}')>"
