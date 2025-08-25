from abc import ABC
from typing import Any, Dict, List, Optional, Type, TypeVar, Generic
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_
from app.core.database import safe_db_operation
from app.helpers.exception_handler import NotFoundException
from app.helpers.paging import Page
from app.common.base_schema import MetadataSchema
from app.common.constants.response import ErrorMessages, ResponseCodes

T = TypeVar('T')

class BaseRepository(Generic[T], ABC):
    """
    Base repository with essential CRUD operations.
    Simplified to avoid code duplication.
    """
    
    def __init__(self, db_session: Session, model: Type[T]) -> None:
        self.db_session = db_session
        self.model = model

    def create(self, **kwargs: Any) -> T:
        """Create new record."""
        def _create_operation():
            instance = self.model(**kwargs)
            self.db_session.add(instance)
            self.db_session.flush()
            self.db_session.refresh(instance)
            return instance
        
        return safe_db_operation(self.db_session, _create_operation)

    def get_by_id(self, record_id: Any) -> Optional[T]:
        """Get single record by ID."""
        try:
            return self.db_session.get(self.model, record_id)
        except Exception:
            return self.db_session.query(self.model).filter(
                self.model.id == record_id
            ).first()

    def find(self, 
             filters: Optional[Dict[str, Any]] = None,
             search_fields: Optional[Dict[str, str]] = None,
             page: Optional[int] = None,
             page_size: Optional[int] = None,
             sort_by: Optional[str] = None,
             order: str = 'asc') -> Any:
        """
        Universal find method with filtering, search, and pagination.
        
        Args:
            filters: Exact match filters {field: value}
            search_fields: Text search {field: search_term} 
            page: Page number for pagination
            page_size: Items per page
            sort_by: Field to sort by
            order: 'asc' or 'desc'
            
        Returns:
            List[T] if no pagination, Page object if paginated
        """
        query = self.db_session.query(self.model)
        
        # Apply exact filters
        if filters:
            conditions = []
            for field_name, value in filters.items():
                if hasattr(self.model, field_name):
                    conditions.append(getattr(self.model, field_name) == value)
            if conditions:
                query = query.filter(and_(*conditions))
        
        # Apply search filters
        if search_fields:
            search_conditions = []
            for field_name, search_term in search_fields.items():
                if hasattr(self.model, field_name) and search_term:
                    field = getattr(self.model, field_name)
                    search_conditions.append(field.ilike(f"%{search_term}%"))
            if search_conditions:
                query = query.filter(or_(*search_conditions))
        
        # Apply sorting
        if sort_by and hasattr(self.model, sort_by):
            sort_field = getattr(self.model, sort_by)
            if order == 'desc':
                query = query.order_by(sort_field.desc())
            else:
                query = query.order_by(sort_field.asc())
        
        # Return without pagination
        if page is None or page_size is None:
            return query.all()
        
        # Apply pagination
        total = query.count()
        offset = (page - 1) * page_size
        items = query.offset(offset).limit(page_size).all()
        
        metadata = MetadataSchema(
            current_page=page,
            page_size=page_size,
            total_items=total
        )
        
        return Page.create(
            code=ResponseCodes.SUCCESS,
            message="Success",
            data=items,
            metadata=metadata
        )

    def update(self, record_id: int, **kwargs: Any) -> T:
        """Update record by ID."""
        def _update_operation():
            instance = self.get_by_id(record_id)
            if not instance:
                raise NotFoundException(ErrorMessages.NOT_FOUND)
                
            for field_name, value in kwargs.items():
                if hasattr(instance, field_name):
                    setattr(instance, field_name, value)
            
            self.db_session.flush()
            self.db_session.refresh(instance)
            return instance
        
        return safe_db_operation(self.db_session, _update_operation)

    def delete(self, record_id: int) -> bool:
        """Delete record by ID."""
        instance = self.get_by_id(record_id)
        if not instance:
            return False
            
        self.db_session.delete(instance)
        self.db_session.commit()
        return True

    def exists(self, record_id: int) -> bool:
        """Check if record exists."""
        return self.db_session.query(
            self.db_session.query(self.model).filter(
                self.model.id == record_id
            ).exists()
        ).scalar()

    def count(self, filters: Optional[Dict[str, Any]] = None) -> int:
        """Count records with optional filters."""
        query = self.db_session.query(self.model)
        
        if filters:
            conditions = []
            for field_name, value in filters.items():
                if hasattr(self.model, field_name):
                    conditions.append(getattr(self.model, field_name) == value)
            if conditions:
                query = query.filter(and_(*conditions))
        
        return query.count()
