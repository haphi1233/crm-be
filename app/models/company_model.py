"""
Company model for organizational hierarchy.
"""
from sqlalchemy import Column, String, Text, Boolean, DateTime, Integer
from sqlalchemy.orm import relationship

from app.common.base_model import BareBaseModel


class Company(BareBaseModel):
    """Company model for managing organizational structure."""
    __tablename__ = "companies"
    
    name = Column(String(255), nullable=False, index=True)
    code = Column(String(50), unique=True, nullable=False, index=True)  # Company code
    description = Column(Text, nullable=True)
    industry = Column(String(100), nullable=True)  # Industry type (e.g., "Beverage", "Food")
    address = Column(Text, nullable=True)
    phone = Column(String(20), nullable=True)
    email = Column(String(255), nullable=True)
    website = Column(String(255), nullable=True)
    tax_code = Column(String(50), nullable=True)  # Tax identification number
    registration_number = Column(String(100), nullable=True)  # Business registration number
    
    # Business info
    established_date = Column(DateTime, nullable=True)
    legal_form = Column(String(100), nullable=True)  # LLC, Corp, etc.
    employee_count = Column(Integer, nullable=True)
    annual_revenue = Column(String(100), nullable=True)
    
    # Beverage market specific
    market_segment = Column(String(100), nullable=True)  # Premium, Mass market, etc.
    target_market = Column(String(255), nullable=True)  # Target demographics
    distribution_channels = Column(Text, nullable=True)  # JSON of distribution channels
    
    # Status
    is_active = Column(Boolean, default=True)
    is_parent_company = Column(Boolean, default=False)  # True if this is a parent company
    parent_company_id = Column(Integer, nullable=True)  # For multi-company groups
    
    # Relationships
    departments = relationship("Department", back_populates="company")
    employees = relationship("Employee", back_populates="company")
    asset_categories = relationship("AssetCategory", back_populates="company")
    assets = relationship("Asset", back_populates="company")
    task_categories = relationship("TaskCategory", back_populates="company")
    tasks = relationship("Task", back_populates="company")

    def __repr__(self) -> str:
        return f"<Company(id={self.id}, name='{self.name}', code='{self.code}')>"
