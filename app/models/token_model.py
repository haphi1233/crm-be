from datetime import datetime, timedelta
from sqlalchemy import Column, String, DateTime, Integer, ForeignKey, Boolean
from sqlalchemy.orm import relationship

from app.common.base_model import BareBaseModel


class RefreshToken(BareBaseModel):
    """
    RefreshToken model for storing refresh tokens.
    """
    __tablename__ = "refresh_tokens"
    
    token = Column(String(512), unique=True, index=True, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    expires_at = Column(DateTime, nullable=False)
    is_revoked = Column(Boolean, default=False, nullable=False)
    device_info = Column(String(255), nullable=True)  # Optional device tracking
    
    # Relationship
    user = relationship("User", back_populates="refresh_tokens")
    
    def is_expired(self) -> bool:
        """Check if refresh token is expired."""
        return datetime.now() > self.expires_at
    
    def is_valid(self) -> bool:
        """Check if refresh token is valid (not expired and not revoked)."""
        return not self.is_expired() and not self.is_revoked
    
    @classmethod
    def create_expires_at(cls, days: int = 30) -> datetime:
        """Create expiration datetime for refresh token."""
        return datetime.now() + timedelta(days=days)
