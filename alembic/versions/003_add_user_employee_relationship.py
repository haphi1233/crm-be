"""Add user-employee relationship

Revision ID: 003_add_user_employee_relationship
Revises: 002_add_organizational_hierarchy
Create Date: 2024-01-15 11:00:00.000000

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers
revision = '003_add_user_employee_relationship'
down_revision = '002_add_organizational_hierarchy'
branch_labels = None
depends_on = None


def upgrade():
    """Add employee_id foreign key to users table."""
    
    # Add employee_id column to users table
    op.add_column('users', sa.Column('employee_id', sa.Integer(), nullable=True))
    
    # Create foreign key constraint
    op.create_foreign_key(
        'fk_users_employee_id', 
        'users', 
        'employees', 
        ['employee_id'], 
        ['id']
    )
    
    # Create unique constraint on employee_id
    op.create_unique_constraint('uq_users_employee_id', 'users', ['employee_id'])


def downgrade():
    """Remove user-employee relationship."""
    
    # Drop constraints
    op.drop_constraint('uq_users_employee_id', 'users', type_='unique')
    op.drop_constraint('fk_users_employee_id', 'users', type_='foreignkey')
    
    # Drop column
    op.drop_column('users', 'employee_id')
