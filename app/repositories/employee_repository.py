"""
Employee repository for organizational hierarchy management.
"""
from typing import Optional, List, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func, desc, asc
from datetime import datetime, date

from app.models.employee_model import Employee
from app.common.base_repository import BaseRepository
from app.helpers.paging import PaginationParams, Page


class EmployeeRepository(BaseRepository[Employee]):
    """Repository for Employee model with organizational-specific operations."""
    
    def __init__(self, db_session: Session) -> None:
        super().__init__(db_session, Employee)
    
    def get_by_employee_code(self, employee_code: str) -> Optional[Employee]:
        """Get employee by unique employee code."""
        return self.db_session.query(Employee).filter(Employee.employee_code == employee_code).first()
    
    def get_by_email(self, email: str) -> Optional[Employee]:
        """Get employee by email address."""
        return self.db_session.query(Employee).filter(Employee.email == email).first()
    
    def employee_code_exists(self, employee_code: str, exclude_id: Optional[int] = None) -> bool:
        """Check if employee code already exists."""
        query = self.db_session.query(Employee).filter(Employee.employee_code == employee_code)
        if exclude_id:
            query = query.filter(Employee.id != exclude_id)
        return query.first() is not None
    
    def email_exists(self, email: str, exclude_id: Optional[int] = None) -> bool:
        """Check if email already exists."""
        query = self.db_session.query(Employee).filter(Employee.email == email)
        if exclude_id:
            query = query.filter(Employee.id != exclude_id)
        return query.first() is not None
    
    def get_employees_by_company(self, company_id: int, params: PaginationParams) -> Page[Employee]:
        """Get employees filtered by company."""
        filters = {'company_id': company_id, 'is_active': True}
        return self.get_paginated(
            page=params.page,
            page_size=params.page_size,
            sort_by=params.sort_by,
            order=params.order,
            filters=filters
        )
    
    def get_employees_by_department(self, department_id: int, params: PaginationParams) -> Page[Employee]:
        """Get employees filtered by department."""
        filters = {'department_id': department_id, 'is_active': True}
        return self.get_paginated(
            page=params.page,
            page_size=params.page_size,
            sort_by=params.sort_by,
            order=params.order,
            filters=filters
        )
    
    def get_employees_by_manager(self, manager_id: int, include_indirect: bool = False) -> List[Employee]:
        """Get employees managed by a specific manager."""
        if not include_indirect:
            # Direct reports only
            return self.db_session.query(Employee).filter(
                and_(Employee.direct_manager_id == manager_id, Employee.is_active == True)
            ).order_by(Employee.full_name).all()
        
        # Include indirect reports recursively
        direct_reports = self.get_employees_by_manager(manager_id, False)
        all_reports = direct_reports.copy()
        
        for employee in direct_reports:
            indirect_reports = self.get_employees_by_manager(employee.id, True)
            all_reports.extend(indirect_reports)
        
        return all_reports
    
    def get_managers(self, company_id: Optional[int] = None, department_id: Optional[int] = None) -> List[Employee]:
        """Get all managers, optionally filtered by company or department."""
        query = self.db_session.query(Employee).filter(
            and_(Employee.is_manager == True, Employee.is_active == True)
        )
        
        if company_id:
            query = query.filter(Employee.company_id == company_id)
        if department_id:
            query = query.filter(Employee.department_id == department_id)
        
        return query.order_by(Employee.full_name).all()
    
    def get_employees_by_position(self, position: str, company_id: Optional[int] = None) -> List[Employee]:
        """Get employees by position/job title."""
        query = self.db_session.query(Employee).filter(
            and_(Employee.position.ilike(f"%{position}%"), Employee.is_active == True)
        )
        
        if company_id:
            query = query.filter(Employee.company_id == company_id)
        
        return query.order_by(Employee.full_name).all()
    
    def get_employees_by_job_level(self, job_level: str, company_id: Optional[int] = None) -> List[Employee]:
        """Get employees by job level."""
        query = self.db_session.query(Employee).filter(
            and_(Employee.job_level == job_level, Employee.is_active == True)
        )
        
        if company_id:
            query = query.filter(Employee.company_id == company_id)
        
        return query.order_by(Employee.full_name).all()
    
    def search_employees(self, search_term: str, company_id: Optional[int] = None, params: Optional[PaginationParams] = None) -> Page[Employee]:
        """Search employees by name, email, employee code, or position."""
        search_filter = or_(
            Employee.full_name.ilike(f"%{search_term}%"),
            Employee.first_name.ilike(f"%{search_term}%"),
            Employee.last_name.ilike(f"%{search_term}%"),
            Employee.email.ilike(f"%{search_term}%"),
            Employee.employee_code.ilike(f"%{search_term}%"),
            Employee.position.ilike(f"%{search_term}%")
        )
        
        query = self.db_session.query(Employee).filter(
            and_(search_filter, Employee.is_active == True)
        )
        
        if company_id:
            query = query.filter(Employee.company_id == company_id)
        
        if params:
            return self._paginate_query(query, params)
        else:
            return query.order_by(Employee.full_name).all()
    
    def get_employees_by_hire_date_range(self, start_date: date, end_date: date, company_id: Optional[int] = None) -> List[Employee]:
        """Get employees hired within a date range."""
        query = self.db_session.query(Employee).filter(
            and_(
                Employee.hire_date >= start_date,
                Employee.hire_date <= end_date,
                Employee.is_active == True
            )
        )
        
        if company_id:
            query = query.filter(Employee.company_id == company_id)
        
        return query.order_by(Employee.hire_date.desc()).all()
    
    def get_employees_on_probation(self, company_id: Optional[int] = None) -> List[Employee]:
        """Get employees currently on probation."""
        today = date.today()
        query = self.db_session.query(Employee).filter(
            and_(
                Employee.probation_end_date >= today,
                Employee.is_active == True
            )
        )
        
        if company_id:
            query = query.filter(Employee.company_id == company_id)
        
        return query.order_by(Employee.probation_end_date).all()
    
    def get_employees_with_expiring_contracts(self, days_ahead: int = 30, company_id: Optional[int] = None) -> List[Employee]:
        """Get employees with contracts expiring within specified days."""
        from datetime import timedelta
        end_date = date.today() + timedelta(days=days_ahead)
        
        query = self.db_session.query(Employee).filter(
            and_(
                Employee.contract_end_date <= end_date,
                Employee.contract_end_date >= date.today(),
                Employee.is_active == True
            )
        )
        
        if company_id:
            query = query.filter(Employee.company_id == company_id)
        
        return query.order_by(Employee.contract_end_date).all()
    
    def get_organizational_chart_data(self, company_id: Optional[int] = None, department_id: Optional[int] = None) -> List[Dict[str, Any]]:
        """Get organizational chart data for visualization."""
        query = self.db_session.query(Employee).filter(Employee.is_active == True)
        
        if company_id:
            query = query.filter(Employee.company_id == company_id)
        if department_id:
            query = query.filter(Employee.department_id == department_id)
        
        employees = query.all()
        
        chart_data = []
        for employee in employees:
            chart_data.append({
                "id": employee.id,
                "name": employee.full_name,
                "position": employee.position,
                "employee_code": employee.employee_code,
                "department_id": employee.department_id,
                "manager_id": employee.direct_manager_id,
                "is_manager": employee.is_manager,
                "job_level": employee.job_level,
                "email": employee.email
            })
        
        return chart_data
    
    def get_employee_statistics(self, company_id: Optional[int] = None, department_id: Optional[int] = None) -> Dict[str, Any]:
        """Get comprehensive employee statistics."""
        base_query = self.db_session.query(Employee).filter(Employee.is_active == True)
        
        if company_id:
            base_query = base_query.filter(Employee.company_id == company_id)
        if department_id:
            base_query = base_query.filter(Employee.department_id == department_id)
        
        # Total counts
        total_employees = base_query.count()
        total_managers = base_query.filter(Employee.is_manager == True).count()
        
        # Job level distribution
        job_levels = base_query.with_entities(
            Employee.job_level,
            func.count(Employee.id).label('count')
        ).group_by(Employee.job_level).all()
        
        # Employment type distribution
        employment_types = base_query.with_entities(
            Employee.employment_type,
            func.count(Employee.id).label('count')
        ).group_by(Employee.employment_type).all()
        
        # Gender distribution
        gender_dist = base_query.with_entities(
            Employee.gender,
            func.count(Employee.id).label('count')
        ).group_by(Employee.gender).all()
        
        # Average salary (if available)
        avg_salary = base_query.filter(Employee.salary.isnot(None)).with_entities(
            func.avg(Employee.salary)
        ).scalar()
        
        # Tenure analysis
        today = date.today()
        tenure_stats = base_query.with_entities(
            func.extract('year', func.age(today, Employee.hire_date)).label('years'),
            func.count(Employee.id).label('count')
        ).group_by(func.extract('year', func.age(today, Employee.hire_date))).all()
        
        return {
            "total_employees": total_employees,
            "total_managers": total_managers,
            "individual_contributors": total_employees - total_managers,
            "job_level_distribution": {level: count for level, count in job_levels if level},
            "employment_type_distribution": {emp_type: count for emp_type, count in employment_types if emp_type},
            "gender_distribution": {gender: count for gender, count in gender_dist if gender},
            "average_salary": float(avg_salary) if avg_salary else None,
            "tenure_distribution": {f"{int(years)}+ years": count for years, count in tenure_stats if years is not None}
        }
    
    def get_sales_team_metrics(self, company_id: Optional[int] = None) -> Dict[str, Any]:
        """Get sales team specific metrics for beverage industry."""
        query = self.db_session.query(Employee).filter(
            and_(
                Employee.is_active == True,
                or_(
                    Employee.position.ilike('%sales%'),
                    Employee.position.ilike('%account%'),
                    Employee.position.ilike('%business development%')
                )
            )
        )
        
        if company_id:
            query = query.filter(Employee.company_id == company_id)
        
        sales_employees = query.all()
        
        # Territory coverage
        territories = set()
        product_expertise = set()
        customer_portfolios = []
        
        for emp in sales_employees:
            if emp.sales_territory:
                territories.add(emp.sales_territory)
            if emp.product_expertise:
                product_expertise.add(emp.product_expertise)
            if emp.customer_portfolio:
                customer_portfolios.append(emp.customer_portfolio)
        
        return {
            "total_sales_staff": len(sales_employees),
            "territories_covered": len(territories),
            "product_expertise_areas": len(product_expertise),
            "customer_portfolio_diversity": len(customer_portfolios),
            "territories_list": list(territories),
            "sales_staff_details": [
                {
                    "employee_id": emp.id,
                    "name": emp.full_name,
                    "territory": emp.sales_territory,
                    "position": emp.position,
                    "job_level": emp.job_level
                } for emp in sales_employees
            ]
        }
