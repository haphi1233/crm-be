from sqlalchemy import Column, String, Boolean, DateTime
from sqlalchemy.orm import relationship

from app.common.base_model import BareBaseModel


class User(BareBaseModel):
    full_name = Column(String, index=True)
    email = Column(String, unique=True, index=True)
    hashed_password = Column(String(255))
    is_active = Column(Boolean, default=True)
    role = Column(String, default='user')  # Changed default to 'user'
    last_login = Column(DateTime)
    avatar = Column(String(500), nullable=True)  # URL hoặc file path
    
    # Relationship
    refresh_tokens = relationship("RefreshToken", back_populates="user", cascade="all, delete-orphan")
