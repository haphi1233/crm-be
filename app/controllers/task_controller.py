"""
Task Controller for handling task management operations.
"""
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session

from app.services.task_service import TaskService
from app.services.organizational_permissions_service import OrganizationalPermissionsService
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
from app.core.exceptions import ValidationError, NotFoundError, BusinessLogicError, ForbiddenError


class TaskController:
    """Controller for task management operations."""
    
    def __init__(self, db: Session):
        self.db = db
        self.task_service = TaskService(db)
        self.permissions_service = OrganizationalPermissionsService(db)
    
    async def create_task(self, task_data: TaskCreateRequest, current_user: User) -> TaskResponse:
        """Create a new task."""
        if not current_user.employee_id:
            raise ForbiddenError("User must be linked to an employee")
        
        # Check if user can create tasks for the specified company
        can_create = await self.permissions_service.can_manage_company_tasks(
            current_user.employee_id, task_data.company_id
        )
        if not can_create:
            raise ForbiddenError("You don't have permission to create tasks for this company")
        
        return await self.task_service.create_task(task_data, current_user.employee_id)
    
    async def get_task(self, task_id: int, current_user: User) -> TaskResponse:
        """Get task by ID."""
        if not current_user.employee_id:
            raise ForbiddenError("User must be linked to an employee")
        
        task = await self.task_service.get_task_by_id(task_id)
        if not task:
            raise NotFoundError("Task not found")
        
        # Check if user can view this task
        can_view = await self.permissions_service.can_view_task(current_user.employee_id, task_id)
        if not can_view:
            raise ForbiddenError("You don't have permission to view this task")
        
        return task
    
    async def update_task(self, task_id: int, task_data: TaskUpdateRequest, current_user: User) -> TaskResponse:
        """Update task information."""
        if not current_user.employee_id:
            raise ForbiddenError("User must be linked to an employee")
        
        # Check if user can manage this task
        can_manage = await self.permissions_service.can_manage_task(current_user.employee_id, task_id)
        if not can_manage:
            raise ForbiddenError("You don't have permission to update this task")
        
        return await self.task_service.update_task(task_id, task_data, current_user.employee_id)
    
    async def assign_task(self, assignment_data: TaskAssignmentCreateRequest, current_user: User) -> TaskAssignmentResponse:
        """Assign a task to an employee."""
        if not current_user.employee_id:
            raise ForbiddenError("User must be linked to an employee")
        
        # Check if user can assign this task
        can_assign = await self.permissions_service.can_manage_task(
            current_user.employee_id, assignment_data.task_id
        )
        if not can_assign:
            raise ForbiddenError("You don't have permission to assign this task")
        
        # Check if user can assign to the target employee
        can_assign_to = await self.permissions_service.can_manage_employee(
            current_user.employee_id, assignment_data.assigned_to_employee_id
        )
        if not can_assign_to:
            raise ForbiddenError("You don't have permission to assign tasks to this employee")
        
        return await self.task_service.assign_task(assignment_data, current_user.employee_id)
    
    async def delegate_task(self, task_id: int, delegation_data: TaskDelegationRequest, current_user: User) -> TaskAssignmentResponse:
        """Delegate a task to another employee."""
        if not current_user.employee_id:
            raise ForbiddenError("User must be linked to an employee")
        
        # Check if user can delegate to the target employee
        can_delegate_to = await self.permissions_service.can_manage_employee(
            current_user.employee_id, delegation_data.delegate_to_employee_id
        )
        if not can_delegate_to:
            raise ForbiddenError("You don't have permission to delegate tasks to this employee")
        
        return await self.task_service.delegate_task(
            task_id, delegation_data.delegate_to_employee_id, 
            current_user.employee_id, delegation_data.notes
        )
    
    async def start_task(self, task_id: int, current_user: User) -> TaskResponse:
        """Start working on a task."""
        if not current_user.employee_id:
            raise ForbiddenError("User must be linked to an employee")
        
        return await self.task_service.start_task(task_id, current_user.employee_id)
    
    async def complete_task(self, task_id: int, action_data: TaskActionRequest, current_user: User) -> TaskResponse:
        """Mark a task as completed."""
        if not current_user.employee_id:
            raise ForbiddenError("User must be linked to an employee")
        
        return await self.task_service.complete_task(task_id, current_user.employee_id, action_data.notes)
    
    async def approve_task(self, task_id: int, action_data: TaskActionRequest, current_user: User) -> TaskResponse:
        """Approve a completed task."""
        if not current_user.employee_id:
            raise ForbiddenError("User must be linked to an employee")
        
        # Check if user has approval rights for this task
        can_approve = await self.permissions_service.can_approve_task(current_user.employee_id, task_id)
        if not can_approve:
            raise ForbiddenError("You don't have permission to approve this task")
        
        return await self.task_service.approve_task(task_id, current_user.employee_id, action_data.notes)
    
    async def reject_task(self, task_id: int, action_data: TaskActionRequest, current_user: User) -> TaskResponse:
        """Reject a completed task."""
        if not current_user.employee_id:
            raise ForbiddenError("User must be linked to an employee")
        
        if not action_data.notes:
            raise ValidationError("Rejection notes are required")
        
        # Check if user has approval rights for this task
        can_approve = await self.permissions_service.can_approve_task(current_user.employee_id, task_id)
        if not can_approve:
            raise ForbiddenError("You don't have permission to reject this task")
        
        return await self.task_service.reject_task(task_id, current_user.employee_id, action_data.notes)
    
    async def add_comment(self, comment_data: TaskCommentCreateRequest, current_user: User) -> TaskCommentResponse:
        """Add a comment to a task."""
        if not current_user.employee_id:
            raise ForbiddenError("User must be linked to an employee")
        
        # Check if user can view/comment on this task
        can_view = await self.permissions_service.can_view_task(current_user.employee_id, comment_data.task_id)
        if not can_view:
            raise ForbiddenError("You don't have permission to comment on this task")
        
        return await self.task_service.add_comment(comment_data, current_user.employee_id)
    
    async def log_time(self, time_log_data: TaskTimeLogCreateRequest, current_user: User) -> TaskTimeLogResponse:
        """Log time spent on a task."""
        if not current_user.employee_id:
            raise ForbiddenError("User must be linked to an employee")
        
        # Check if user can log time for this task
        can_log = await self.permissions_service.can_log_task_time(current_user.employee_id, time_log_data.task_id)
        if not can_log:
            raise ForbiddenError("You don't have permission to log time for this task")
        
        return await self.task_service.log_time(time_log_data, current_user.employee_id)
    
    async def get_employee_tasks(self, employee_id: int, filter_request: TaskFilterRequest, current_user: User) -> TaskListResponse:
        """Get tasks assigned to or created by an employee."""
        if not current_user.employee_id:
            raise ForbiddenError("User must be linked to an employee")
        
        # Check if user can view tasks for this employee
        can_view = (
            employee_id == current_user.employee_id or
            await self.permissions_service.can_view_employee_tasks(current_user.employee_id, employee_id)
        )
        if not can_view:
            raise ForbiddenError("You don't have permission to view tasks for this employee")
        
        result = await self.task_service.get_employee_tasks(
            employee_id, filter_request.status, True, 
            filter_request.page, filter_request.page_size
        )
        
        return TaskListResponse(**result)
    
    async def get_my_tasks(self, filter_request: TaskFilterRequest, current_user: User) -> TaskListResponse:
        """Get tasks for the current user."""
        if not current_user.employee_id:
            raise ForbiddenError("User must be linked to an employee")
        
        result = await self.task_service.get_employee_tasks(
            current_user.employee_id, filter_request.status, True,
            filter_request.page, filter_request.page_size
        )
        
        return TaskListResponse(**result)
    
    async def get_overdue_tasks(self, company_id: Optional[int], department_id: Optional[int], current_user: User) -> List[TaskResponse]:
        """Get overdue tasks."""
        if not current_user.employee_id:
            raise ForbiddenError("User must be linked to an employee")
        
        # Check permissions based on requested scope
        if company_id:
            can_view = await self.permissions_service.can_view_company_tasks(current_user.employee_id, company_id)
            if not can_view:
                raise ForbiddenError("You don't have permission to view tasks for this company")
        elif department_id:
            can_view = await self.permissions_service.can_view_department_tasks(current_user.employee_id, department_id)
            if not can_view:
                raise ForbiddenError("You don't have permission to view tasks for this department")
        else:
            # Default to user's own tasks if no scope specified
            company_id = None
            department_id = None
        
        return await self.task_service.get_overdue_tasks(company_id, department_id, current_user.employee_id)
    
    async def get_tasks_due_soon(self, days_ahead: int, company_id: Optional[int], department_id: Optional[int], current_user: User) -> List[TaskResponse]:
        """Get tasks due within specified days."""
        if not current_user.employee_id:
            raise ForbiddenError("User must be linked to an employee")
        
        # Check permissions based on requested scope
        if company_id:
            can_view = await self.permissions_service.can_view_company_tasks(current_user.employee_id, company_id)
            if not can_view:
                raise ForbiddenError("You don't have permission to view tasks for this company")
        elif department_id:
            can_view = await self.permissions_service.can_view_department_tasks(current_user.employee_id, department_id)
            if not can_view:
                raise ForbiddenError("You don't have permission to view tasks for this department")
        else:
            # Default to user's own tasks if no scope specified
            company_id = None
            department_id = None
        
        return await self.task_service.get_tasks_due_soon(days_ahead, company_id, department_id, current_user.employee_id)
    
    async def get_task_comments(self, task_id: int, include_internal: bool, current_user: User) -> List[TaskCommentResponse]:
        """Get comments for a task."""
        if not current_user.employee_id:
            raise ForbiddenError("User must be linked to an employee")
        
        # Check if user can view this task's comments
        can_view = await self.permissions_service.can_view_task(current_user.employee_id, task_id)
        if not can_view:
            raise ForbiddenError("You don't have permission to view comments for this task")
        
        # Only allow internal comments for managers/admins
        if include_internal:
            can_view_internal = await self.permissions_service.can_manage_task(current_user.employee_id, task_id)
            if not can_view_internal:
                include_internal = False
        
        return await self.task_service.get_task_comments(task_id, include_internal)
    
    async def get_task_time_logs(self, task_id: int, current_user: User) -> List[TaskTimeLogResponse]:
        """Get time logs for a task."""
        if not current_user.employee_id:
            raise ForbiddenError("User must be linked to an employee")
        
        # Check if user can view this task's time logs
        can_view = await self.permissions_service.can_view_task(current_user.employee_id, task_id)
        if not can_view:
            raise ForbiddenError("You don't have permission to view time logs for this task")
        
        return await self.task_service.get_task_time_logs(task_id)
    
    async def get_task_statistics(self, company_id: Optional[int], department_id: Optional[int], employee_id: Optional[int], current_user: User) -> TaskStatisticsResponse:
        """Get task statistics."""
        if not current_user.employee_id:
            raise ForbiddenError("User must be linked to an employee")
        
        # Check permissions based on requested scope
        if company_id:
            can_view = await self.permissions_service.can_view_company_tasks(current_user.employee_id, company_id)
            if not can_view:
                raise ForbiddenError("You don't have permission to view statistics for this company")
        elif department_id:
            can_view = await self.permissions_service.can_view_department_tasks(current_user.employee_id, department_id)
            if not can_view:
                raise ForbiddenError("You don't have permission to view statistics for this department")
        elif employee_id and employee_id != current_user.employee_id:
            can_view = await self.permissions_service.can_view_employee_tasks(current_user.employee_id, employee_id)
            if not can_view:
                raise ForbiddenError("You don't have permission to view statistics for this employee")
        else:
            # For global statistics, check if user is admin
            if current_user.role.value not in ['ADMIN', 'SUPER_ADMIN']:
                employee_id = current_user.employee_id  # Restrict to own tasks
        
        stats = await self.task_service.get_task_statistics(company_id, department_id, employee_id)
        return TaskStatisticsResponse(**stats)
    
    async def get_dashboard(self, current_user: User) -> TaskDashboardResponse:
        """Get task dashboard for the current user."""
        if not current_user.employee_id:
            raise ForbiddenError("User must be linked to an employee")
        
        # Get user's own task statistics
        my_stats = await self.task_service.get_task_statistics(None, None, current_user.employee_id)
        
        # Get recent tasks
        recent_result = await self.task_service.get_employee_tasks(current_user.employee_id, None, True, 1, 10)
        
        # Get overdue and due soon tasks
        overdue_tasks = await self.task_service.get_overdue_tasks(None, None, current_user.employee_id)
        due_soon_tasks = await self.task_service.get_tasks_due_soon(7, None, None, current_user.employee_id)
        
        dashboard_data = {
            "my_tasks": TaskStatisticsResponse(**my_stats),
            "recent_tasks": recent_result["tasks"][:5],  # Limit to 5 most recent
            "overdue_tasks": overdue_tasks[:5],  # Limit to 5 most critical
            "tasks_due_soon": due_soon_tasks[:5]  # Limit to 5 most urgent
        }
        
        # Add team/department/company stats if user has permissions
        employee = current_user.employee
        if employee:
            try:
                # Try to get department stats if user manages department
                if employee.department_id:
                    can_view_dept = await self.permissions_service.can_view_department_tasks(
                        current_user.employee_id, employee.department_id
                    )
                    if can_view_dept:
                        dept_stats = await self.task_service.get_task_statistics(None, employee.department_id, None)
                        dashboard_data["department_tasks"] = TaskStatisticsResponse(**dept_stats)
                
                # Try to get company stats if user manages company
                if employee.company_id:
                    can_view_company = await self.permissions_service.can_view_company_tasks(
                        current_user.employee_id, employee.company_id
                    )
                    if can_view_company:
                        company_stats = await self.task_service.get_task_statistics(employee.company_id, None, None)
                        dashboard_data["company_tasks"] = TaskStatisticsResponse(**company_stats)
            except:
                # Ignore permission errors for optional stats
                pass
        
        return TaskDashboardResponse(**dashboard_data)
