"""Monthly snapshot model."""

from sqlalchemy import Column, Integer, Float, String, DateTime
from datetime import datetime

from app.database.db import Base


class MonthlySnapshot(Base):
    """Monthly salary calculation snapshot for historical record."""

    __tablename__ = "monthly_salary_snapshots"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, nullable=False, index=True)

    year = Column(Integer, nullable=False)
    month = Column(Integer, nullable=False)  # 1-12

    base_salary = Column(Float, default=0.0)
    incentive = Column(Float, default=0.0)  # الحافز الشهري
    total_allowances = Column(Float, default=0.0)
    total_deductions = Column(Float, default=0.0)
    gross_salary = Column(Float, default=0.0)
    net_salary = Column(Float, default=0.0)

    vacation_days_taken = Column(Integer, default=0)
    overtime_hours = Column(Float, default=0.0)
    overtime_amount = Column(Float, default=0.0)

    generated_at = Column(DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<MonthlySnapshot {self.year}-{self.month} net={self.net_salary}>"