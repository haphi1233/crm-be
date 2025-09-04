"""
Task Service for managing task lifecycle with employee assignment and delegation workflows.
"""
from datetime import datetime, date, timedelta
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_

from app.repositories.task_repository import TaskRepository
from app.models.task_model import Task, TaskAssignment, TaskComment, TaskTimeLog, TaskStatus, TaskPriority, TaskType
from app.models.employee_model import Employee
from app.schemas.task_schema import (
    TaskCreateRequest, TaskUpdateRequest, TaskResponse,
    TaskAssignmentCreateRequest, TaskAssignmentResponse,
    TaskCommentCreateRequest, TaskCommentResponse,
    TaskTimeLogCreateRequest, TaskTimeLogResponse
)
from app.core.exceptions import ValidationError, NotFoundError, BusinessLogicError


class TaskService:
    """Service for managing task lifecycle and employee assignments."""
    
    def __init__(self, db: Session):
        self.db = db
        self.task_repository = TaskRepository(db)
    
    async def create_task(self, task_data: TaskCreateRequest, created_by_employee_id: int) -> TaskResponse:
        """Create a new task."""
        # Verify employee exists and has permission
        employee = self.db.query(Employee).filter(Employee.id == created_by_employee_id).first()
        if not employee:
            raise NotFoundError("Employee not found")
        
        # Create task
        task = Task(
            title=task_data.title,
            description=task_data.description,
            category_id=task_data.category_id,
            company_id=task_data.company_id,
            department_id=task_data.department_id,
            priority=task_data.priority,
            task_type=task_data.task_type or TaskType.GENERAL,
            status=TaskStatus.PENDING,
            due_date=task_data.due_date,
            estimated_hours=task_data.estimated_hours,
            asset_id=task_data.asset_id,
            created_by_employee_id=created_by_employee_id,
            requires_approval=task_data.requires_approval or False,
            is_recurring=task_data.is_recurring or False,
            recurring_pattern=task_data.recurring_pattern
        )
        
        self.db.add(task)
        self.db.commit()
        self.db.refresh(task)
        
        # Auto-assign if assignee is specified
        if task_data.assigned_to_employee_id:
            await self.assign_task(
                TaskAssignmentCreateRequest(
                    task_id=task.id,
                    assigned_to_employee_id=task_data.assigned_to_employee_id,
                    notes=f"Auto-assigned during task creation"
                ),
                created_by_employee_id
            )
        
        return TaskResponse.from_orm(task)
    
    async def assign_task(self, assignment_data: TaskAssignmentCreateRequest, assigned_by_employee_id: int) -> TaskAssignmentResponse:
        """Assign a task to an employee."""
        # Verify task exists
        task = self.db.query(Task).filter(Task.id == assignment_data.task_id).first()
        if not task:
            raise NotFoundError("Task not found")
        
        # Verify assignee exists
        assigned_employee = self.db.query(Employee).filter(Employee.id == assignment_data.assigned_to_employee_id).first()
        if not assigned_employee:
            raise NotFoundError("Employee to assign task to not found")
        
        assigning_employee = self.db.query(Employee).filter(Employee.id == assigned_by_employee_id).first()
        if not assigning_employee:
            raise NotFoundError("Assigning employee not found")
        
        # Check if task is already assigned to someone else
        existing_assignment = self.db.query(TaskAssignment).filter(
            and_(
                TaskAssignment.task_id == assignment_data.task_id,
                TaskAssignment.unassigned_at.is_(None)
            )
        ).first()
        
        if existing_assignment and existing_assignment.assigned_to_employee_id != assignment_data.assigned_to_employee_id:
            raise BusinessLogicError("Task is already assigned to another employee")
        
        # Create assignment
        assignment = TaskAssignment(
            task_id=assignment_data.task_id,
            assigned_to_employee_id=assignment_data.assigned_to_employee_id,
            assigned_by_employee_id=assigned_by_employee_id,
            assigned_at=datetime.utcnow(),
            notes=assignment_data.notes
        )
        
        # Update task status and assignee
        if task.status == TaskStatus.PENDING:
            task.status = TaskStatus.ASSIGNED
        task.assigned_to_employee_id = assignment_data.assigned_to_employee_id
        
        self.db.add(assignment)
        self.db.commit()
        self.db.refresh(assignment)
        
        return TaskAssignmentResponse.from_orm(assignment)
    
    async def delegate_task(self, task_id: int, delegate_to_employee_id: int, delegated_by_employee_id: int, notes: Optional[str] = None) -> TaskAssignmentResponse:
        """Delegate a task to another employee."""
        # Verify current assignment
        current_assignment = self.db.query(TaskAssignment).filter(
            and_(
                TaskAssignment.task_id == task_id,
                TaskAssignment.assigned_to_employee_id == delegated_by_employee_id,
                TaskAssignment.unassigned_at.is_(None)
            )
        ).first()
        
        if not current_assignment:
            raise BusinessLogicError("You are not currently assigned to this task")
        
        # Verify delegate employee exists
        delegate_employee = self.db.query(Employee).filter(Employee.id == delegate_to_employee_id).first()
        if not delegate_employee:
            raise NotFoundError("Employee to delegate to not found")
        
        # End current assignment
        current_assignment.unassigned_at = datetime.utcnow()
        current_assignment.unassignment_reason = f"Delegated to {delegate_employee.full_name}"
        
        # Create new assignment
        new_assignment = TaskAssignment(
            task_id=task_id,
            assigned_to_employee_id=delegate_to_employee_id,
            assigned_by_employee_id=delegated_by_employee_id,
            assigned_at=datetime.utcnow(),
            notes=notes or f"Delegated from {current_assignment.assigned_to_employee.full_name}"
        )
        
        # Update task assignee
        task = current_assignment.task
        task.assigned_to_employee_id = delegate_to_employee_id
        
        self.db.add(new_assignment)
        self.db.commit()
        self.db.refresh(new_assignment)
        
        return TaskAssignmentResponse.from_orm(new_assignment)
    
    async def start_task(self, task_id: int, employee_id: int) -> TaskResponse:
        """Start working on a task."""
        task = self.db.query(Task).filter(Task.id == task_id).first()
        if not task:
            raise NotFoundError("Task not found")
        
        # Verify employee is assigned to this task
        if task.assigned_to_employee_id != employee_id:
            raise BusinessLogicError("You are not assigned to this task")
        
        if task.status not in [TaskStatus.ASSIGNED, TaskStatus.ON_HOLD]:
            raise BusinessLogicError(f"Task cannot be started. Current status: {task.status}")
        
        task.status = TaskStatus.IN_PROGRESS
        task.started_at = datetime.utcnow()
        
        self.db.commit()
        self.db.refresh(task)
        
        return TaskResponse.from_orm(task)
    
    async def complete_task(self, task_id: int, employee_id: int, completion_notes: Optional[str] = None) -> TaskResponse:
        """Mark a task as completed."""
        task = self.db.query(Task).filter(Task.id == task_id).first()
        if not task:
            raise NotFoundError("Task not found")
        
        # Verify employee is assigned to this task
        if task.assigned_to_employee_id != employee_id:
            raise BusinessLogicError("You are not assigned to this task")
        
        if task.status != TaskStatus.IN_PROGRESS:
            raise BusinessLogicError(f"Task must be in progress to complete. Current status: {task.status}")
        
        if task.requires_approval:
            task.status = TaskStatus.PENDING_APPROVAL
            task.completed_at = datetime.utcnow()
        else:
            task.status = TaskStatus.COMPLETED
            task.completed_at = datetime.utcnow()
        
        if completion_notes:
            task.completion_notes = completion_notes
        
        self.db.commit()
        self.db.refresh(task)
        
        # Handle recurring tasks
        if task.is_recurring and task.recurring_pattern:
            await self._create_next_recurring_task(task)
        
        return TaskResponse.from_orm(task)
    
    async def approve_task(self, task_id: int, approver_employee_id: int, approval_notes: Optional[str] = None) -> TaskResponse:
        """Approve a completed task."""
        task = self.db.query(Task).filter(Task.id == task_id).first()
        if not task:
            raise NotFoundError("Task not found")
        
        if task.status != TaskStatus.PENDING_APPROVAL:
            raise BusinessLogicError(f"Task is not pending approval. Current status: {task.status}")
        
        # Verify approver exists
        approver = self.db.query(Employee).filter(Employee.id == approver_employee_id).first()
        if not approver:
            raise NotFoundError("Approver employee not found")
        
        task.status = TaskStatus.COMPLETED
        task.approved_by_employee_id = approver_employee_id
        task.approved_at = datetime.utcnow()
        
        if approval_notes:
            task.approval_notes = approval_notes
        
        self.db.commit()
        self.db.refresh(task)
        
        return TaskResponse.from_orm(task)
    
    async def reject_task(self, task_id: int, approver_employee_id: int, rejection_notes: str) -> TaskResponse:
        """Reject a completed task."""
        task = self.db.query(Task).filter(Task.id == task_id).first()
        if not task:
            raise NotFoundError("Task not found")
        
        if task.status != TaskStatus.PENDING_APPROVAL:
            raise BusinessLogicError(f"Task is not pending approval. Current status: {task.status}")
        
        # Verify approver exists
        approver = self.db.query(Employee).filter(Employee.id == approver_employee_id).first()
        if not approver:
            raise NotFoundError("Approver employee not found")
        
        task.status = TaskStatus.IN_PROGRESS
        task.rejection_notes = rejection_notes
        
        self.db.commit()
        self.db.refresh(task)
        
        return TaskResponse.from_orm(task)
    
    async def add_comment(self, comment_data: TaskCommentCreateRequest, employee_id: int) -> TaskCommentResponse:
        """Add a comment to a task."""
        # Verify task exists
        task = self.db.query(Task).filter(Task.id == comment_data.task_id).first()
        if not task:
            raise NotFoundError("Task not found")
        
        # Verify employee exists
        employee = self.db.query(Employee).filter(Employee.id == employee_id).first()
        if not employee:
            raise NotFoundError("Employee not found")
        
        comment = TaskComment(
            task_id=comment_data.task_id,
            employee_id=employee_id,
            comment=comment_data.comment,
            is_internal=comment_data.is_internal or False
        )
        
        self.db.add(comment)
        self.db.commit()
        self.db.refresh(comment)
        
        return TaskCommentResponse.from_orm(comment)
    
    async def log_time(self, time_log_data: TaskTimeLogCreateRequest, employee_id: int) -> TaskTimeLogResponse:
        """Log time spent on a task."""
        # Verify task exists
        task = self.db.query(Task).filter(Task.id == time_log_data.task_id).first()
        if not task:
            raise NotFoundError("Task not found")
        
        # Verify employee exists
        employee = self.db.query(Employee).filter(Employee.id == employee_id).first()
        if not employee:
            raise NotFoundError("Employee not found")
        
        time_log = TaskTimeLog(
            task_id=time_log_data.task_id,
            employee_id=employee_id,
            hours_worked=time_log_data.hours_worked,
            date_worked=time_log_data.date_worked,
            description=time_log_data.description
        )
        
        self.db.add(time_log)
        self.db.commit()
        self.db.refresh(time_log)
        
        return TaskTimeLogResponse.from_orm(time_log)
    
    async def get_task_by_id(self, task_id: int) -> Optional[TaskResponse]:
        """Get task by ID."""
        task = await self.task_repository.get_task_by_id(task_id)
        return TaskResponse.from_orm(task) if task else None
    
    async def get_employee_tasks(self, employee_id: int, status: Optional[TaskStatus] = None, include_created: bool = True, page: int = 1, page_size: int = 50) -> Dict[str, Any]:
        """Get tasks assigned to or created by an employee."""
        tasks, total_count = await self.task_repository.get_tasks_by_employee(employee_id, status, include_created, page, page_size)
        
        return {
            "tasks": [TaskResponse.from_orm(task) for task in tasks],
            "total_count": total_count,
            "page": page,
            "page_size": page_size,
            "total_pages": (total_count + page_size - 1) // page_size
        }
    
    async def get_overdue_tasks(self, company_id: Optional[int] = None, department_id: Optional[int] = None, employee_id: Optional[int] = None) -> List[TaskResponse]:
        """Get overdue tasks."""
        tasks = await self.task_repository.get_overdue_tasks(company_id, department_id, employee_id)
        return [TaskResponse.from_orm(task) for task in tasks]
    
    async def get_tasks_due_soon(self, days_ahead: int = 7, company_id: Optional[int] = None, department_id: Optional[int] = None, employee_id: Optional[int] = None) -> List[TaskResponse]:
        """Get tasks due within specified days."""
        tasks = await self.task_repository.get_tasks_due_soon(days_ahead, company_id, department_id, employee_id)
        return [TaskResponse.from_orm(task) for task in tasks]
    
    async def get_task_comments(self, task_id: int, include_internal: bool = False) -> List[TaskCommentResponse]:
        """Get comments for a task."""
        comments = await self.task_repository.get_task_comments(task_id, include_internal)
        return [TaskCommentResponse.from_orm(comment) for comment in comments]
    
    async def get_task_time_logs(self, task_id: int) -> List[TaskTimeLogResponse]:
        """Get time logs for a task."""
        time_logs = await self.task_repository.get_task_time_logs(task_id)
        return [TaskTimeLogResponse.from_orm(log) for log in time_logs]
    
    async def get_task_statistics(self, company_id: Optional[int] = None, department_id: Optional[int] = None, employee_id: Optional[int] = None) -> Dict[str, Any]:
        """Get task statistics."""
        return await self.task_repository.get_task_statistics(company_id, department_id, employee_id)
    
    async def update_task(self, task_id: int, task_data: TaskUpdateRequest, updated_by_employee_id: int) -> TaskResponse:
        """Update task information."""
        task = self.db.query(Task).filter(Task.id == task_id).first()
        if not task:
            raise NotFoundError("Task not found")
        
        # Verify employee exists
        employee = self.db.query(Employee).filter(Employee.id == updated_by_employee_id).first()
        if not employee:
            raise NotFoundError("Employee not found")
        
        # Update task fields
        update_data = task_data.dict(exclude_unset=True)
        for field, value in update_data.items():
            setattr(task, field, value)
        
        task.updated_at = datetime.utcnow()
        
        self.db.commit()
        self.db.refresh(task)
        
        return TaskResponse.from_orm(task)
    
    async def _create_next_recurring_task(self, completed_task: Task) -> None:
        """Create the next instance of a recurring task."""
        if not completed_task.is_recurring or not completed_task.recurring_pattern:
            return
        
        # Calculate next due date based on recurring pattern
        next_due_date = self._calculate_next_due_date(completed_task.due_date, completed_task.recurring_pattern)
        
        if not next_due_date:
            return
        
        # Create new task
        new_task = Task(
            title=completed_task.title,
            description=completed_task.description,
            category_id=completed_task.category_id,
            company_id=completed_task.company_id,
            department_id=completed_task.department_id,
            priority=completed_task.priority,
            task_type=completed_task.task_type,
            status=TaskStatus.PENDING,
            due_date=next_due_date,
            estimated_hours=completed_task.estimated_hours,
            asset_id=completed_task.asset_id,
            created_by_employee_id=completed_task.created_by_employee_id,
            assigned_to_employee_id=completed_task.assigned_to_employee_id,
            requires_approval=completed_task.requires_approval,
            is_recurring=True,
            recurring_pattern=completed_task.recurring_pattern,
            parent_task_id=completed_task.id
        )
        
        self.db.add(new_task)
        self.db.commit()
    
    def _calculate_next_due_date(self, current_due_date: Optional[date], recurring_pattern: str) -> Optional[date]:
        """Calculate next due date based on recurring pattern."""
        if not current_due_date:
            return None
        
        pattern_map = {
            'daily': lambda d: d + timedelta(days=1),
            'weekly': lambda d: d + timedelta(weeks=1),
            'monthly': lambda d: d + timedelta(days=30),  # Simplified monthly
            'quarterly': lambda d: d + timedelta(days=90),
            'yearly': lambda d: d + timedelta(days=365)
        }
        
        calculator = pattern_map.get(recurring_pattern.lower())
        if calculator:
            return calculator(current_due_date)
        
        return None
