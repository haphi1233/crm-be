from typing import Optional
from sqlalchemy.orm import Session

from app.models.user_model import User
from app.common.base_repository import BaseRepository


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
