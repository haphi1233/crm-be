from typing import Optional, List
from sqlalchemy.orm import Session

from app.models.user_model import User
from app.common.base_repository import BaseRepository


class UserRepository(BaseRepository[User]):
    """
    Repository for User model providing specific database operations.
    """
    
    def __init__(self, db_session: Session) -> None:
        super().__init__(db_session, User)

    def get_by_email(self, email: str) -> Optional[User]:
        return self.get_by_field('email', email)

    def get_active_users(self) -> List[User]:
        return self.get_by_filters({'is_active': True})

    def get_users_by_role(self, role: str) -> List[User]:
        return self.get_by_filters({'role': role})

    def email_exists(self, email: str, exclude_user_id: Optional[int] = None) -> bool:
        query = self.db_session.query(User).filter(User.email == email)
        
        if exclude_user_id:
            query = query.filter(User.id != exclude_user_id)
            
        return query.first() is not None

    def create_user(self, full_name: str, email: str, hashed_password: str, 
                   is_active: bool = True, role: str = 'guest') -> User:
        return self.create(
            full_name=full_name,
            email=email,
            hashed_password=hashed_password,
            is_active=is_active,
            role=role
        )

    def update_user_profile(self, user_id: int, full_name: Optional[str] = None, 
                          email: Optional[str] = None, 
                          hashed_password: Optional[str] = None) -> Optional[User]:
        update_data = {}
        
        if full_name is not None:
            update_data['full_name'] = full_name
        if email is not None:
            update_data['email'] = email
        if hashed_password is not None:
            update_data['hashed_password'] = hashed_password
            
        return self.update(user_id, **update_data)

    def update_user_status(self, user_id: int, is_active: bool) -> Optional[User]:
        return self.update(user_id, is_active=is_active)

    def update_user_role(self, user_id: int, role: str) -> Optional[User]:
        return self.update(user_id, role=role)

    def update_last_login(self, user_id: int, last_login_time) -> Optional[User]:
        return self.update(user_id, last_login=last_login_time)
