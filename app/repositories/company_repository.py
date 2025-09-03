"""
Company repository for organizational hierarchy management.
"""
from typing import Optional, List, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func

from app.models.company_model import Company
from app.models.department_model import Department
from app.models.employee_model import Employee
from app.common.base_repository import BaseRepository
from app.helpers.paging import PaginationParams, Page


class CompanyRepository(BaseRepository[Company]):
    """Repository for Company model with organizational-specific operations."""
    
    def __init__(self, db_session: Session) -> None:
        super().__init__(db_session, Company)
    
    def get_by_code(self, code: str) -> Optional[Company]:
        """Get company by unique code."""
        return self.db_session.query(Company).filter(Company.code == code).first()
    
    def code_exists(self, code: str, exclude_id: Optional[int] = None) -> bool:
        """Check if company code already exists."""
        query = self.db_session.query(Company).filter(Company.code == code)
        if exclude_id:
            query = query.filter(Company.id != exclude_id)
        return query.first() is not None
    
    def get_companies_by_industry(self, industry: str, params: PaginationParams) -> Page[Company]:
        """Get companies filtered by industry."""
        filters = {'industry': industry, 'is_active': True}
        return self.get_paginated(
            page=params.page,
            page_size=params.page_size,
            sort_by=params.sort_by,
            order=params.order,
            filters=filters
        )
    
    def get_companies_by_market_segment(self, market_segment: str, params: PaginationParams) -> Page[Company]:
        """Get companies filtered by market segment."""
        filters = {'market_segment': market_segment, 'is_active': True}
        return self.get_paginated(
            page=params.page,
            page_size=params.page_size,
            sort_by=params.sort_by,
            order=params.order,
            filters=filters
        )
    
    def get_parent_companies(self) -> List[Company]:
        """Get all parent companies."""
        return self.db_session.query(Company).filter(
            and_(Company.is_parent_company == True, Company.is_active == True)
        ).all()
    
    def get_subsidiary_companies(self, parent_company_id: int) -> List[Company]:
        """Get all subsidiary companies of a parent company."""
        return self.db_session.query(Company).filter(
            and_(
                Company.parent_company_id == parent_company_id,
                Company.is_active == True
            )
        ).all()
    
    def get_company_statistics(self, company_id: int) -> Dict[str, Any]:
        """Get comprehensive statistics for a company."""
        company = self.get_by_id(company_id)
        if not company:
            return {}
        
        # Department statistics
        dept_count = self.db_session.query(func.count(Department.id)).filter(
            and_(Department.company_id == company_id, Department.is_active == True)
        ).scalar()
        
        # Employee statistics
        emp_count = self.db_session.query(func.count(Employee.id)).filter(
            and_(Employee.company_id == company_id, Employee.is_active == True)
        ).scalar()
        
        active_emp_count = self.db_session.query(func.count(Employee.id)).filter(
            and_(
                Employee.company_id == company_id,
                Employee.is_active == True,
                Employee.termination_date.is_(None)
            )
        ).scalar()
        
        # Department function distribution
        dept_functions = self.db_session.query(
            Department.function_type,
            func.count(Department.id).label('count')
        ).filter(
            and_(Department.company_id == company_id, Department.is_active == True)
        ).group_by(Department.function_type).all()
        
        # Employee level distribution
        emp_levels = self.db_session.query(
            Employee.job_level,
            func.count(Employee.id).label('count')
        ).filter(
            and_(Employee.company_id == company_id, Employee.is_active == True)
        ).group_by(Employee.job_level).all()
        
        return {
            "company_info": {
                "id": company.id,
                "name": company.name,
                "code": company.code,
                "industry": company.industry,
                "market_segment": company.market_segment
            },
            "statistics": {
                "total_departments": dept_count,
                "total_employees": emp_count,
                "active_employees": active_emp_count,
                "inactive_employees": emp_count - active_emp_count
            },
            "department_functions": {func_type: count for func_type, count in dept_functions if func_type},
            "employee_levels": {level: count for level, count in emp_levels if level}
        }
    
    def search_companies(self, search_term: str, params: PaginationParams) -> Page[Company]:
        """Search companies by name, code, or industry."""
        search_filter = or_(
            Company.name.ilike(f"%{search_term}%"),
            Company.code.ilike(f"%{search_term}%"),
            Company.industry.ilike(f"%{search_term}%")
        )
        
        query = self.db_session.query(Company).filter(
            and_(search_filter, Company.is_active == True)
        )
        
        return self._paginate_query(query, params)
    
    def get_beverage_industry_companies(self, params: PaginationParams) -> Page[Company]:
        """Get companies specifically in beverage industry."""
        beverage_keywords = ['beverage', 'drink', 'alcohol', 'beer', 'wine', 'coffee', 'tea', 'juice', 'water']
        
        industry_filters = [Company.industry.ilike(f"%{keyword}%") for keyword in beverage_keywords]
        segment_filters = [Company.market_segment.ilike(f"%{keyword}%") for keyword in beverage_keywords]
        
        query = self.db_session.query(Company).filter(
            and_(
                or_(or_(*industry_filters), or_(*segment_filters)),
                Company.is_active == True
            )
        )
        
        return self._paginate_query(query, params)
    
    def get_companies_with_metrics(self) -> List[Dict[str, Any]]:
        """Get all companies with basic metrics for dashboard."""
        companies = self.db_session.query(Company).filter(Company.is_active == True).all()
        
        result = []
        for company in companies:
            stats = self.get_company_statistics(company.id)
            result.append({
                "company": company,
                "metrics": stats["statistics"],
                "department_count": stats["statistics"]["total_departments"],
                "employee_count": stats["statistics"]["total_employees"]
            })
        
        return result
