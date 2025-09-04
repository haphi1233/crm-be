"""
Task Management Schemas for API requests and responses.
"""
from datetime import datetime, date
from typing import Optional, List
from decimal import Decimal
from pydantic import BaseModel, Field
from enum import Enum


class TaskStatus(str, Enum):
    """Task status enumeration."""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    ON_HOLD = "on_hold"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    APPROVED = "approved"
    REJECTED = "rejected"


class TaskPriority(str, Enum):
    """Task priority enumeration."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"
    CRITICAL = "critical"


class TaskType(str, Enum):
    """Task type enumeration."""
    GENERAL = "general"
    REGULAR = "regular"
    PROJECT = "project"
    MAINTENANCE = "maintenance"
    SALES = "sales"
    MARKETING = "marketing"
    SUPPORT = "support"
    ADMINISTRATIVE = "administrative"


class TaskCategoryResponse(BaseModel):
    """Task category response schema."""
    id: int
    name: str
    description: Optional[str] = None
    company_id: int
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class TaskCategoryCreateRequest(BaseModel):
    """Task category creation request schema."""
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    company_id: int = Field(..., gt=0)


class TaskCreateRequest(BaseModel):
    """Task creation request schema."""
    title: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=2000)
    category_id: int = Field(..., gt=0)
    company_id: int = Field(..., gt=0)
    department_id: Optional[int] = Field(None, gt=0)
    priority: TaskPriority = TaskPriority.MEDIUM
    task_type: Optional[TaskType] = TaskType.GENERAL
    due_date: Optional[date] = None
    estimated_hours: Optional[Decimal] = Field(None, ge=0)
    asset_id: Optional[int] = Field(None, gt=0)
    assigned_to_employee_id: Optional[int] = Field(None, gt=0)
    requires_approval: Optional[bool] = False
    is_recurring: Optional[bool] = False
    recurring_pattern: Optional[str] = Field(None, max_length=50)


class TaskUpdateRequest(BaseModel):
    """Task update request schema."""
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=2000)
    priority: Optional[TaskPriority] = None
    due_date: Optional[date] = None
    estimated_hours: Optional[Decimal] = Field(None, ge=0)
    requires_approval: Optional[bool] = None
    is_recurring: Optional[bool] = None
    recurring_pattern: Optional[str] = Field(None, max_length=50)


class TaskResponse(BaseModel):
    """Task response schema."""
    id: int
    title: str
    description: Optional[str] = None
    category_id: int
    category: Optional[TaskCategoryResponse] = None
    company_id: int
    department_id: Optional[int] = None
    priority: TaskPriority
    task_type: TaskType
    status: TaskStatus
    due_date: Optional[date] = None
    estimated_hours: Optional[Decimal] = None
    actual_hours: Optional[Decimal] = None
    asset_id: Optional[int] = None
    created_by_employee_id: int
    assigned_to_employee_id: Optional[int] = None
    approved_by_employee_id: Optional[int] = None
    requires_approval: bool
    is_recurring: bool
    recurring_pattern: Optional[str] = None
    parent_task_id: Optional[int] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    approved_at: Optional[datetime] = None
    completion_notes: Optional[str] = None
    approval_notes: Optional[str] = None
    rejection_notes: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class TaskAssignmentCreateRequest(BaseModel):
    """Task assignment creation request schema."""
    task_id: int = Field(..., gt=0)
    assigned_to_employee_id: int = Field(..., gt=0)
    notes: Optional[str] = Field(None, max_length=500)


class TaskAssignmentResponse(BaseModel):
    """Task assignment response schema."""
    id: int
    task_id: int
    task: Optional[TaskResponse] = None
    assigned_to_employee_id: int
    assigned_by_employee_id: int
    assigned_at: datetime
    unassigned_at: Optional[datetime] = None
    unassignment_reason: Optional[str] = None
    notes: Optional[str] = None

    class Config:
        from_attributes = True


class TaskCommentCreateRequest(BaseModel):
    """Task comment creation request schema."""
    task_id: int = Field(..., gt=0)
    comment: str = Field(..., min_length=1, max_length=2000)
    is_internal: Optional[bool] = False


class TaskCommentResponse(BaseModel):
    """Task comment response schema."""
    id: int
    task_id: int
    employee_id: int
    comment: str
    is_internal: bool
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class TaskTimeLogCreateRequest(BaseModel):
    """Task time log creation request schema."""
    task_id: int = Field(..., gt=0)
    hours_worked: Decimal = Field(..., gt=0, le=24)
    date_worked: date
    description: Optional[str] = Field(None, max_length=500)


class TaskTimeLogResponse(BaseModel):
    """Task time log response schema."""
    id: int
    task_id: int
    employee_id: int
    hours_worked: Decimal
    date_worked: date
    description: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class TaskFilterRequest(BaseModel):
    """Task filter request schema."""
    status: Optional[TaskStatus] = None
    priority: Optional[TaskPriority] = None
    task_type: Optional[TaskType] = None
    category_id: Optional[int] = Field(None, gt=0)
    company_id: Optional[int] = Field(None, gt=0)
    department_id: Optional[int] = Field(None, gt=0)
    assigned_employee_id: Optional[int] = Field(None, gt=0)
    created_by_employee_id: Optional[int] = Field(None, gt=0)
    asset_id: Optional[int] = Field(None, gt=0)
    due_date_from: Optional[date] = None
    due_date_to: Optional[date] = None
    overdue_only: bool = False
    search: Optional[str] = Field(None, max_length=200)
    page: int = Field(1, ge=1)
    page_size: int = Field(50, ge=1, le=100)


class TaskStatisticsResponse(BaseModel):
    """Task statistics response schema."""
    total_tasks: int
    pending_tasks: int
    assigned_tasks: int
    in_progress_tasks: int
    completed_tasks: int
    overdue_tasks: int
    tasks_due_this_week: int
    tasks_by_priority: dict
    tasks_by_category: dict
    tasks_by_employee: dict
    average_completion_time_hours: Optional[Decimal] = None
    total_logged_hours: Optional[Decimal] = None


class TaskListResponse(BaseModel):
    """Paginated task list response schema."""
    tasks: List[TaskResponse]
    total_count: int
    page: int
    page_size: int
    total_pages: int


class TaskAssignmentListResponse(BaseModel):
    """Paginated task assignment list response schema."""
    assignments: List[TaskAssignmentResponse]
    total_count: int
    page: int
    page_size: int
    total_pages: int


class TaskCommentListResponse(BaseModel):
    """Paginated task comment list response schema."""
    comments: List[TaskCommentResponse]
    total_count: int
    page: int
    page_size: int
    total_pages: int


class TaskTimeLogListResponse(BaseModel):
    """Paginated task time log list response schema."""
    time_logs: List[TaskTimeLogResponse]
    total_count: int
    page: int
    page_size: int
    total_pages: int


class TaskActionRequest(BaseModel):
    """Generic task action request schema."""
    notes: Optional[str] = Field(None, max_length=1000)


class TaskDelegationRequest(BaseModel):
    """Task delegation request schema."""
    delegate_to_employee_id: int = Field(..., gt=0)
    notes: Optional[str] = Field(None, max_length=500)


class TaskBulkActionRequest(BaseModel):
    """Bulk task action request schema."""
    task_ids: List[int] = Field(..., min_items=1, max_items=100)
    action: str = Field(..., pattern="^(assign|complete|cancel|prioritize)$")
    assigned_to_employee_id: Optional[int] = Field(None, gt=0)
    priority: Optional[TaskPriority] = None
    notes: Optional[str] = Field(None, max_length=1000)


class TaskBulkActionResponse(BaseModel):
    """Bulk task action response schema."""
    success_count: int
    failure_count: int
    successful_task_ids: List[int]
    failed_task_ids: List[int]
    errors: List[str]


class RecurringTaskResponse(BaseModel):
    """Recurring task response schema."""
    parent_task: TaskResponse
    child_tasks: List[TaskResponse]
    next_due_date: Optional[date] = None


class TaskDashboardResponse(BaseModel):
    """Task dashboard response schema."""
    my_tasks: TaskStatisticsResponse
    team_tasks: Optional[TaskStatisticsResponse] = None
    department_tasks: Optional[TaskStatisticsResponse] = None
    company_tasks: Optional[TaskStatisticsResponse] = None
    recent_tasks: List[TaskResponse]
    overdue_tasks: List[TaskResponse]
    tasks_due_soon: List[TaskResponse]
