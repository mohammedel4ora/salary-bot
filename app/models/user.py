"""User model - stores per-user configuration."""

from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime
from sqlalchemy.orm import relationship
from datetime import datetime

from app.database.db import Base


class User(Base):
    """Per-user configuration and data."""

    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    telegram_id = Column(String(64), unique=True, index=True, nullable=False)
    name = Column(String(128), default="")
    base_salary = Column(Float, default=0.0)
    service_start_date = Column(String(10), default="")  # YYYY-MM-DD
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    vacations = relationship("VacationRecord", back_populates="user", cascade="all, delete-orphan")
    overtimes = relationship("OvertimeRecord", back_populates="user", cascade="all, delete-orphan")
    allowances = relationship("SalaryAllowance", back_populates="user", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<User {self.telegram_id} - {self.name}>"

    @property
    def has_complete_profile(self) -> bool:
        """Check if user has basic setup complete."""
        return bool(self.base_salary and self.service_start_date)