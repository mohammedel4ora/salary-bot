"""Application settings and configuration rules."""

import os
from typing import Dict


class WorkRules:
    """Static work rules."""

    VACATION_TYPES: Dict[str, tuple] = {
        "اعتيادي": (14, True),
        "عارضة": (10, True),
        "مرضي": (12, True),
    }

    DAILY_WORK_HOURS = 8.0
    OVERTIME_MULTIPLIER = 1.2
    FRIDAY_MULTIPLIER = 1.5
    MONTH_START_DAY = 26
    MONTH_END_DAY = 25

    @classmethod
    def get_vacation_days(cls, vtype: str) -> int:
        return cls.VACATION_TYPES.get(vtype, (0, True))[0]

    @classmethod
    def is_paid_vacation(cls, vtype: str) -> bool:
        return cls.VACATION_TYPES.get(vtype, (0, True))[1]


class Settings:
    """Bot settings - loaded from environment."""

    def __init__(self):
        self.telegram_bot_token = os.environ.get("TELEGRAM_BOT_TOKEN", "")
        self.database_url = os.environ.get("DATABASE_URL", "sqlite:///./bot_data.db")
        self.daily_work_hours = 8.0
        self.overtime_multiplier = 1.2
        self.friday_multiplier = 1.5
        self.month_start_day = 26
        self.month_end_day = 25


rules = WorkRules()
settings = Settings()