"""Salary calculator service."""

from datetime import datetime, date
from dateutil.relativedelta import relativedelta
from typing import Optional, Tuple
from sqlalchemy.orm import Session

from app.models.user import User
from app.models.vacation import VacationRecord, LeaveType
from app.models.overtime import OvertimeRecord
from app.models.allowance import SalaryAllowance
from app.models.snapshot import MonthlySnapshot
from config.settings import rules


class SalaryCalculator:
    """Calculate monthly salary based on user data and work rules."""

    def __init__(self, db: Session, user: User):
        self.db = db
        self.user = user

    def get_accounting_period(self, year: int, month: int) -> Tuple[date, date]:
        """Get the accounting period for a given month.
        Period is from day 26 of previous month to day 25 of current month.
        """
        # Start: 26th of previous month
        if month == 1:
            start_date = date(year - 1, 12, 26)
        else:
            start_date = date(year, month - 1, 26)

        # End: 25th of current month
        end_date = date(year, month, 25)

        return start_date, end_date

    def get_vacations_in_period(self, start_date: date, end_date: date) -> list:
        """Get all vacations for user within the accounting period."""
        vacations = self.db.query(VacationRecord).join(LeaveType).filter(
            VacationRecord.user_id == self.user.id,
            VacationRecord.start_date >= start_date.isoformat(),
            VacationRecord.start_date <= end_date.isoformat(),
        ).all()
        return vacations

    def get_overtime_in_period(self, start_date: date, end_date: date) -> list:
        """Get all overtime records within the accounting period."""
        overtimes = self.db.query(OvertimeRecord).filter(
            OvertimeRecord.user_id == self.user.id,
            OvertimeRecord.date >= start_date.isoformat(),
            OvertimeRecord.date <= end_date.isoformat(),
        ).all()
        return overtimes

    def calculate_overtime_amount(self, overtimes: list) -> float:
        """Calculate overtime pay.
        
        Rules:
        - Regular overtime (more than 8 hours/day): 1.2x multiplier
        - Friday work: 1.5x multiplier
        """
        total = 0.0
        daily_rate = self.user.base_salary / 30 / rules.DAILY_WORK_HOURS

        for ot in overtimes:
            effective_hours = ot.hours
            if ot.is_friday:
                # Friday: 1.5x the whole thing
                multiplier = rules.FRIDAY_MULTIPLIER
            elif ot.hours > rules.DAILY_WORK_HOURS:
                # Extra hours get 1.2x
                extra = ot.hours - rules.DAILY_WORK_HOURS
                regular = rules.DAILY_WORK_HOURS
                effective_hours = regular + (extra * rules.OVERTIME_MULTIPLIER)
                multiplier = 1.0  # Already applied

            total += effective_hours * daily_rate * multiplier if multiplier else effective_hours * daily_rate

        return round(total, 2)

    def calculate_net_salary(
        self,
        year: int,
        month: int,
        incentive: float = 0.0,
        save_snapshot: bool = False
    ) -> dict:
        """Calculate full monthly salary breakdown."""
        
        # Get accounting period
        start_date, end_date = self.get_accounting_period(year, month)

        # Get data
        vacations = self.get_vacations_in_period(start_date, end_date)
        overtimes = self.get_overtime_in_period(start_date, end_date)

        # Calculate vacation deduction
        vacation_days = sum(v.days_count for v in vacations)
        
        # Calculate overtime
        overtime_hours = sum(ot.effective_hours for ot in overtimes)
        overtime_amount = self.calculate_overtime_amount(overtimes)

        # Calculate salary
        base = self.user.base_salary
        incentive_amount = incentive
        
        # Unpaid vacation days deduction
        unpaid_days = sum(
            v.days_count for v in vacations 
            if not v.leave_type.is_paid
        )
        deduction = (base / 30) * unpaid_days

        # Gross = base + incentive + overtime
        gross = base + incentive_amount + overtime_amount

        # Net = gross - deductions
        net = gross - deduction

        result = {
            "period": f"{start_date} إلى {end_date}",
            "base_salary": base,
            "incentive": incentive_amount,
            "overtime_hours": round(overtime_hours, 2),
            "overtime_amount": overtime_amount,
            "vacation_days": vacation_days,
            "unpaid_days": unpaid_days,
            "deduction": round(deduction, 2),
            "gross_salary": gross,
            "net_salary": round(net, 2),
        }

        # Save snapshot
        if save_snapshot:
            snapshot = MonthlySnapshot(
                user_id=self.user.id,
                year=year,
                month=month,
                base_salary=base,
                incentive=incentive_amount,
                total_allowances=overtime_amount,
                total_deductions=deduction,
                gross_salary=gross,
                net_salary=net,
                vacation_days_taken=vacation_days,
                overtime_hours=overtime_hours,
                overtime_amount=overtime_amount,
            )
            self.db.add(snapshot)
            self.db.commit()

        return result


def get_vacation_balance(db: Session, user: User) -> dict:
    """Calculate vacation balance for a user."""
    balances = {}
    
    for vtype, (total_days, is_paid) in rules.VACATION_TYPES.items():
        # Get used days this year
        year_start = date(date.today().year, 1, 1).isoformat()
        year_end = date(date.today().year, 12, 31).isoformat()
        
        used = db.query(VacationRecord).join(LeaveType).filter(
            VacationRecord.user_id == user.id,
            LeaveType.name == vtype,
            VacationRecord.start_date >= year_start,
            VacationRecord.start_date <= year_end,
        ).all()
        
        used_days = sum(v.days_count for v in used)
        
        balances[vtype] = {
            "total": total_days,
            "used": used_days,
            "remaining": total_days - used_days,
            "is_paid": is_paid,
        }
    
    return balances