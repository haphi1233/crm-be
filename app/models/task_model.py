"""
Task management models for employee-based task tracking.
"""
from sqlalchemy import Column, String, Text, Boolean, Integer, ForeignKey, DateTime, Date, Enum
from sqlalchemy.orm import relationship
from enum import Enum as PyEnum

from app.common.base_model import BareBaseModel


class TaskStatus(PyEnum):
    """Task status enumeration."""
    TODO = "todo"
    IN_PROGRESS = "in_progress" 
    ON_HOLD = "on_hold"
    REVIEW = "review"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class TaskPriority(PyEnum):
    """Task priority enumeration."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"
    CRITICAL = "critical"


class TaskType(PyEnum):
    """Task type enumeration."""
    GENERAL = "general"
    REGULAR = "regular"
    PROJECT = "project"
    MAINTENANCE = "maintenance"
    SALES = "sales"
    MARKETING = "marketing"
    SUPPORT = "support"
    ADMINISTRATIVE = "administrative"


class TaskCategory(BareBaseModel):
    """Task category model for organizing tasks."""
    __tablename__ = "task_categories"
    
    name = Column(String(255), nullable=False, index=True)
    code = Column(String(50), unique=True, nullable=False, index=True)
    description = Column(Text, nullable=True)
    color = Column(String(7), nullable=True)  # Hex color code
    parent_category_id = Column(Integer, ForeignKey("task_categories.id"), nullable=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False)
    
    # Category settings
    default_priority = Column(Enum(TaskPriority), default=TaskPriority.MEDIUM)
    requires_approval = Column(Boolean, default=False)
    auto_assign_department_id = Column(Integer, ForeignKey("departments.id"), nullable=True)
    estimated_hours = Column(Integer, nullable=True)  # Default estimated hours
    
    # Relationships
    company = relationship("Company", back_populates="task_categories")
    parent_category = relationship("TaskCategory", remote_side="TaskCategory.id", back_populates="subcategories")
    subcategories = relationship("TaskCategory", back_populates="parent_category")
    auto_assign_department = relationship("Department")
    tasks = relationship("Task", back_populates="category")
    
    def __repr__(self) -> str:
        return f"<TaskCategory(id={self.id}, name='{self.name}', code='{self.code}')>"


class Task(BareBaseModel):
    """Task model for employee assignments."""
    __tablename__ = "tasks"
    
    # Basic info
    title = Column(String(255), nullable=False, index=True)
    description = Column(Text, nullable=True)
    task_number = Column(String(50), unique=True, nullable=False, index=True)  # Auto-generated task number
    category_id = Column(Integer, ForeignKey("task_categories.id"), nullable=False)
    
    # Assignment
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False)
    assigned_to_employee_id = Column(Integer, ForeignKey("employees.id"), nullable=True)
    created_by_employee_id = Column(Integer, ForeignKey("employees.id"), nullable=False)
    department_id = Column(Integer, ForeignKey("departments.id"), nullable=True)
    
    # Task properties
    task_type = Column(Enum(TaskType), default=TaskType.REGULAR, nullable=False)
    priority = Column(Enum(TaskPriority), default=TaskPriority.MEDIUM, nullable=False)
    status = Column(Enum(TaskStatus), default=TaskStatus.TODO, nullable=False)
    
    # Dates
    start_date = Column(Date, nullable=True)
    due_date = Column(Date, nullable=True)
    completed_date = Column(DateTime, nullable=True)
    
    # Time tracking
    estimated_hours = Column(Integer, nullable=True)
    actual_hours = Column(Integer, nullable=True)
    
    # Progress
    progress_percentage = Column(Integer, default=0)  # 0-100
    
    # Location/Context
    location = Column(String(500), nullable=True)
    related_asset_id = Column(Integer, ForeignKey("assets.id"), nullable=True)  # Link to related asset
    
    # Parent task (for subtasks)
    parent_task_id = Column(Integer, ForeignKey("tasks.id"), nullable=True)
    
    # Additional info
    tags = Column(Text, nullable=True)  # JSON array of tags
    attachments = Column(Text, nullable=True)  # JSON array of file URLs
    is_recurring = Column(Boolean, default=False)
    recurrence_pattern = Column(String(100), nullable=True)  # daily, weekly, monthly, etc.
    next_recurrence_date = Column(Date, nullable=True)
    
    # Approval workflow
    requires_approval = Column(Boolean, default=False)
    approved_by_employee_id = Column(Integer, ForeignKey("employees.id"), nullable=True)
    approved_date = Column(DateTime, nullable=True)
    approval_notes = Column(Text, nullable=True)
    
    # Relationships
    category = relationship("TaskCategory", back_populates="tasks")
    company = relationship("Company", back_populates="tasks")
    assigned_to = relationship("Employee", foreign_keys=[assigned_to_employee_id], back_populates="assigned_tasks")
    created_by = relationship("Employee", foreign_keys=[created_by_employee_id], back_populates="created_tasks")
    approved_by = relationship("Employee", foreign_keys=[approved_by_employee_id])
    department = relationship("Department", back_populates="tasks")
    related_asset = relationship("Asset")
    parent_task = relationship("Task", remote_side="Task.id", back_populates="subtasks")
    subtasks = relationship("Task", back_populates="parent_task")
    assignments = relationship("TaskAssignment", back_populates="task", cascade="all, delete-orphan")
    comments = relationship("TaskComment", back_populates="task", cascade="all, delete-orphan")
    time_logs = relationship("TaskTimeLog", back_populates="task", cascade="all, delete-orphan")
    
    def __repr__(self) -> str:
        return f"<Task(id={self.id}, number='{self.task_number}', title='{self.title}')>"
    
    @property
    def is_overdue(self) -> bool:
        """Check if task is overdue."""
        if not self.due_date or self.status == TaskStatus.COMPLETED:
            return False
        from datetime import date
        return date.today() > self.due_date
    
    @property
    def days_until_due(self) -> int:
        """Get days until due date."""
        if not self.due_date:
            return -1
        from datetime import date
        delta = self.due_date - date.today()
        return delta.days


class TaskAssignment(BareBaseModel):
    """Task assignment history model."""
    __tablename__ = "task_assignments"
    
    task_id = Column(Integer, ForeignKey("tasks.id"), nullable=False)
    employee_id = Column(Integer, ForeignKey("employees.id"), nullable=False)
    assigned_by_employee_id = Column(Integer, ForeignKey("employees.id"), nullable=False)
    
    # Assignment details
    assignment_date = Column(DateTime, nullable=False)
    start_date = Column(Date, nullable=True)
    end_date = Column(Date, nullable=True)
    assignment_reason = Column(String(500), nullable=True)
    
    # Status
    is_active = Column(Boolean, default=True)
    completion_percentage = Column(Integer, default=0)
    
    # Notes
    assignment_notes = Column(Text, nullable=True)
    completion_notes = Column(Text, nullable=True)
    
    # Relationships
    task = relationship("Task", back_populates="assignments")
    employee = relationship("Employee", foreign_keys=[employee_id], back_populates="task_assignments")
    assigned_by = relationship("Employee", foreign_keys=[assigned_by_employee_id])
    
    def __repr__(self) -> str:
        return f"<TaskAssignment(id={self.id}, task_id={self.task_id}, employee_id={self.employee_id})>"


class TaskComment(BareBaseModel):
    """Task comments and updates model."""
    __tablename__ = "task_comments"
    
    task_id = Column(Integer, ForeignKey("tasks.id"), nullable=False)
    employee_id = Column(Integer, ForeignKey("employees.id"), nullable=False)
    
    # Comment details
    comment = Column(Text, nullable=False)
    comment_type = Column(String(50), default="comment")  # comment, status_update, progress_update
    
    # Progress update (if applicable)
    old_status = Column(Enum(TaskStatus), nullable=True)
    new_status = Column(Enum(TaskStatus), nullable=True)
    old_progress = Column(Integer, nullable=True)
    new_progress = Column(Integer, nullable=True)
    
    # Attachments
    attachments = Column(Text, nullable=True)  # JSON array of file URLs
    
    # Relationships
    task = relationship("Task", back_populates="comments")
    employee = relationship("Employee", back_populates="task_comments")
    
    def __repr__(self) -> str:
        return f"<TaskComment(id={self.id}, task_id={self.task_id}, type='{self.comment_type}')>"


class TaskTimeLog(BareBaseModel):
    """Task time logging model."""
    __tablename__ = "task_time_logs"
    
    task_id = Column(Integer, ForeignKey("tasks.id"), nullable=False)
    employee_id = Column(Integer, ForeignKey("employees.id"), nullable=False)
    
    # Time details
    start_time = Column(DateTime, nullable=False)
    end_time = Column(DateTime, nullable=True)
    duration_minutes = Column(Integer, nullable=True)  # Calculated duration in minutes
    
    # Work details
    description = Column(Text, nullable=True)
    work_type = Column(String(100), nullable=True)  # development, testing, meeting, research, etc.
    
    # Location
    work_location = Column(String(255), nullable=True)  # office, home, client_site, etc.
    
    # Billable status (for client work)
    is_billable = Column(Boolean, default=True)
    hourly_rate = Column(Integer, nullable=True)  # Rate per hour
    
    # Relationships
    task = relationship("Task", back_populates="time_logs")
    employee = relationship("Employee", back_populates="task_time_logs")
    
    def __repr__(self) -> str:
        return f"<TaskTimeLog(id={self.id}, task_id={self.task_id}, duration={self.duration_minutes}min)>"
