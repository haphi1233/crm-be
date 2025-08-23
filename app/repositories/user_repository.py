from typing import Optional, List
from sqlalchemy.orm import Session

from app.models.user_model import User
from app.common.base_repository import BaseRepository


class UserRepository(BaseRepository[User]):
    """
    Repository for User model providing specific database operations.
    """
    
    def __init__(self, db_session: Session) -> None:
        """
        Initialize UserRepository with database session.
        
        Args:
            db_session: SQLAlchemy database session
        """
        super().__init__(db_session, User)

    def get_by_email(self, email: str) -> Optional[User]:
        """
        Get user by email address.
        
        Args:
            email: Email address to search for
            
        Returns:
            User instance if found, None otherwise
        """
        return self.get_by_field('email', email)

    def get_active_users(self) -> List[User]:
        """
        Get all active users.
        
        Returns:
            List of active user instances
        """
        return self.get_by_filters({'is_active': True})

    def get_users_by_role(self, role: str) -> List[User]:
        """
        Get users by role.
        
        Args:
            role: Role name to filter by
            
        Returns:
            List of user instances with the specified role
        """
        return self.get_by_filters({'role': role})

    def email_exists(self, email: str, exclude_user_id: Optional[int] = None) -> bool:
        """
        Check if email already exists in database.
        
        Args:
            email: Email address to check
            exclude_user_id: User ID to exclude from check (for updates)
            
        Returns:
            True if email exists, False otherwise
        """
        query = self.db_session.query(User).filter(User.email == email)
        
        if exclude_user_id:
            query = query.filter(User.id != exclude_user_id)
            
        return query.first() is not None

    def create_user(self, full_name: str, email: str, hashed_password: str, 
                   is_active: bool = True, role: str = 'guest') -> User:
        """
        Create a new user with specified attributes.
        
        Args:
            full_name: User's full name
            email: User's email address
            hashed_password: Hashed password
            is_active: Whether user is active (default: True)
            role: User role (default: 'guest')
            
        Returns:
            Created user instance
        """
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
        """
        Update user profile information.
        
        Args:
            user_id: ID of the user to update
            full_name: New full name (optional)
            email: New email (optional)
            hashed_password: New hashed password (optional)
            
        Returns:
            Updated user instance if found, None otherwise
        """
        update_data = {}
        
        if full_name is not None:
            update_data['full_name'] = full_name
        if email is not None:
            update_data['email'] = email
        if hashed_password is not None:
            update_data['hashed_password'] = hashed_password
            
        return self.update(user_id, **update_data)

    def update_user_status(self, user_id: int, is_active: bool) -> Optional[User]:
        """
        Update user active status.
        
        Args:
            user_id: ID of the user to update
            is_active: New active status
            
        Returns:
            Updated user instance if found, None otherwise
        """
        return self.update(user_id, is_active=is_active)

    def update_user_role(self, user_id: int, role: str) -> Optional[User]:
        """
        Update user role.
        
        Args:
            user_id: ID of the user to update
            role: New role
            
        Returns:
            Updated user instance if found, None otherwise
        """
        return self.update(user_id, role=role)

    def update_last_login(self, user_id: int, last_login_time) -> Optional[User]:
        """
        Update user's last login time.
        
        Args:
            user_id: ID of the user to update
            last_login_time: Last login datetime
            
        Returns:
            Updated user instance if found, None otherwise
        """
        return self.update(user_id, last_login=last_login_time)
