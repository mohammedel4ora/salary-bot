"""Vacation models."""

from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime

from app.database.db import Base


class LeaveType(Base):
    """Leave type configuration."""

    __tablename__ = "leave_types"

    id = Column(Integer, primary_key=True)
    name = Column(String(32), unique=True, nullable=False)
    annual_total_days = Column(Integer, default=0)
    is_paid = Column(Boolean, default=True)

    # Relationships
    records = relationship("VacationRecord", back_populates="leave_type")

    def __repr__(self):
        return f"<LeaveType {self.name}>"


class VacationRecord(Base):
    """Individual vacation record."""

    __tablename__ = "vacation_records"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    leave_type_id = Column(Integer, ForeignKey("leave_types.id"), nullable=False)

    start_date = Column(String(10), nullable=False)  # YYYY-MM-DD
    end_date = Column(String(10), nullable=False)    # YYYY-MM-DD
    days_count = Column(Integer, nullable=False)
    notes = Column(String(256), default="")
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="vacations")
    leave_type = relationship("LeaveType", back_populates="records")

    def __repr__(self):
        return f"<VacationRecord {self.start_date} to {self.end_date}>"

    @property
    def leave_type_name(self) -> str:
        return self.leave_type.name if self.leave_type else ""