from sqlalchemy import Column, String, Boolean, DateTime, Integer, Enum, ForeignKey
from sqlalchemy.orm import relationship

from app.common.base_model import BareBaseModel
from app.common.enums.roles import Role

class User(BareBaseModel):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(Enum(Role), default=Role.USER, nullable=False)
    is_active = Column(Boolean, default=True)
    last_login = Column(DateTime)
    avatar = Column(String(500), nullable=True)  # URL hoặc file path
    
    # Organization relationship
    employee_id = Column(Integer, ForeignKey("employees.id"), nullable=True, unique=True)

    # Relationships
    refresh_tokens = relationship("RefreshToken", back_populates="user", cascade="all, delete-orphan")
    employee = relationship("Employee", back_populates="user", foreign_keys=[employee_id])
