"""Shared utilities for bot handlers."""

from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import ContextTypes

from app.database.db import SessionLocal
from app.models.user import User


async def get_user(update: Update, db) -> User:
    """Get or create user from telegram update."""
    telegram_id = str(update.effective_user.id)
    user = db.query(User).filter(User.telegram_id == telegram_id).first()
    
    if not user:
        user = User(telegram_id=telegram_id)
        db.add(user)
        db.commit()
        db.refresh(user)
    
    return user


def get_main_menu_keyboard():
    """Get main menu keyboard."""
    from telegram import ReplyKeyboardMarkup
    keyboard = [
        ["📋 رصيد الإجازات", "➕ إضافة إجازة"],
        ["⏰ الإضافيات", "🧮 حساب الراتب"],
        ["🤖 محادثة AI", "⚙️ الإعدادات"],
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)