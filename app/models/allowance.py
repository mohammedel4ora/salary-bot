"""Allowance models."""

from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime

from app.database.db import Base


class AllowanceType(Base):
    """Type of allowance/bonus."""

    __tablename__ = "allowance_types"

    id = Column(Integer, primary_key=True)
    name = Column(String(64), unique=True, nullable=False)
    is_percentage = Column(Boolean, default=False)
    is_taxable = Column(Boolean, default=True)
    priority = Column(Integer, default=0)  # For ordering

    # Relationships
    salary_allowances = relationship("SalaryAllowance", back_populates="allowance_type")

    def __repr__(self):
        return f"<AllowanceType {self.name}>"


class SalaryAllowance(Base):
    """Monthly allowance record for a user."""

    __tablename__ = "salary_allowances"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    allowance_type_id = Column(Integer, ForeignKey("allowance_types.id"), nullable=False)

    month = Column(Integer, nullable=False)  # 1-12
    year = Column(Integer, nullable=False)
    amount_override = Column(Float, nullable=True)  # Override calculated amount

    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="allowances")
    allowance_type = relationship("AllowanceType", back_populates="salary_allowances")

    def __repr__(self):
        return f"<SalaryAllowance {self.allowance_type.name} {self.year}-{self.month}>"