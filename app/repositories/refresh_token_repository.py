import secrets
from datetime import datetime, timedelta
from typing import Optional, List
from sqlalchemy.orm import Session

from app.models.token_model import RefreshToken
from app.common.base_repository import BaseRepository
from app.models.user_model import User


class RefreshTokenRepository(BaseRepository[RefreshToken]):
    """
    Repository for RefreshToken model providing token management operations.
    """
    
    def __init__(self, db_session: Session) -> None:
        """
        Initialize RefreshTokenRepository with database session.
        
        Args:
            db_session: SQLAlchemy database session
        """
        super().__init__(db_session, RefreshToken)

    def create_refresh_token(self, user: User, device_info: Optional[str] = None, 
                           expires_days: int = 30) -> RefreshToken:
        """
        Create a new refresh token for user.
        
        Args:
            user_id: User ID to create token for
            device_info: Optional device information
            expires_days: Token expiration in days (default: 30)
            
        Returns:
            Created refresh token instance
        """
        token = self._generate_token()
        expires_at = datetime.now() + timedelta(days=expires_days)
        
        return self.create(
            token=token,
            user_id=user.id,
            expires_at=expires_at,
            device_info=device_info,
            is_revoked=False
        )

    def get_by_token(self, token: str) -> Optional[RefreshToken]:
        """
        Get refresh token by token string.
        
        Args:
            token: Token string to search for
            
        Returns:
            RefreshToken instance if found, None otherwise
        """
        return self.get_by_field('token', token)

    def get_user_tokens(self, user_id: int, include_revoked: bool = False) -> List[RefreshToken]:
        """
        Get all refresh tokens for a user.
        
        Args:
            user_id: User ID to get tokens for
            include_revoked: Whether to include revoked tokens
            
        Returns:
            List of refresh token instances
        """
        filters = {'user_id': user_id}
        if not include_revoked:
            filters['is_revoked'] = False
            
        return self.get_by_filters(filters)

    def get_valid_user_tokens(self, user_id: int) -> List[RefreshToken]:
        """
        Get all valid (non-expired, non-revoked) refresh tokens for a user.
        
        Args:
            user_id: User ID to get tokens for
            
        Returns:
            List of valid refresh token instances
        """
        now = datetime.now()
        return self.db_session.query(RefreshToken).filter(
            RefreshToken.user_id == user_id,
            RefreshToken.is_revoked == False,
            RefreshToken.expires_at > now
        ).all()

    def revoke_token(self, token: str) -> bool:
        """
        Revoke a refresh token.
        
        Args:
            token: Token string to revoke
            
        Returns:
            True if token was revoked, False if not found
        """
        refresh_token = self.get_by_token(token)
        if not refresh_token:
            return False
            
        refresh_token.is_revoked = True
        self.db_session.commit()
        return True

    def revoke_user_tokens(self, user_id: int, exclude_token: Optional[str] = None) -> int:
        """
        Revoke all refresh tokens for a user.
        
        Args:
            user_id: User ID to revoke tokens for
            exclude_token: Optional token to exclude from revocation
            
        Returns:
            Number of tokens revoked
        """
        query = self.db_session.query(RefreshToken).filter(
            RefreshToken.user_id == user_id,
            RefreshToken.is_revoked == False
        )
        
        if exclude_token:
            query = query.filter(RefreshToken.token != exclude_token)
        
        tokens = query.all()
        count = len(tokens)
        
        for token in tokens:
            token.is_revoked = True
            
        self.db_session.commit()
        return count

    def cleanup_expired_tokens(self) -> int:
        """
        Remove all expired refresh tokens from database.
        
        Returns:
            Number of tokens removed
        """
        now = datetime.now()
        expired_tokens = self.db_session.query(RefreshToken).filter(
            RefreshToken.expires_at <= now
        ).all()
        
        count = len(expired_tokens)
        for token in expired_tokens:
            self.db_session.delete(token)
            
        self.db_session.commit()
        return count

    def validate_token(self, token: str) -> tuple[bool, Optional[RefreshToken]]:
        """
        Validate a refresh token.
        
        Args:
            token: Token string to validate
            
        Returns:
            Tuple of (is_valid, refresh_token_instance)
        """
        refresh_token = self.get_by_token(token)
        
        if not refresh_token:
            return False, None
            
        if refresh_token.is_revoked:
            return False, refresh_token
            
        if refresh_token.is_expired():
            return False, refresh_token
            
        return True, refresh_token

    def rotate_token(self, old_token: str, device_info: Optional[str] = None) -> Optional[RefreshToken]:
        """
        Rotate a refresh token (revoke old, create new).
        
        Args:
            old_token: Old token to revoke
            device_info: Optional device information for new token
            
        Returns:
            New refresh token if rotation successful, None otherwise
        """
        is_valid, old_refresh_token = self.validate_token(old_token)
        
        if not is_valid or not old_refresh_token:
            return None
            
        # Revoke old token
        old_refresh_token.is_revoked = True
        
        # Create new token - need to get user object
        user = old_refresh_token.user  # Assuming relationship exists
        new_token = self.create_refresh_token(
            user=user,
            device_info=device_info or old_refresh_token.device_info
        )
        
        return new_token

    def _generate_token(self) -> str:
        """
        Generate a secure random token.
        
        Returns:
            Random token string
        """
        return secrets.token_urlsafe(64)
