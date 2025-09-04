"""Add task management tables

Revision ID: 005
Revises: 004
Create Date: 2024-01-01 13:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '005'
down_revision = '004'
branch_labels = None
depends_on = None


def upgrade():
    # Create task_categories table
    op.create_table(
        'task_categories',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('company_id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['company_id'], ['companies.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_task_categories_company_id', 'task_categories', ['company_id'])

    # Create tasks table
    op.create_table(
        'tasks',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('title', sa.String(length=200), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('category_id', sa.Integer(), nullable=False),
        sa.Column('company_id', sa.Integer(), nullable=False),
        sa.Column('department_id', sa.Integer(), nullable=True),
        sa.Column('priority', sa.Enum('LOW', 'MEDIUM', 'HIGH', 'URGENT', name='taskpriority'), nullable=False),
        sa.Column('task_type', sa.Enum('GENERAL', 'MAINTENANCE', 'INSPECTION', 'ADMINISTRATIVE', 'CUSTOMER_SERVICE', 'SALES', 'MARKETING', 'TRAINING', name='tasktype'), nullable=False),
        sa.Column('status', sa.Enum('PENDING', 'ASSIGNED', 'IN_PROGRESS', 'ON_HOLD', 'COMPLETED', 'CANCELLED', 'PENDING_APPROVAL', name='taskstatus'), nullable=False),
        sa.Column('due_date', sa.Date(), nullable=True),
        sa.Column('estimated_hours', sa.Numeric(precision=5, scale=2), nullable=True),
        sa.Column('actual_hours', sa.Numeric(precision=5, scale=2), nullable=True),
        sa.Column('asset_id', sa.Integer(), nullable=True),
        sa.Column('created_by_employee_id', sa.Integer(), nullable=False),
        sa.Column('assigned_to_employee_id', sa.Integer(), nullable=True),
        sa.Column('approved_by_employee_id', sa.Integer(), nullable=True),
        sa.Column('requires_approval', sa.Boolean(), nullable=False, default=False),
        sa.Column('is_recurring', sa.Boolean(), nullable=False, default=False),
        sa.Column('recurring_pattern', sa.String(length=50), nullable=True),
        sa.Column('parent_task_id', sa.Integer(), nullable=True),
        sa.Column('started_at', sa.DateTime(), nullable=True),
        sa.Column('completed_at', sa.DateTime(), nullable=True),
        sa.Column('approved_at', sa.DateTime(), nullable=True),
        sa.Column('completion_notes', sa.Text(), nullable=True),
        sa.Column('approval_notes', sa.Text(), nullable=True),
        sa.Column('rejection_notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['approved_by_employee_id'], ['employees.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['asset_id'], ['assets.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['assigned_to_employee_id'], ['employees.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['category_id'], ['task_categories.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['company_id'], ['companies.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['created_by_employee_id'], ['employees.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['department_id'], ['departments.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['parent_task_id'], ['tasks.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_tasks_company_id', 'tasks', ['company_id'])
    op.create_index('idx_tasks_department_id', 'tasks', ['department_id'])
    op.create_index('idx_tasks_category_id', 'tasks', ['category_id'])
    op.create_index('idx_tasks_assigned_employee', 'tasks', ['assigned_to_employee_id'])
    op.create_index('idx_tasks_created_by_employee', 'tasks', ['created_by_employee_id'])
    op.create_index('idx_tasks_status', 'tasks', ['status'])
    op.create_index('idx_tasks_priority', 'tasks', ['priority'])
    op.create_index('idx_tasks_due_date', 'tasks', ['due_date'])
    op.create_index('idx_tasks_asset_id', 'tasks', ['asset_id'])
    op.create_index('idx_tasks_parent_task', 'tasks', ['parent_task_id'])

    # Create task_assignments table
    op.create_table(
        'task_assignments',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('task_id', sa.Integer(), nullable=False),
        sa.Column('assigned_to_employee_id', sa.Integer(), nullable=False),
        sa.Column('assigned_by_employee_id', sa.Integer(), nullable=False),
        sa.Column('assigned_at', sa.DateTime(), nullable=False),
        sa.Column('unassigned_at', sa.DateTime(), nullable=True),
        sa.Column('unassignment_reason', sa.String(length=500), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(['assigned_by_employee_id'], ['employees.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['assigned_to_employee_id'], ['employees.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['task_id'], ['tasks.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_task_assignments_task_id', 'task_assignments', ['task_id'])
    op.create_index('idx_task_assignments_assigned_to', 'task_assignments', ['assigned_to_employee_id'])
    op.create_index('idx_task_assignments_assigned_by', 'task_assignments', ['assigned_by_employee_id'])
    op.create_index('idx_task_assignments_unassigned_at', 'task_assignments', ['unassigned_at'])

    # Create task_comments table
    op.create_table(
        'task_comments',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('task_id', sa.Integer(), nullable=False),
        sa.Column('employee_id', sa.Integer(), nullable=False),
        sa.Column('comment', sa.Text(), nullable=False),
        sa.Column('is_internal', sa.Boolean(), nullable=False, default=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['employee_id'], ['employees.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['task_id'], ['tasks.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_task_comments_task_id', 'task_comments', ['task_id'])
    op.create_index('idx_task_comments_employee_id', 'task_comments', ['employee_id'])
    op.create_index('idx_task_comments_created_at', 'task_comments', ['created_at'])

    # Create task_time_logs table
    op.create_table(
        'task_time_logs',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('task_id', sa.Integer(), nullable=False),
        sa.Column('employee_id', sa.Integer(), nullable=False),
        sa.Column('hours_worked', sa.Numeric(precision=5, scale=2), nullable=False),
        sa.Column('date_worked', sa.Date(), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['employee_id'], ['employees.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['task_id'], ['tasks.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_task_time_logs_task_id', 'task_time_logs', ['task_id'])
    op.create_index('idx_task_time_logs_employee_id', 'task_time_logs', ['employee_id'])
    op.create_index('idx_task_time_logs_date_worked', 'task_time_logs', ['date_worked'])


def downgrade():
    # Drop task management tables in reverse order
    op.drop_table('task_time_logs')
    op.drop_table('task_comments')
    op.drop_table('task_assignments')
    op.drop_table('tasks')
    op.drop_table('task_categories')
    
    # Drop enums
    op.execute('DROP TYPE IF EXISTS taskstatus')
    op.execute('DROP TYPE IF EXISTS taskpriority')
    op.execute('DROP TYPE IF EXISTS tasktype')
