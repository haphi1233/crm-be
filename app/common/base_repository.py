from abc import ABC
from typing import Any, Dict, List, Optional, Type, TypeVar, Generic
from sqlalchemy.orm import Session
from sqlalchemy import and_
from app.core.database import safe_db_operation
from app.helpers.exception_handler import NotFoundException
from app.helpers.exception_handler import ValidationException, BusinessLogicException
from app.helpers.paging import Page
from app.common.base_schema import MetadataSchema
from app.common.constants.response import ErrorMessages, ResponseCodes
T = TypeVar('T')
class BaseRepository(Generic[T], ABC):
    
    def __init__(self, db_session: Session, model: Type[T]) -> None:
        self.db_session = db_session
        self.model = model

    def create(self, **kwargs: Any) -> T:
        def _create_operation():
            instance = self.model(**kwargs)
            self.db_session.add(instance)
            self.db_session.flush()  # Flush to get ID before commit
            self.db_session.refresh(instance)
            return instance
        
        return safe_db_operation(self.db_session, _create_operation)

    def get(self, record_id: Any) -> Optional[T]:
        try:
            return self.db_session.get(self.model, record_id)
        except Exception:
            return self.db_session.query(self.model).filter(
                self.model.id == record_id
            ).first()

    def get_by_id(self, record_id: int) -> Optional[T]:
        return self.get(record_id)

    def get_by_field(self, field_name: str, value: Any) -> Optional[T]:
        return self.db_session.query(self.model).filter(
            getattr(self.model, field_name) == value
        ).first()

    def get_all(self, limit: Optional[int] = None, offset: Optional[int] = None) -> List[T]:
        query = self.db_session.query(self.model)
        
        if offset is not None:
            query = query.offset(offset)
        if limit is not None:
            query = query.limit(limit)
            
        return query.all()

    def get_by_filters(self, filters: Dict[str, Any]) -> List[T]:
        conditions = []
        for field_name, value in filters.items():
            conditions.append(getattr(self.model, field_name) == value)
        
        return self.db_session.query(self.model).filter(and_(*conditions)).all()

    def update(self, record_id: int, update_data: dict = None, **kwargs: Any) -> T:
        def _update_operation():
            instance = self.get(record_id)
            if not instance:
                raise NotFoundException(ErrorMessages.NOT_FOUND)
            
            # Handle both dict parameter and **kwargs
            fields_to_update = {}
            if update_data:
                fields_to_update.update(update_data)
            if kwargs:
                fields_to_update.update(kwargs)
                
            for field_name, value in fields_to_update.items():
                if hasattr(instance, field_name):
                    setattr(instance, field_name, value)
            
            self.db_session.flush()
            self.db_session.refresh(instance)
            return instance
        
        return safe_db_operation(self.db_session, _update_operation)

    def delete(self, record_id: int) -> bool:
        instance = self.get_by_id(record_id)
        if not instance:
            return False
            
        self.db_session.delete(instance)
        self.db_session.commit()
        return True

    def exists(self, record_id: int) -> bool:
        return self.db_session.query(
            self.db_session.query(self.model).filter(
                self.model.id == record_id
            ).exists()
        ).scalar()

    def count(self, filters: Optional[Dict[str, Any]] = None) -> int:
        query = self.db_session.query(self.model)
        
        if filters:
            conditions = []
            for field_name, value in filters.items():
                conditions.append(getattr(self.model, field_name) == value)
            query = query.filter(and_(*conditions))
        
        return query.count()
    
    def get_paginated(self, params) -> Any:
        
        query = self.db_session.query(self.model)
        
        # Apply sorting if specified
        if hasattr(params, 'sort_by') and params.sort_by:
            sort_field = getattr(self.model, params.sort_by, None)
            if sort_field:
                if hasattr(params, 'order') and params.order == 'desc':
                    query = query.order_by(sort_field.desc())
                else:
                    query = query.order_by(sort_field.asc())
        
        # Get total count
        total = query.count()
        
        # Apply pagination
        offset = (params.page - 1) * params.page_size
        items = query.offset(offset).limit(params.page_size).all()
        
        # Create metadata
        metadata = MetadataSchema(
            current_page=params.page,
            page_size=params.page_size,
            total_items=total
        )
        
        return Page.create(
            code= ResponseCodes.SUCCESS,
            message="Success",
            data=items,
            metadata=metadata
        )
