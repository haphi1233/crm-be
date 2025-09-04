"""
Task Management API Routes with employee-based permissions.
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, Query, Path, Body, HTTPException
from sqlalchemy.orm import Session

from app.controllers.task_controller import TaskController
from app.core.database import get_db
from app.core.auth_utils import get_current_user
from app.core.authorization import require_admin_or_higher
from app.models.user_model import User
from app.models.task_model import TaskStatus, TaskPriority, TaskType
from app.schemas.task_schema import (
    TaskCreateRequest, TaskUpdateRequest, TaskResponse,
    TaskAssignmentCreateRequest, TaskAssignmentResponse,
    TaskCommentCreateRequest, TaskCommentResponse,
    TaskTimeLogCreateRequest, TaskTimeLogResponse,
    TaskCategoryCreateRequest, TaskCategoryResponse,
    TaskFilterRequest, TaskListResponse,
    TaskStatisticsResponse, TaskActionRequest,
    TaskDelegationRequest, TaskDashboardResponse
)

router = APIRouter(prefix="/tasks", tags=["Task Management"])


@router.post("/", response_model=TaskResponse)
async def create_task(
    task_data: TaskCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Create a new task."""
    controller = TaskController(db)
    return await controller.create_task(task_data, current_user)


@router.get("/{task_id}", response_model=TaskResponse)
async def get_task(
    task_id: int = Path(..., gt=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get task by ID."""
    controller = TaskController(db)
    return await controller.get_task(task_id, current_user)


@router.put("/{task_id}", response_model=TaskResponse)
async def update_task(
    task_id: int = Path(..., gt=0),
    task_data: TaskUpdateRequest = Body(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Update task information."""
    controller = TaskController(db)
    return await controller.update_task(task_id, task_data, current_user)


@router.post("/assign", response_model=TaskAssignmentResponse)
async def assign_task(
    assignment_data: TaskAssignmentCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Assign a task to an employee."""
    controller = TaskController(db)
    return await controller.assign_task(assignment_data, current_user)


@router.post("/{task_id}/delegate", response_model=TaskAssignmentResponse)
async def delegate_task(
    task_id: int = Path(..., gt=0),
    delegation_data: TaskDelegationRequest = Body(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Delegate a task to another employee."""
    controller = TaskController(db)
    return await controller.delegate_task(task_id, delegation_data, current_user)


@router.post("/{task_id}/start", response_model=TaskResponse)
async def start_task(
    task_id: int = Path(..., gt=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Start working on a task."""
    controller = TaskController(db)
    return await controller.start_task(task_id, current_user)


@router.post("/{task_id}/complete", response_model=TaskResponse)
async def complete_task(
    task_id: int = Path(..., gt=0),
    action_data: TaskActionRequest = Body(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Mark a task as completed."""
    controller = TaskController(db)
    return await controller.complete_task(task_id, action_data, current_user)


@router.post("/{task_id}/approve", response_model=TaskResponse)
async def approve_task(
    task_id: int = Path(..., gt=0),
    action_data: TaskActionRequest = Body(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Approve a completed task."""
    controller = TaskController(db)
    return await controller.approve_task(task_id, action_data, current_user)


@router.post("/{task_id}/reject", response_model=TaskResponse)
async def reject_task(
    task_id: int = Path(..., gt=0),
    action_data: TaskActionRequest = Body(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Reject a completed task."""
    controller = TaskController(db)
    return await controller.reject_task(task_id, action_data, current_user)


@router.post("/comments", response_model=TaskCommentResponse)
async def add_task_comment(
    comment_data: TaskCommentCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Add a comment to a task."""
    controller = TaskController(db)
    return await controller.add_comment(comment_data, current_user)


@router.post("/time-logs", response_model=TaskTimeLogResponse)
async def log_task_time(
    time_log_data: TaskTimeLogCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Log time spent on a task."""
    controller = TaskController(db)
    return await controller.log_time(time_log_data, current_user)


@router.get("/employee/{employee_id}", response_model=TaskListResponse)
async def get_employee_tasks(
    employee_id: int = Path(..., gt=0),
    status: Optional[TaskStatus] = Query(None),
    priority: Optional[TaskPriority] = Query(None),
    task_type: Optional[TaskType] = Query(None),
    category_id: Optional[int] = Query(None, gt=0),
    department_id: Optional[int] = Query(None, gt=0),
    due_date_from: Optional[str] = Query(None),  # ISO date string
    due_date_to: Optional[str] = Query(None),  # ISO date string
    overdue_only: bool = Query(False),
    search: Optional[str] = Query(None, max_length=200),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get tasks assigned to or created by an employee."""
    from datetime import date
    
    # Parse date strings
    due_date_from_parsed = None
    due_date_to_parsed = None
    if due_date_from:
        try:
            due_date_from_parsed = date.fromisoformat(due_date_from)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid due_date_from format. Use YYYY-MM-DD")
    
    if due_date_to:
        try:
            due_date_to_parsed = date.fromisoformat(due_date_to)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid due_date_to format. Use YYYY-MM-DD")
    
    filter_request = TaskFilterRequest(
        status=status,
        priority=priority,
        task_type=task_type,
        category_id=category_id,
        department_id=department_id,
        due_date_from=due_date_from_parsed,
        due_date_to=due_date_to_parsed,
        overdue_only=overdue_only,
        search=search,
        page=page,
        page_size=page_size
    )
    
    controller = TaskController(db)
    return await controller.get_employee_tasks(employee_id, filter_request, current_user)


@router.get("/my/tasks", response_model=TaskListResponse)
async def get_my_tasks(
    status: Optional[TaskStatus] = Query(None),
    priority: Optional[TaskPriority] = Query(None),
    task_type: Optional[TaskType] = Query(None),
    category_id: Optional[int] = Query(None, gt=0),
    due_date_from: Optional[str] = Query(None),  # ISO date string
    due_date_to: Optional[str] = Query(None),  # ISO date string
    overdue_only: bool = Query(False),
    search: Optional[str] = Query(None, max_length=200),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get tasks for the current user."""
    from datetime import date
    
    # Parse date strings
    due_date_from_parsed = None
    due_date_to_parsed = None
    if due_date_from:
        try:
            due_date_from_parsed = date.fromisoformat(due_date_from)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid due_date_from format. Use YYYY-MM-DD")
    
    if due_date_to:
        try:
            due_date_to_parsed = date.fromisoformat(due_date_to)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid due_date_to format. Use YYYY-MM-DD")
    
    filter_request = TaskFilterRequest(
        status=status,
        priority=priority,
        task_type=task_type,
        category_id=category_id,
        due_date_from=due_date_from_parsed,
        due_date_to=due_date_to_parsed,
        overdue_only=overdue_only,
        search=search,
        page=page,
        page_size=page_size
    )
    
    controller = TaskController(db)
    return await controller.get_my_tasks(filter_request, current_user)


@router.get("/overdue", response_model=List[TaskResponse])
async def get_overdue_tasks(
    company_id: Optional[int] = Query(None, gt=0),
    department_id: Optional[int] = Query(None, gt=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get overdue tasks."""
    controller = TaskController(db)
    return await controller.get_overdue_tasks(company_id, department_id, current_user)


@router.get("/due-soon", response_model=List[TaskResponse])
async def get_tasks_due_soon(
    days_ahead: int = Query(7, ge=1, le=365),
    company_id: Optional[int] = Query(None, gt=0),
    department_id: Optional[int] = Query(None, gt=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get tasks due within specified days."""
    controller = TaskController(db)
    return await controller.get_tasks_due_soon(days_ahead, company_id, department_id, current_user)


@router.get("/{task_id}/comments", response_model=List[TaskCommentResponse])
async def get_task_comments(
    task_id: int = Path(..., gt=0),
    include_internal: bool = Query(False),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get comments for a task."""
    controller = TaskController(db)
    return await controller.get_task_comments(task_id, include_internal, current_user)


@router.get("/{task_id}/time-logs", response_model=List[TaskTimeLogResponse])
async def get_task_time_logs(
    task_id: int = Path(..., gt=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get time logs for a task."""
    controller = TaskController(db)
    return await controller.get_task_time_logs(task_id, current_user)


@router.get("/statistics/overview", response_model=TaskStatisticsResponse)
async def get_task_statistics(
    company_id: Optional[int] = Query(None, gt=0),
    department_id: Optional[int] = Query(None, gt=0),
    employee_id: Optional[int] = Query(None, gt=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get task statistics by scope."""
    controller = TaskController(db)
    return await controller.get_task_statistics(company_id, department_id, employee_id, current_user)


@router.get("/dashboard", response_model=TaskDashboardResponse)
async def get_task_dashboard(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get task dashboard for the current user."""
    controller = TaskController(db)
    return await controller.get_dashboard(current_user)


# Task Category endpoints
@router.post("/categories", response_model=TaskCategoryResponse)
async def create_task_category(
    category_data: TaskCategoryCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin_or_higher)
):
    """Create a new task category (Admin only)."""
    from app.models.task_model import TaskCategory
    
    category = TaskCategory(
        name=category_data.name,
        description=category_data.description,
        company_id=category_data.company_id
    )
    
    db.add(category)
    db.commit()
    db.refresh(category)
    
    return TaskCategoryResponse.from_orm(category)


@router.get("/categories", response_model=List[TaskCategoryResponse])
async def get_task_categories(
    company_id: Optional[int] = Query(None, gt=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get task categories by company."""
    from app.models.task_model import TaskCategory
    
    query = db.query(TaskCategory)
    
    if company_id:
        query = query.filter(TaskCategory.company_id == company_id)
    elif current_user.employee and current_user.employee.company_id:
        query = query.filter(TaskCategory.company_id == current_user.employee.company_id)
    
    categories = query.all()
    return [TaskCategoryResponse.from_orm(category) for category in categories]


@router.get("/categories/{category_id}", response_model=TaskCategoryResponse)
async def get_task_category(
    category_id: int = Path(..., gt=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get task category by ID."""
    from app.models.task_model import TaskCategory
    from app.core.exceptions import NotFoundError
    
    category = db.query(TaskCategory).filter(TaskCategory.id == category_id).first()
    if not category:
        raise NotFoundError("Task category not found")
    
    return TaskCategoryResponse.from_orm(category)


# Company and Department level task endpoints
@router.get("/company/{company_id}", response_model=TaskListResponse)
async def get_company_tasks(
    company_id: int = Path(..., gt=0),
    status: Optional[TaskStatus] = Query(None),
    priority: Optional[TaskPriority] = Query(None),
    task_type: Optional[TaskType] = Query(None),
    category_id: Optional[int] = Query(None, gt=0),
    assigned_employee_id: Optional[int] = Query(None, gt=0),
    due_date_from: Optional[str] = Query(None),
    due_date_to: Optional[str] = Query(None),
    overdue_only: bool = Query(False),
    search: Optional[str] = Query(None, max_length=200),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get tasks by company with filtering and pagination."""
    from datetime import date
    from app.repositories.task_repository import TaskRepository
    
    if not current_user.employee_id:
        raise HTTPException(status_code=403, detail="User must be linked to an employee")
    
    # Parse date strings
    due_date_from_parsed = None
    due_date_to_parsed = None
    if due_date_from:
        try:
            due_date_from_parsed = date.fromisoformat(due_date_from)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid due_date_from format. Use YYYY-MM-DD")
    
    if due_date_to:
        try:
            due_date_to_parsed = date.fromisoformat(due_date_to)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid due_date_to format. Use YYYY-MM-DD")
    
    # Check permissions
    controller = TaskController(db)
    from app.services.organizational_permissions_service import OrganizationalPermissionsService
    permissions_service = OrganizationalPermissionsService(db)
    
    can_view = await permissions_service.can_view_company_tasks(current_user.employee_id, company_id)
    if not can_view:
        raise HTTPException(status_code=403, detail="You don't have permission to view tasks for this company")
    
    # Get tasks using repository
    task_repository = TaskRepository(db)
    tasks, total_count = await task_repository.get_tasks_by_company(
        company_id=company_id,
        status=status,
        priority=priority,
        assigned_employee_id=assigned_employee_id,
        due_date_from=due_date_from_parsed,
        due_date_to=due_date_to_parsed,
        page=page,
        page_size=page_size
    )
    
    return TaskListResponse(
        tasks=[TaskResponse.from_orm(task) for task in tasks],
        total_count=total_count,
        page=page,
        page_size=page_size,
        total_pages=(total_count + page_size - 1) // page_size
    )


@router.get("/department/{department_id}", response_model=TaskListResponse)
async def get_department_tasks(
    department_id: int = Path(..., gt=0),
    status: Optional[TaskStatus] = Query(None),
    priority: Optional[TaskPriority] = Query(None),
    task_type: Optional[TaskType] = Query(None),
    category_id: Optional[int] = Query(None, gt=0),
    assigned_employee_id: Optional[int] = Query(None, gt=0),
    due_date_from: Optional[str] = Query(None),
    due_date_to: Optional[str] = Query(None),
    overdue_only: bool = Query(False),
    search: Optional[str] = Query(None, max_length=200),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get tasks by department with filtering and pagination."""
    from datetime import date
    from app.repositories.task_repository import TaskRepository
    
    if not current_user.employee_id:
        raise HTTPException(status_code=403, detail="User must be linked to an employee")
    
    # Parse date strings
    due_date_from_parsed = None
    due_date_to_parsed = None
    if due_date_from:
        try:
            due_date_from_parsed = date.fromisoformat(due_date_from)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid due_date_from format. Use YYYY-MM-DD")
    
    if due_date_to:
        try:
            due_date_to_parsed = date.fromisoformat(due_date_to)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid due_date_to format. Use YYYY-MM-DD")
    
    # Check permissions
    controller = TaskController(db)
    from app.services.organizational_permissions_service import OrganizationalPermissionsService
    permissions_service = OrganizationalPermissionsService(db)
    
    can_view = await permissions_service.can_view_department_tasks(current_user.employee_id, department_id)
    if not can_view:
        raise HTTPException(status_code=403, detail="You don't have permission to view tasks for this department")
    
    # Get tasks using repository
    task_repository = TaskRepository(db)
    tasks, total_count = await task_repository.get_tasks_by_department(
        department_id=department_id,
        status=status,
        priority=priority,
        assigned_employee_id=assigned_employee_id,
        due_date_from=due_date_from_parsed,
        due_date_to=due_date_to_parsed,
        page=page,
        page_size=page_size
    )
    
    return TaskListResponse(
        tasks=[TaskResponse.from_orm(task) for task in tasks],
        total_count=total_count,
        page=page,
        page_size=page_size,
        total_pages=(total_count + page_size - 1) // page_size
    )
