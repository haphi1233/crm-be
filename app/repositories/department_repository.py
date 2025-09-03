"""
Department repository for organizational hierarchy management.
"""
from typing import Optional, List, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func, desc

from app.models.department_model import Department
from app.models.employee_model import Employee
from app.common.base_repository import BaseRepository
from app.helpers.paging import PaginationParams, Page


class DepartmentRepository(BaseRepository[Department]):
    """Repository for Department model with organizational-specific operations."""
    
    def __init__(self, db_session: Session) -> None:
        super().__init__(db_session, Department)
    
    def get_by_code(self, code: str, company_id: int) -> Optional[Department]:
        """Get department by code within a company."""
        return self.db_session.query(Department).filter(
            and_(Department.code == code, Department.company_id == company_id)
        ).first()
    
    def code_exists(self, code: str, company_id: int, exclude_id: Optional[int] = None) -> bool:
        """Check if department code exists within a company."""
        query = self.db_session.query(Department).filter(
            and_(Department.code == code, Department.company_id == company_id)
        )
        if exclude_id:
            query = query.filter(Department.id != exclude_id)
        return query.first() is not None
    
    def get_departments_by_company(self, company_id: int, params: PaginationParams) -> Page[Department]:
        """Get departments filtered by company."""
        filters = {'company_id': company_id, 'is_active': True}
        return self.get_paginated(
            page=params.page,
            page_size=params.page_size,
            sort_by=params.sort_by,
            order=params.order,
            filters=filters
        )
    
    def get_root_departments(self, company_id: int) -> List[Department]:
        """Get all root departments (no parent) for a company."""
        return self.db_session.query(Department).filter(
            and_(
                Department.company_id == company_id,
                Department.parent_department_id.is_(None),
                Department.is_active == True
            )
        ).order_by(Department.name).all()
    
    def get_child_departments(self, parent_department_id: int) -> List[Department]:
        """Get direct child departments."""
        return self.db_session.query(Department).filter(
            and_(
                Department.parent_department_id == parent_department_id,
                Department.is_active == True
            )
        ).order_by(Department.name).all()
    
    def get_all_subdepartments(self, department_id: int) -> List[Department]:
        """Get all subdepartments recursively."""
        subdepartments = []
        direct_children = self.get_child_departments(department_id)
        
        for child in direct_children:
            subdepartments.append(child)
            subdepartments.extend(self.get_all_subdepartments(child.id))
        
        return subdepartments
    
    def get_department_hierarchy(self, company_id: int) -> List[Dict[str, Any]]:
        """Get complete department hierarchy for a company."""
        root_departments = self.get_root_departments(company_id)
        
        def build_hierarchy(department: Department) -> Dict[str, Any]:
            children = self.get_child_departments(department.id)
            employee_count = self.db_session.query(func.count(Employee.id)).filter(
                and_(Employee.department_id == department.id, Employee.is_active == True)
            ).scalar()
            
            return {
                "id": department.id,
                "name": department.name,
                "code": department.code,
                "function_type": department.function_type,
                "level": department.level,
                "employee_count": employee_count,
                "manager_id": department.manager_employee_id,
                "children": [build_hierarchy(child) for child in children]
            }
        
        return [build_hierarchy(dept) for dept in root_departments]
    
    def get_departments_by_function(self, company_id: int, function_type: str) -> List[Department]:
        """Get departments by function type."""
        return self.db_session.query(Department).filter(
            and_(
                Department.company_id == company_id,
                Department.function_type == function_type,
                Department.is_active == True
            )
        ).order_by(Department.name).all()
    
    def get_departments_by_manager(self, manager_employee_id: int) -> List[Department]:
        """Get departments managed by specific employee."""
        return self.db_session.query(Department).filter(
            and_(
                Department.manager_employee_id == manager_employee_id,
                Department.is_active == True
            )
        ).order_by(Department.name).all()
    
    def get_department_statistics(self, department_id: int) -> Dict[str, Any]:
        """Get comprehensive statistics for a department."""
        department = self.get_by_id(department_id)
        if not department:
            return {}
        
        # Direct employee count
        direct_emp_count = self.db_session.query(func.count(Employee.id)).filter(
            and_(Employee.department_id == department_id, Employee.is_active == True)
        ).scalar()
        
        # Total employee count (including subdepartments)
        subdepartments = self.get_all_subdepartments(department_id)
        all_dept_ids = [department_id] + [subdept.id for subdept in subdepartments]
        
        total_emp_count = self.db_session.query(func.count(Employee.id)).filter(
            and_(Employee.department_id.in_(all_dept_ids), Employee.is_active == True)
        ).scalar()
        
        # Subdepartment count
        subdept_count = len(subdepartments)
        
        # Manager count
        manager_count = self.db_session.query(func.count(Employee.id)).filter(
            and_(
                Employee.department_id.in_(all_dept_ids),
                Employee.is_manager == True,
                Employee.is_active == True
            )
        ).scalar()
        
        # Employee levels distribution
        emp_levels = self.db_session.query(
            Employee.job_level,
            func.count(Employee.id).label('count')
        ).filter(
            and_(Employee.department_id.in_(all_dept_ids), Employee.is_active == True)
        ).group_by(Employee.job_level).all()
        
        # Average salary (if salary data is available)
        avg_salary = self.db_session.query(func.avg(Employee.salary)).filter(
            and_(
                Employee.department_id.in_(all_dept_ids),
                Employee.is_active == True,
                Employee.salary.isnot(None)
            )
        ).scalar()
        
        return {
            "department_info": {
                "id": department.id,
                "name": department.name,
                "code": department.code,
                "function_type": department.function_type,
                "level": department.level
            },
            "statistics": {
                "direct_employees": direct_emp_count,
                "total_employees": total_emp_count,
                "subdepartments": subdept_count,
                "managers": manager_count,
                "average_salary": float(avg_salary) if avg_salary else None
            },
            "employee_levels": {level: count for level, count in emp_levels if level}
        }
    
    def search_departments(self, company_id: int, search_term: str, params: PaginationParams) -> Page[Department]:
        """Search departments within a company."""
        search_filter = or_(
            Department.name.ilike(f"%{search_term}%"),
            Department.code.ilike(f"%{search_term}%"),
            Department.function_type.ilike(f"%{search_term}%")
        )
        
        query = self.db_session.query(Department).filter(
            and_(
                Department.company_id == company_id,
                search_filter,
                Department.is_active == True
            )
        )
        
        return self._paginate_query(query, params)
    
    def get_departments_needing_managers(self, company_id: int) -> List[Department]:
        """Get departments that don't have managers assigned."""
        return self.db_session.query(Department).filter(
            and_(
                Department.company_id == company_id,
                Department.manager_employee_id.is_(None),
                Department.is_active == True
            )
        ).order_by(Department.name).all()
    
    def update_department_path(self, department_id: int) -> None:
        """Update department path for hierarchy tracking."""
        department = self.get_by_id(department_id)
        if not department:
            return
        
        path = []
        current_dept = department
        level = 1
        
        # Build path from root to current department
        while current_dept.parent_department_id:
            parent = self.get_by_id(current_dept.parent_department_id)
            if not parent:
                break
            path.insert(0, str(parent.id))
            current_dept = parent
            level += 1
        
        path.append(str(department.id))
        
        # Update department path and level
        self.update(department_id, 
                   department_path="/".join(path),
                   level=level)
    
    def get_department_performance_metrics(self, department_id: int) -> Dict[str, Any]:
        """Get performance metrics for a department (for beverage industry)."""
        department = self.get_by_id(department_id)
        if not department:
            return {}
        
        # Get all employees in department and subdepartments
        subdepartments = self.get_all_subdepartments(department_id)
        all_dept_ids = [department_id] + [subdept.id for subdept in subdepartments]
        
        employees = self.db_session.query(Employee).filter(
            and_(Employee.department_id.in_(all_dept_ids), Employee.is_active == True)
        ).all()
        
        # Performance metrics specific to beverage industry
        sales_employees = [emp for emp in employees if 'sales' in emp.position.lower()]
        marketing_employees = [emp for emp in employees if 'marketing' in emp.position.lower()]
        production_employees = [emp for emp in employees if 'production' in emp.position.lower()]
        
        return {
            "department_id": department_id,
            "department_name": department.name,
            "function_type": department.function_type,
            "total_employees": len(employees),
            "sales_team_size": len(sales_employees),
            "marketing_team_size": len(marketing_employees),
            "production_team_size": len(production_employees),
            "territories_covered": len(set(emp.sales_territory for emp in sales_employees if emp.sales_territory)),
            "product_expertise_coverage": len(set(emp.product_expertise for emp in employees if emp.product_expertise))
        }
