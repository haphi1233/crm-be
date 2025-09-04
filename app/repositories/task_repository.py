"""
Task repository for employee-based task management queries.
"""
from typing import List, Optional, Dict, Any
from sqlalchemy import and_, or_, func, desc, asc, case
from sqlalchemy.orm import Session, joinedload
from datetime import date, datetime, timedelta

from app.common.base_repository import BaseRepository
from app.models.task_model import Task, TaskCategory, TaskAssignment, TaskComment, TaskTimeLog, TaskStatus, TaskPriority, TaskType
from app.models.employee_model import Employee
from app.models.company_model import Company
from app.models.department_model import Department
from app.helpers.paging import PaginationParams, Page, MetadataSchema


class TaskRepository(BaseRepository[Task]):
    """Repository for task management operations."""

    def __init__(self, db: Session):
        super().__init__(db, Task)

    def get_tasks_by_employee(self, employee_id: int, pagination: PaginationParams) -> Page[Task]:
        """Get tasks assigned to a specific employee."""
        query = self.db.query(Task).filter(
            Task.assigned_to_employee_id == employee_id
        ).options(
            joinedload(Task.category),
            joinedload(Task.created_by),
            joinedload(Task.company),
            joinedload(Task.department)
        )
        
        return self._paginate_query(query, pagination)

    def get_tasks_created_by_employee(self, employee_id: int, pagination: PaginationParams) -> Page[Task]:
        """Get tasks created by a specific employee."""
        query = self.db.query(Task).filter(
            Task.created_by_employee_id == employee_id
        ).options(
            joinedload(Task.category),
            joinedload(Task.assigned_to),
            joinedload(Task.company)
        )
        
        return self._paginate_query(query, pagination)

    def get_tasks_by_company(self, company_id: int, pagination: PaginationParams) -> Page[Task]:
        """Get all tasks for a company."""
        query = self.db.query(Task).filter(
            Task.company_id == company_id
        ).options(
            joinedload(Task.category),
            joinedload(Task.assigned_to),
            joinedload(Task.created_by),
            joinedload(Task.department)
        )
        
        return self._paginate_query(query, pagination)

    def get_tasks_by_department(self, department_id: int, pagination: PaginationParams) -> Page[Task]:
        """Get tasks assigned to a department."""
        query = self.db.query(Task).filter(
            Task.department_id == department_id
        ).options(
            joinedload(Task.category),
            joinedload(Task.assigned_to),
            joinedload(Task.created_by)
        )
        
        return self._paginate_query(query, pagination)

    def get_tasks_by_manager(self, manager_employee_id: int, pagination: PaginationParams) -> Page[Task]:
        """Get tasks assigned to employees under a manager."""
        # Get all employees under this manager
        subordinate_ids = self.db.query(Employee.id).filter(
            Employee.direct_manager_id == manager_employee_id
        ).subquery()
        
        query = self.db.query(Task).filter(
            Task.assigned_to_employee_id.in_(subordinate_ids)
        ).options(
            joinedload(Task.category),
            joinedload(Task.assigned_to),
            joinedload(Task.created_by),
            joinedload(Task.company)
        )
        
        return self._paginate_query(query, pagination)

    def search_tasks(
        self,
        company_id: int,
        search_term: str = None,
        status: TaskStatus = None,
        priority: TaskPriority = None,
        task_type: TaskType = None,
        category_id: int = None,
        assigned_to_employee_id: int = None,
        created_by_employee_id: int = None,
        department_id: int = None,
        due_date_from: date = None,
        due_date_to: date = None,
        pagination: PaginationParams = None
    ) -> Page[Task]:
        """Search tasks with multiple filters."""
        query = self.db.query(Task).filter(Task.company_id == company_id)
        
        # Apply filters
        if search_term:
            search_filter = or_(
                Task.title.ilike(f"%{search_term}%"),
                Task.description.ilike(f"%{search_term}%"),
                Task.task_number.ilike(f"%{search_term}%"),
                Task.tags.ilike(f"%{search_term}%")
            )
            query = query.filter(search_filter)
        
        if status:
            query = query.filter(Task.status == status)
        
        if priority:
            query = query.filter(Task.priority == priority)
        
        if task_type:
            query = query.filter(Task.task_type == task_type)
        
        if category_id:
            query = query.filter(Task.category_id == category_id)
        
        if assigned_to_employee_id:
            query = query.filter(Task.assigned_to_employee_id == assigned_to_employee_id)
        
        if created_by_employee_id:
            query = query.filter(Task.created_by_employee_id == created_by_employee_id)
        
        if department_id:
            query = query.filter(Task.department_id == department_id)
        
        if due_date_from:
            query = query.filter(Task.due_date >= due_date_from)
        
        if due_date_to:
            query = query.filter(Task.due_date <= due_date_to)
        
        # Add joins for related data
        query = query.options(
            joinedload(Task.category),
            joinedload(Task.assigned_to),
            joinedload(Task.created_by),
            joinedload(Task.department)
        )
        
        if pagination:
            return self._paginate_query(query, pagination)
        else:
            tasks = query.all()
            return Page.create(
                code=200,
                message="Tasks retrieved successfully",
                data=tasks,
                metadata=MetadataSchema(
                    current_page=1,
                    page_size=len(tasks),
                    total_items=len(tasks),
                    total_pages=1
                )
            )

    def get_overdue_tasks(self, company_id: int = None, employee_id: int = None) -> List[Task]:
        """Get tasks that are overdue."""
        query = self.db.query(Task).filter(
            and_(
                Task.due_date < date.today(),
                Task.status.notin_([TaskStatus.COMPLETED, TaskStatus.CANCELLED])
            )
        )
        
        if company_id:
            query = query.filter(Task.company_id == company_id)
        
        if employee_id:
            query = query.filter(Task.assigned_to_employee_id == employee_id)
        
        return query.options(
            joinedload(Task.assigned_to),
            joinedload(Task.category),
            joinedload(Task.created_by)
        ).order_by(Task.due_date).all()

    def get_tasks_due_soon(self, company_id: int = None, employee_id: int = None, days_ahead: int = 7) -> List[Task]:
        """Get tasks due within specified days."""
        future_date = date.today() + timedelta(days=days_ahead)
        
        query = self.db.query(Task).filter(
            and_(
                Task.due_date.between(date.today(), future_date),
                Task.status.notin_([TaskStatus.COMPLETED, TaskStatus.CANCELLED])
            )
        )
        
        if company_id:
            query = query.filter(Task.company_id == company_id)
        
        if employee_id:
            query = query.filter(Task.assigned_to_employee_id == employee_id)
        
        return query.options(
            joinedload(Task.assigned_to),
            joinedload(Task.category)
        ).order_by(Task.due_date).all()

    def get_unassigned_tasks(self, company_id: int, pagination: PaginationParams) -> Page[Task]:
        """Get tasks that are not assigned to any employee."""
        query = self.db.query(Task).filter(
            and_(
                Task.company_id == company_id,
                Task.assigned_to_employee_id.is_(None),
                Task.status != TaskStatus.CANCELLED
            )
        ).options(
            joinedload(Task.category),
            joinedload(Task.created_by),
            joinedload(Task.department)
        )
        
        return self._paginate_query(query, pagination)

    def get_task_statistics(self, company_id: int = None, employee_id: int = None) -> Dict[str, Any]:
        """Get task statistics for dashboard."""
        base_query = self.db.query(Task)
        
        if company_id:
            base_query = base_query.filter(Task.company_id == company_id)
        
        if employee_id:
            base_query = base_query.filter(Task.assigned_to_employee_id == employee_id)
        
        # Total tasks
        total_tasks = base_query.count()
        
        # Tasks by status
        status_counts = dict(
            base_query.with_entities(Task.status, func.count(Task.id))
            .group_by(Task.status)
            .all()
        )
        
        # Tasks by priority
        priority_counts = dict(
            base_query.with_entities(Task.priority, func.count(Task.id))
            .group_by(Task.priority)
            .all()
        )
        
        # Overdue tasks
        overdue_count = base_query.filter(
            and_(
                Task.due_date < date.today(),
                Task.status.notin_([TaskStatus.COMPLETED, TaskStatus.CANCELLED])
            )
        ).count()
        
        # Due soon (next 7 days)
        future_date = date.today() + timedelta(days=7)
        due_soon_count = base_query.filter(
            and_(
                Task.due_date.between(date.today(), future_date),
                Task.status.notin_([TaskStatus.COMPLETED, TaskStatus.CANCELLED])
            )
        ).count()
        
        # Completion rate
        completed_tasks = base_query.filter(Task.status == TaskStatus.COMPLETED).count()
        completion_rate = (completed_tasks / total_tasks * 100) if total_tasks > 0 else 0
        
        # Average completion time for completed tasks
        avg_completion_query = (
            base_query.filter(
                and_(
                    Task.status == TaskStatus.COMPLETED,
                    Task.completed_date.isnot(None),
                    Task.start_date.isnot(None)
                )
            )
            .with_entities(
                func.avg(
                    func.julianday(Task.completed_date) - func.julianday(Task.start_date)
                ).label('avg_days')
            )
        )
        avg_completion_time = avg_completion_query.scalar() or 0
        
        # Tasks by category (top 10)
        category_counts = (
            self.db.query(TaskCategory.name, func.count(Task.id))
            .join(Task, Task.category_id == TaskCategory.id)
            .filter(Task.company_id == company_id if company_id else True)
            .filter(Task.assigned_to_employee_id == employee_id if employee_id else True)
            .group_by(TaskCategory.name)
            .order_by(desc(func.count(Task.id)))
            .limit(10)
            .all()
        )
        
        return {
            "total_tasks": total_tasks,
            "completed_tasks": completed_tasks,
            "overdue_tasks": overdue_count,
            "due_soon_tasks": due_soon_count,
            "completion_rate": round(completion_rate, 2),
            "avg_completion_days": round(avg_completion_time, 1),
            "status_distribution": {str(k): v for k, v in status_counts.items()},
            "priority_distribution": {str(k): v for k, v in priority_counts.items()},
            "category_distribution": [{"category": name, "count": count} for name, count in category_counts]
        }

    def get_employee_task_workload(self, employee_id: int) -> Dict[str, Any]:
        """Get task workload analysis for an employee."""
        # Active tasks
        active_tasks = self.db.query(Task).filter(
            and_(
                Task.assigned_to_employee_id == employee_id,
                Task.status.in_([TaskStatus.TODO, TaskStatus.IN_PROGRESS, TaskStatus.REVIEW])
            )
        ).count()
        
        # High priority tasks
        high_priority_tasks = self.db.query(Task).filter(
            and_(
                Task.assigned_to_employee_id == employee_id,
                Task.priority.in_([TaskPriority.HIGH, TaskPriority.URGENT, TaskPriority.CRITICAL]),
                Task.status != TaskStatus.COMPLETED
            )
        ).count()
        
        # Estimated hours remaining
        estimated_hours = (
            self.db.query(func.sum(Task.estimated_hours))
            .filter(
                and_(
                    Task.assigned_to_employee_id == employee_id,
                    Task.status.in_([TaskStatus.TODO, TaskStatus.IN_PROGRESS]),
                    Task.estimated_hours.isnot(None)
                )
            )
            .scalar() or 0
        )
        
        # Actual hours logged this week
        week_start = date.today() - timedelta(days=date.today().weekday())
        actual_hours = (
            self.db.query(func.sum(TaskTimeLog.duration_minutes))
            .join(Task)
            .filter(
                and_(
                    Task.assigned_to_employee_id == employee_id,
                    TaskTimeLog.start_time >= week_start
                )
            )
            .scalar() or 0
        ) / 60  # Convert to hours
        
        return {
            "active_tasks": active_tasks,
            "high_priority_tasks": high_priority_tasks,
            "estimated_hours_remaining": estimated_hours,
            "actual_hours_this_week": round(actual_hours, 2)
        }

    def assign_task_to_employee(
        self,
        task_id: int,
        employee_id: int,
        assigned_by_employee_id: int,
        assignment_reason: str = None,
        start_date: date = None,
        end_date: date = None
    ) -> TaskAssignment:
        """Assign a task to an employee."""
        # Get the task
        task = self.get_by_id(task_id)
        if not task:
            raise ValueError("Task not found")
        
        # End any existing active assignment
        existing_assignment = (
            self.db.query(TaskAssignment)
            .filter(
                and_(
                    TaskAssignment.task_id == task_id,
                    TaskAssignment.is_active == True
                )
            )
            .first()
        )
        
        if existing_assignment:
            existing_assignment.is_active = False
        
        # Create new assignment
        assignment = TaskAssignment(
            task_id=task_id,
            employee_id=employee_id,
            assigned_by_employee_id=assigned_by_employee_id,
            assignment_date=datetime.now(),
            start_date=start_date,
            end_date=end_date,
            assignment_reason=assignment_reason,
            is_active=True
        )
        
        # Update task
        task.assigned_to_employee_id = employee_id
        if not task.start_date and start_date:
            task.start_date = start_date
        
        self.db.add(assignment)
        self.db.commit()
        self.db.refresh(assignment)
        
        return assignment

    def update_task_status(
        self,
        task_id: int,
        new_status: TaskStatus,
        employee_id: int,
        comment: str = None,
        progress_percentage: int = None
    ) -> bool:
        """Update task status and log the change."""
        task = self.get_by_id(task_id)
        if not task:
            return False
        
        old_status = task.status
        old_progress = task.progress_percentage
        
        # Update task
        task.status = new_status
        if progress_percentage is not None:
            task.progress_percentage = progress_percentage
        
        if new_status == TaskStatus.COMPLETED:
            task.completed_date = datetime.now()
            task.progress_percentage = 100
        
        # Log the change
        status_comment = TaskComment(
            task_id=task_id,
            employee_id=employee_id,
            comment=comment or f"Status updated from {old_status} to {new_status}",
            comment_type="status_update",
            old_status=old_status,
            new_status=new_status,
            old_progress=old_progress,
            new_progress=task.progress_percentage
        )
        
        self.db.add(status_comment)
        self.db.commit()
        
        return True

    def get_recurring_tasks_due(self) -> List[Task]:
        """Get recurring tasks that need to be recreated."""
        return (
            self.db.query(Task)
            .filter(
                and_(
                    Task.is_recurring == True,
                    Task.next_recurrence_date <= date.today(),
                    Task.status == TaskStatus.COMPLETED
                )
            )
            .all()
        )


class TaskCategoryRepository(BaseRepository[TaskCategory]):
    """Repository for task category operations."""

    def __init__(self, db: Session):
        super().__init__(db, TaskCategory)

    def get_by_company(self, company_id: int) -> List[TaskCategory]:
        """Get all task categories for a company."""
        return (
            self.db.query(TaskCategory)
            .filter(TaskCategory.company_id == company_id)
            .options(joinedload(TaskCategory.parent_category))
            .order_by(TaskCategory.name)
            .all()
        )

    def get_category_tree(self, company_id: int) -> List[TaskCategory]:
        """Get hierarchical category tree."""
        return (
            self.db.query(TaskCategory)
            .filter(
                and_(
                    TaskCategory.company_id == company_id,
                    TaskCategory.parent_category_id.is_(None)
                )
            )
            .options(
                joinedload(TaskCategory.subcategories),
                joinedload(TaskCategory.tasks)
            )
            .order_by(TaskCategory.name)
            .all()
        )


class TaskCommentRepository(BaseRepository[TaskComment]):
    """Repository for task comment operations."""

    def __init__(self, db: Session):
        super().__init__(db, TaskComment)

    def get_by_task(self, task_id: int) -> List[TaskComment]:
        """Get comments for a task."""
        return (
            self.db.query(TaskComment)
            .filter(TaskComment.task_id == task_id)
            .options(joinedload(TaskComment.employee))
            .order_by(TaskComment.created_at)
            .all()
        )


class TaskTimeLogRepository(BaseRepository[TaskTimeLog]):
    """Repository for task time logging operations."""

    def __init__(self, db: Session):
        super().__init__(db, TaskTimeLog)

    def get_by_task(self, task_id: int) -> List[TaskTimeLog]:
        """Get time logs for a task."""
        return (
            self.db.query(TaskTimeLog)
            .filter(TaskTimeLog.task_id == task_id)
            .options(joinedload(TaskTimeLog.employee))
            .order_by(desc(TaskTimeLog.start_time))
            .all()
        )

    def get_by_employee(self, employee_id: int, date_from: date = None, date_to: date = None) -> List[TaskTimeLog]:
        """Get time logs for an employee within date range."""
        query = self.db.query(TaskTimeLog).filter(TaskTimeLog.employee_id == employee_id)
        
        if date_from:
            query = query.filter(TaskTimeLog.start_time >= date_from)
        
        if date_to:
            query = query.filter(TaskTimeLog.start_time <= date_to + timedelta(days=1))
        
        return query.options(
            joinedload(TaskTimeLog.task).joinedload(Task.category)
        ).order_by(desc(TaskTimeLog.start_time)).all()

    def get_employee_time_summary(self, employee_id: int, date_from: date, date_to: date) -> Dict[str, Any]:
        """Get time summary for an employee."""
        query = (
            self.db.query(
                func.sum(TaskTimeLog.duration_minutes).label('total_minutes'),
                func.count(TaskTimeLog.id).label('log_count')
            )
            .filter(
                and_(
                    TaskTimeLog.employee_id == employee_id,
                    TaskTimeLog.start_time >= date_from,
                    TaskTimeLog.start_time <= date_to + timedelta(days=1)
                )
            )
        )
        
        result = query.first()
        total_minutes = result.total_minutes or 0
        log_count = result.log_count or 0
        
        return {
            "total_hours": round(total_minutes / 60, 2),
            "total_minutes": total_minutes,
            "log_entries": log_count,
            "average_session_minutes": round(total_minutes / log_count, 2) if log_count > 0 else 0
        }
