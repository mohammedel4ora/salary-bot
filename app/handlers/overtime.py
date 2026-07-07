"""Overtime handlers."""

from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import ContextTypes, ConversationHandler

from app.database.db import SessionLocal
from app.models.user import User
from app.models.overtime import OvertimeRecord
from app.utils import get_user
from config.settings import rules


def get_overtime_menu_keyboard():
    """Get overtime menu keyboard."""
    return ReplyKeyboardMarkup([
        ["➕ إضافة إضافية", "📊 عرض الإضافيات"],
        ["↩️ رجوع"],
    ], resize_keyboard=True)


def get_yesno_keyboard():
    """Yes/No keyboard."""
    return ReplyKeyboardMarkup([
        ["✅ نعم", "❌ لا"],
        ["❌ إلغاء"],
    ], resize_keyboard=True)


ADD_OVERTIME_DATE, ADD_OVERTIME_HOURS, ADD_OVERTIME_FRIDAY = range(100, 103)


async def show_overtime_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show overtime menu."""
    await update.message.reply_text(
        "⏰ *إدارة الإضافيات*\n\n"
        "➕ إضافة: تسجيل ساعة إضافية\n"
        "📊 عرض: رؤية ملخص الإضافيات",
        parse_mode="Markdown",
        reply_markup=get_overtime_menu_keyboard(),
    )


async def add_overtime_date(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start overtime addition - get date."""
    await update.message.reply_text(
        "⏰ *إضافة ساعة إضافية*\n\n"
        "📅 تاريخ العمل الإضافي (YYYY-MM-DD)\n"
        "مثال: 2026-06-27",
        parse_mode="Markdown",
    )
    return ADD_OVERTIME_DATE


async def add_overtime_hours(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Get overtime hours."""
    date_str = update.message.text.strip()
    
    try:
        from datetime import datetime
        datetime.strptime(date_str, "%Y-%m-%d")
    except ValueError:
        await update.message.reply_text(
            "❌ تاريخ غير صحيح. استخدم format: YYYY-MM-DD"
        )
        return ADD_OVERTIME_DATE
    
    context.user_data["ot_date"] = date_str
    
    await update.message.reply_text(
        f"📅 التاريخ: *{date_str}*\n\n"
        "⏰ عدد الساعات الإضافية؟\n"
        f"(أكثر من {rules.DAILY_WORK_HOURS} ساعة = إضافية)",
        parse_mode="Markdown",
    )
    return ADD_OVERTIME_HOURS


async def add_overtime_hours_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Get hours and ask if Friday."""
    try:
        hours = float(update.message.text)
        if hours <= 0:
            raise ValueError()
    except ValueError:
        await update.message.reply_text("❌ عدد ساعات غير صحيح!")
        return ADD_OVERTIME_HOURS
    
    context.user_data["ot_hours"] = hours
    
    # Check if it's Friday
    from datetime import datetime
    ot_date = datetime.strptime(context.user_data["ot_date"], "%Y-%m-%d")
    is_friday = ot_date.weekday() == 4  # Friday = 4
    
    if is_friday:
        context.user_data["ot_is_friday"] = True
        return await confirm_and_save_overtime(update, context)
    else:
        await update.message.reply_text(
            f"⏰ الساعات: *{hours}*\n\n"
            "❓ هل هذا يوم جمعة؟",
            parse_mode="Markdown",
            reply_markup=get_yesno_keyboard(),
        )
        return ADD_OVERTIME_FRIDAY


async def add_overtime_friday(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Confirm if Friday and save."""
    text = update.message.text
    
    if text == "❌ إلغاء":
        await update.message.reply_text("❌ تم الإلغاء.")
        return ConversationHandler.END
    
    context.user_data["ot_is_friday"] = (text == "✅ نعم")
    
    return await confirm_and_save_overtime(update, context)


async def confirm_and_save_overtime(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Save the overtime record."""
    db = SessionLocal()
    try:
        user = await get_user(update, db)
        
        record = OvertimeRecord(
            user_id=user.id,
            date=context.user_data["ot_date"],
            hours=context.user_data["ot_hours"],
            is_friday=context.user_data.get("ot_is_friday", False),
        )
        db.add(record)
        db.commit()
        
        hours = context.user_data["ot_hours"]
        is_friday = context.user_data.get("ot_is_friday", False)
        multiplier = rules.FRIDAY_MULTIPLIER if is_friday else (rules.OVERTIME_MULTIPLIER if hours > rules.DAILY_WORK_HOURS else 1.0)
        
        await update.message.reply_text(
            f"✅ *تم تسجيل الإضافية!*\n\n"
            f"📅 التاريخ: {context.user_data['ot_date']}\n"
            f"⏰ الساعات: {hours}\n"
            f"🕌 الجمعة: {'نعم' if is_friday else 'لا'}\n"
            f"📐 المضاعف: {multiplier}x",
            parse_mode="Markdown",
        )
    
    finally:
        db.close()
    
    return ConversationHandler.END


# Alias for correct handler reference
add_overtime_hours = add_overtime_hours_input