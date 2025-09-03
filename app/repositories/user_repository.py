from typing import Optional, List
from sqlalchemy.orm import Session

from app.models.user_model import User
from app.common.base_repository import BaseRepository
from app.helpers.paging import PaginationParams, Page


class UserRepository(BaseRepository[User]):
    """
    Repository for User model with domain-specific operations.
    Most operations use base repository methods directly.
    """
    
    def __init__(self, db_session: Session) -> None:
        super().__init__(db_session, User)

    def get_by_email(self, email: str) -> Optional[User]:
        """Get user by email address."""
        users = self.find(filters={'email': email})
        return users[0] if users else None

    def email_exists(self, email: str, exclude_user_id: Optional[int] = None) -> bool:
        """Check if email already exists, optionally excluding a user ID."""
        query = self.db_session.query(User).filter(User.email == email)
        
        if exclude_user_id:
            query = query.filter(User.id != exclude_user_id)
            
        return query.first() is not None

    def update_last_login(self, user_id: int, last_login_time) -> Optional[User]:
        return self.update(user_id, last_login=last_login_time)
    
    def get_users_by_roles(self, roles: List[str], params: PaginationParams) -> Page[User]:
        """Get paginated users filtered by roles."""
        filters = {'role': roles}  # This will be handled by BaseRepository as IN query
        
        return self.get_paginated(
            page=params.page,
            page_size=params.page_size,
            sort_by=params.sort_by,
            order=params.order,
            filters=filters
        )
