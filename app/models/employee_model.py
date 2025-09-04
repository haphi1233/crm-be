"""
Employee model for organizational hierarchy.
"""
from sqlalchemy import Column, String, Text, Boolean, Integer, ForeignKey, DateTime, Date, Numeric
from sqlalchemy.orm import relationship

from app.common.base_model import BareBaseModel


class Employee(BareBaseModel):
    """Employee model for managing organizational employees."""
    __tablename__ = "employees"
    
    # Basic info
    employee_code = Column(String(50), unique=True, nullable=False, index=True)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    full_name = Column(String(255), nullable=False, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    phone = Column(String(20), nullable=True)
    
    # Organization hierarchy
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False)
    department_id = Column(Integer, ForeignKey("departments.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)  # Link to user account
    
    # Position info
    position = Column(String(255), nullable=False)  # Job title
    job_level = Column(String(50), nullable=True)  # Junior, Senior, Manager, Director, etc.
    employment_type = Column(String(50), nullable=True)  # Full-time, Part-time, Contract, Intern
    direct_manager_id = Column(Integer, ForeignKey("employees.id"), nullable=True)
    
    # Employment dates
    hire_date = Column(Date, nullable=False)
    probation_end_date = Column(Date, nullable=True)
    contract_end_date = Column(Date, nullable=True)
    termination_date = Column(Date, nullable=True)
    
    # Compensation
    salary = Column(Numeric(15, 2), nullable=True)
    salary_currency = Column(String(3), default="VND")
    
    # Personal info
    date_of_birth = Column(Date, nullable=True)
    gender = Column(String(10), nullable=True)
    nationality = Column(String(50), nullable=True)
    id_number = Column(String(20), nullable=True)  # National ID number
    address = Column(Text, nullable=True)
    emergency_contact = Column(Text, nullable=True)  # JSON string
    
    # Work info
    work_location = Column(String(255), nullable=True)
    work_schedule = Column(String(100), nullable=True)  # Standard, Shift, Flexible
    skills = Column(Text, nullable=True)  # JSON string of skills
    certifications = Column(Text, nullable=True)  # JSON string of certifications
    
    # Status
    is_active = Column(Boolean, default=True)
    is_manager = Column(Boolean, default=False)
    
    # Beverage industry specific fields
    sales_territory = Column(String(255), nullable=True)  # For sales staff
    product_expertise = Column(Text, nullable=True)  # JSON string of product knowledge
    customer_portfolio = Column(Text, nullable=True)  # JSON string of assigned customers
    performance_metrics = Column(Text, nullable=True)  # JSON string of KPIs
    
    # Relationships
    company = relationship("Company", back_populates="employees")
    department = relationship("Department", back_populates="employees")
    manager = relationship("Employee", remote_side=[id], back_populates="direct_reports")
    direct_reports = relationship("Employee", back_populates="manager")
    user = relationship("User", back_populates="employee", uselist=False)
    
    # Asset relationships
    assigned_assets = relationship("Asset", foreign_keys="Asset.assigned_employee_id", back_populates="assigned_employee")
    asset_assignments = relationship("AssetAssignment", foreign_keys="AssetAssignment.employee_id", back_populates="employee")
    
    # Task relationships
    assigned_tasks = relationship("Task", foreign_keys="Task.assigned_to_employee_id", back_populates="assigned_to")
    created_tasks = relationship("Task", foreign_keys="Task.created_by_employee_id", back_populates="created_by")
    task_assignments = relationship("TaskAssignment", foreign_keys="TaskAssignment.employee_id", back_populates="employee")
    task_comments = relationship("TaskComment", back_populates="employee")
    task_time_logs = relationship("TaskTimeLog", back_populates="employee")
    
    def __repr__(self) -> str:
        return f"<Employee(id={self.id}, code='{self.employee_code}', name='{self.full_name}')>"
    
    @property
    def display_name(self) -> str:
        """Get display name for employee."""
        return f"{self.full_name} ({self.employee_code})"
    
    @property
    def organization_path(self) -> str:
        """Get full organizational path."""
        if self.company and self.department:
            return f"{self.company.name} / {self.department.name} / {self.full_name}"
        return self.full_name
    
    def get_all_subordinates(self) -> list:
        """Get all subordinates recursively."""
        subordinates = []
        for subordinate in self.direct_reports:
            if subordinate.is_active:
                subordinates.append(subordinate)
                subordinates.extend(subordinate.get_all_subordinates())
        return subordinates
    
    def is_manager_of(self, employee) -> bool:
        """Check if this employee is a manager of another employee."""
        if not employee:
            return False
        
        # Check direct management
        if employee.direct_manager_id == self.id:
            return True
        
        # Check indirect management through hierarchy
        manager = employee.direct_manager
        while manager:
            if manager.id == self.id:
                return True
            manager = manager.direct_manager
        
        return False
    
    def get_management_level(self) -> int:
        """Get management level (0 = individual contributor, 1+ = manager levels)."""
        level = 0
        manager = self.direct_manager
        while manager:
            level += 1
            manager = manager.direct_manager
        return level
