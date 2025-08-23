from abc import ABC
from typing import Generic, TypeVar, Optional, List, Type, Any, Dict
from sqlalchemy.orm import Session
from sqlalchemy import and_

T = TypeVar('T')


class BaseRepository(Generic[T], ABC):
    """
    Abstract base repository providing common CRUD operations.
    All concrete repositories should inherit from this class.
    """
    
    def __init__(self, db_session: Session, model: Type[T]) -> None:
        """
        Initialize repository with database session and model class.
        
        Args:
            db_session: SQLAlchemy database session
            model: SQLAlchemy model class
        """
        self.db_session = db_session
        self.model = model

    def create(self, **kwargs: Any) -> T:
        """
        Create a new record in the database.
        
        Args:
            **kwargs: Field values for the new record
            
        Returns:
            Created model instance
        """
        instance = self.model(**kwargs)
        self.db_session.add(instance)
        self.db_session.commit()
        self.db_session.refresh(instance)
        return instance

    def get_by_id(self, record_id: int) -> Optional[T]:
        """
        Get a record by its ID.
        
        Args:
            record_id: Primary key of the record
            
        Returns:
            Model instance if found, None otherwise
        """
        return self.db_session.query(self.model).get(record_id)

    def get_by_field(self, field_name: str, value: Any) -> Optional[T]:
        """
        Get a single record by field value.
        
        Args:
            field_name: Name of the field to filter by
            value: Value to search for
            
        Returns:
            Model instance if found, None otherwise
        """
        return self.db_session.query(self.model).filter(
            getattr(self.model, field_name) == value
        ).first()

    def get_all(self, limit: Optional[int] = None, offset: Optional[int] = None) -> List[T]:
        """
        Get all records with optional pagination.
        
        Args:
            limit: Maximum number of records to return
            offset: Number of records to skip
            
        Returns:
            List of model instances
        """
        query = self.db_session.query(self.model)
        
        if offset is not None:
            query = query.offset(offset)
        if limit is not None:
            query = query.limit(limit)
            
        return query.all()

    def get_by_filters(self, filters: Dict[str, Any]) -> List[T]:
        """
        Get records by multiple filters.
        
        Args:
            filters: Dictionary of field names and values to filter by
            
        Returns:
            List of model instances matching the filters
        """
        conditions = []
        for field_name, value in filters.items():
            conditions.append(getattr(self.model, field_name) == value)
        
        return self.db_session.query(self.model).filter(and_(*conditions)).all()

    def update(self, record_id: int, **kwargs: Any) -> Optional[T]:
        """
        Update a record by ID.
        
        Args:
            record_id: Primary key of the record to update
            **kwargs: Field values to update
            
        Returns:
            Updated model instance if found, None otherwise
        """
        instance = self.get_by_id(record_id)
        if not instance:
            return None
            
        for field_name, value in kwargs.items():
            if hasattr(instance, field_name):
                setattr(instance, field_name, value)
        
        self.db_session.commit()
        self.db_session.refresh(instance)
        return instance

    def delete(self, record_id: int) -> bool:
        """
        Delete a record by ID.
        
        Args:
            record_id: Primary key of the record to delete
            
        Returns:
            True if record was deleted, False if not found
        """
        instance = self.get_by_id(record_id)
        if not instance:
            return False
            
        self.db_session.delete(instance)
        self.db_session.commit()
        return True

    def exists(self, record_id: int) -> bool:
        """
        Check if a record exists by ID.
        
        Args:
            record_id: Primary key to check
            
        Returns:
            True if record exists, False otherwise
        """
        return self.db_session.query(
            self.db_session.query(self.model).filter(
                self.model.id == record_id
            ).exists()
        ).scalar()

    def count(self, filters: Optional[Dict[str, Any]] = None) -> int:
        """
        Count records with optional filters.
        
        Args:
            filters: Optional dictionary of field names and values to filter by
            
        Returns:
            Number of records matching the criteria
        """
        query = self.db_session.query(self.model)
        
        if filters:
            conditions = []
            for field_name, value in filters.items():
                conditions.append(getattr(self.model, field_name) == value)
            query = query.filter(and_(*conditions))
        
        return query.count()
