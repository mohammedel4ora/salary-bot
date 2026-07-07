"""Overtime models."""

from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime

from app.database.db import Base


class OvertimeRecord(Base):
    """Individual overtime record."""

    __tablename__ = "overtime_records"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    date = Column(String(10), nullable=False)  # YYYY-MM-DD
    hours = Column(Float, nullable=False)
    is_friday = Column(Boolean, default=False)  # Friday work flag
    notes = Column(String(256), default="")
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="overtimes")

    def __repr__(self):
        return f"<OvertimeRecord {self.date} - {self.hours}h>"

    @property
    def effective_hours(self) -> float:
        """Calculate effective hours with multiplier."""
        from config.settings import rules
        if self.is_friday:
            return self.hours * rules.FRIDAY_MULTIPLIER
        return self.hours