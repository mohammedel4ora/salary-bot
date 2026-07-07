"""Admin/settings handlers."""

from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import ContextTypes

from app.database.db import SessionLocal
from app.utils import get_user


async def show_settings(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show user settings."""
    db = SessionLocal()
    try:
        user = await get_user(update, db)
        
        keyboard = ReplyKeyboardMarkup([
            ["📝 تغيير الاسم", "💰 تغيير الراتب"],
            ["📅 تغيير تاريخ البداية"],
            ["👁️ عرض البيانات"],
            ["↩️ رجوع"],
        ], resize_keyboard=True)
        
        msg = (
            "⚙️ *الإعدادات*\n\n"
            f"👤 الاسم: {user.name or 'غير محدد'}\n"
            f"💰 الراتب الأساسي: {user.base_salary:,.2f}\n"
            f"📅 تاريخ البداية: {user.service_start_date or 'غير محدد'}\n\n"
            "اختر التعديل:"
        )
        
        await update.message.reply_text(msg, parse_mode="Markdown", reply_markup=keyboard)
    
    finally:
        db.close()


async def show_profile(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show full user profile."""
    db = SessionLocal()
    try:
        user = await get_user(update, db)
        
        status = "✅ مكتمل" if user.has_complete_profile else "⚠️ غير مكتمل"
        
        msg = (
            "👁️ *بياناتك*\n\n"
            f"🆔 Telegram ID: `{user.telegram_id}`\n"
            f"👤 الاسم: {user.name or '—'}\n"
            f"💰 الراتب: {user.base_salary:,.2f}\n"
            f"📅 منذ: {user.service_start_date or '—'}\n"
            f"📊 الحالة: {status}\n"
        )
        
        await update.message.reply_text(msg, parse_mode="Markdown")
    
    finally:
        db.close()