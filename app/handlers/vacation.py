"""Vacation handlers."""

from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import ContextTypes, ConversationHandler

from app.database.db import SessionLocal
from app.models.user import User
from app.models.vacation import VacationRecord, LeaveType
from app.services.calculator import get_vacation_balance
from app.utils import get_user


def get_vacation_keyboard():
    """Get vacation type selection keyboard."""
    return ReplyKeyboardMarkup([
        ["اعتيادي", "عارضة", "مرضي"],
        ["❌ إلغاء"],
    ], resize_keyboard=True)


ADD_VACATION_TYPE, ADD_VACATION_START, ADD_VACATION_END = range(50, 53)


async def show_balance(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show vacation balance."""
    db = SessionLocal()
    try:
        user = await get_user(update, db)
        balances = get_vacation_balance(db, user)
        
        msg = "📋 *رصيد الإجازات*\n\n"
        
        for vtype, data in balances.items():
            emoji = "💰" if data["is_paid"] else "⚠️"
            msg += (
                f"{emoji} *{vtype}*\n"
                f"   المتاح: {data['remaining']} / {data['total']} يوم\n"
                f"   المستخدم: {data['used']} يوم\n\n"
            )
        
        await update.message.reply_text(msg, parse_mode="Markdown")
    
    finally:
        db.close()


async def add_vacation_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start vacation addition flow."""
    await update.message.reply_text(
        "🏖️ *إضافة إجازة جديدة*\n\n"
        "اختر نوع الإجازة:",
        parse_mode="Markdown",
        reply_markup=get_vacation_keyboard(),
    )
    return ADD_VACATION_TYPE


async def add_vacation_type(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Get vacation type and ask for start date."""
    text = update.message.text
    
    if text == "❌ إلغاء":
        await update.message.reply_text("❌ تم الإلغاء.")
        return ConversationHandler.END
    
    valid_types = ["اعتيادي", "عارضة", "مرضي"]
    if text not in valid_types:
        await update.message.reply_text(
            "❌ نوع غير صحيح. اختر من القائمة:",
            reply_markup=get_vacation_keyboard(),
        )
        return ADD_VACATION_TYPE
    
    context.user_data["vacation_type"] = text
    
    await update.message.reply_text(
        f"✅ نوع الإجازة: *{text}*\n\n"
        "📅 تاريخ بداية الإجازة (YYYY-MM-DD)\n"
        "مثال: 2026-07-01",
        parse_mode="Markdown",
    )
    return ADD_VACATION_START


async def add_vacation_start_date(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Get start date."""
    date_str = update.message.text.strip()
    
    try:
        from datetime import datetime
        datetime.strptime(date_str, "%Y-%m-%d")
    except ValueError:
        await update.message.reply_text(
            "❌ تاريخ غير صحيح. استخدم format: YYYY-MM-DD\n"
            "مثال: 2026-07-01"
        )
        return ADD_VACATION_START
    
    context.user_data["start_date"] = date_str
    
    await update.message.reply_text(
        f"📅 من: *{date_str}*\n\n"
        "📅 تاريخ نهاية الإجازة (YYYY-MM-DD)",
        parse_mode="Markdown",
    )
    return ADD_VACATION_END


async def add_vacation_end(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Get end date and save vacation record."""
    date_str = update.message.text.strip()
    
    try:
        from datetime import datetime
        end_date = datetime.strptime(date_str, "%Y-%m-%d")
        start_date = datetime.strptime(context.user_data["start_date"], "%Y-%m-%d")
    except ValueError:
        await update.message.reply_text(
            "❌ تاريخ غير صحيح. استخدم format: YYYY-MM-DD"
        )
        return ADD_VACATION_END
    
    if end_date < start_date:
        await update.message.reply_text("❌ تاريخ النهاية قبل البداية!")
        return ADD_VACATION_END
    
    # Calculate days (inclusive)
    days_count = (end_date - start_date).days + 1
    
    db = SessionLocal()
    try:
        user = await get_user(update, db)
        
        # Get leave type
        leave_type = db.query(LeaveType).filter(
            LeaveType.name == context.user_data["vacation_type"]
        ).first()
        
        if not leave_type:
            await update.message.reply_text("❌ نوع الإجازة غير موجود!")
            return ConversationHandler.END
        
        # Create vacation record
        record = VacationRecord(
            user_id=user.id,
            leave_type_id=leave_type.id,
            start_date=context.user_data["start_date"],
            end_date=date_str,
            days_count=days_count,
        )
        db.add(record)
        db.commit()
        
        await update.message.reply_text(
            f"✅ *تم تسجيل الإجازة!*\n\n"
            f"🏖️ النوع: {leave_type.name}\n"
            f"📅 من: {context.user_data['start_date']}\n"
            f"📅 إلى: {date_str}\n"
            f"⏱️ عدد الأيام: {days_count}",
            parse_mode="Markdown",
        )
    
    finally:
        db.close()
    
    return ConversationHandler.END