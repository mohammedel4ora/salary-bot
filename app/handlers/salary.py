"""Salary calculation handlers."""

from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import ContextTypes, ConversationHandler
from datetime import datetime

from app.database.db import SessionLocal
from app.models.user import User
from app.services.calculator import SalaryCalculator
from app.utils import get_user


CALC_MONTH_YEAR, CALC_MONTH_INCENTIVE = range(200, 202)


async def calc_month_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start salary calculation - ask for month and year."""
    await update.message.reply_text(
        "🧮 *حساب الراتب الشهري*\n\n"
        "أدخل الشهر والسنة\n"
        "مثال: 6-2026 أو 06-2026",
        parse_mode="Markdown",
    )
    return CALC_MONTH_YEAR


async def calc_month_year(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Get month/year and ask for incentive."""
    text = update.message.text.strip()
    
    try:
        parts = text.replace(" ", "-").split("-")
        if len(parts) != 2:
            raise ValueError()
        
        month = int(parts[0])
        year = int(parts[1])
        
        if not (1 <= month <= 12) or not (2020 <= year <= 2100):
            raise ValueError()
    
    except ValueError:
        await update.message.reply_text(
            "❌ الصيغة غير صحيحة!\n"
            "مثال: 6-2026 أو 06-2026"
        )
        return CALC_MONTH_YEAR
    
    context.user_data["calc_month"] = month
    context.user_data["calc_year"] = year
    
    await update.message.reply_text(
        f"📅 الشهر: {month}-{year}\n\n"
        "💰 الحافز الشهري؟\n"
        "(أو اضغط 'تخطي' إذا مفيش حافز)",
    )
    return CALC_MONTH_INCENTIVE


async def calc_month_incentive(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Calculate and display salary."""
    text = update.message.text.strip()
    
    # Handle "skip"
    if text.lower() in ["skip", "تخطي", "-"]:
        incentive = 0.0
    else:
        try:
            incentive = float(text.replace(",", ""))
        except ValueError:
            await update.message.reply_text("❌ رقم غير صحيح!")
            return CALC_MONTH_INCENTIVE
    
    db = SessionLocal()
    try:
        user = await get_user(update, db)
        
        if not user.has_complete_profile:
            await update.message.reply_text(
                "❌ لازم تعمل setup الأول!\n"
                "استخدم /start"
            )
            return ConversationHandler.END
        
        calc = SalaryCalculator(db, user)
        result = calc.calculate_net_salary(
            year=context.user_data["calc_year"],
            month=context.user_data["calc_month"],
            incentive=incentive,
            save_snapshot=True,
        )
        
        month_name = ["", "يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو",
                      "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"][context.user_data["calc_month"]]
        
        msg = (
            f"📊 *كشف راتب {month_name} {context.user_data['calc_year']}*\n"
            f"📅 الفترة: {result['period']}\n\n"
            f"💵 الراتب الأساسي: {result['base_salary']:,.2f}\n"
            f"🎯 الحافز: {result['incentive']:,.2f}\n"
            f"⏰ الإضافيات ({result['overtime_hours']} ساعة): "
            f"{result['overtime_amount']:,.2f}\n"
            f"🏖️ أيام الإجازة: {result['vacation_days']}\n"
        )
        
        if result['deduction'] > 0:
            msg += f"⚠️ خصم (إجازات بدون مرتب): {result['deduction']:,.2f}\n"
        
        msg += (
            f"\n━━━━━━━━━━━━━━━━\n"
            f"💰 *صافي الراتب: {result['net_salary']:,.2f}*\n"
            f"━━━━━━━━━━━━━━━━"
        )
        
        await update.message.reply_text(msg, parse_mode="Markdown")
    
    finally:
        db.close()
    
    return ConversationHandler.END