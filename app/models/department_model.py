"""
Department model for organizational hierarchy.
"""
from sqlalchemy import Column, String, Text, Boolean, Integer, ForeignKey, Numeric
from sqlalchemy.orm import relationship

from app.common.base_model import BareBaseModel


class Department(BareBaseModel):
    """Department model for managing organizational departments."""
    __tablename__ = "departments"
    
    name = Column(String(255), nullable=False, index=True)
    code = Column(String(50), nullable=False, index=True)  # Department code
    description = Column(Text, nullable=True)
    
    # Hierarchy
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False)
    parent_department_id = Column(Integer, ForeignKey("departments.id"), nullable=True)
    level = Column(Integer, default=1)  # Department level in hierarchy
    department_path = Column(String(500), nullable=True)  # Hierarchical path like "1/2/3"
    
    # Department info
    manager_employee_id = Column(Integer, nullable=True)  # Manager of this department
    cost_center = Column(String(50), nullable=True)  # Cost center code
    budget = Column(Numeric(15, 2), nullable=True)  # Department budget
    
    # Contact info
    phone = Column(String(20), nullable=True)
    email = Column(String(255), nullable=True)
    location = Column(String(255), nullable=True)  # Physical location/floor
    
    # Status
    is_active = Column(Boolean, default=True)
    
    # Business function for beverage industry
    function_type = Column(String(100), nullable=True)  # "Sales", "Marketing", "Production", "R&D", "Quality", "Supply Chain"
    responsibilities = Column(Text, nullable=True)  # JSON string of responsibilities
    kpi_targets = Column(Text, nullable=True)  # JSON string of KPI targets
    
    # Relationships
    company = relationship("Company", back_populates="departments")
    parent_department = relationship("Department", remote_side="Department.id", back_populates="sub_departments")
    sub_departments = relationship("Department", back_populates="parent_department")
    employees = relationship("Employee", back_populates="department")
    assets = relationship("Asset", back_populates="department")
    tasks = relationship("Task", back_populates="department")
    
    def __repr__(self) -> str:
        return f"<Department(id={self.id}, name='{self.name}', code='{self.code}', company_id={self.company_id})>"
    
    @property
    def full_path(self) -> str:
        """Get full department path including company name."""
        if self.company and self.department_path:
            return f"{self.company.name} / {self.name}"
        return self.name if self.name else ""
    
    def get_all_subdepartments(self) -> list:
        """Get all subdepartments recursively."""
        subdepartments = []
        for subdept in self.sub_departments:
            subdepartments.append(subdept)
            subdepartments.extend(subdept.get_all_subdepartments())
        return subdepartments
    
    def get_employee_count(self) -> int:
        """Get total number of employees in this department including subdepartments."""
        count = len(self.employees)
        for subdept in self.sub_departments:
            count += subdept.get_employee_count()
        return count
