"""Main bot application entry point."""

import logging
import os
import sys

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
load_dotenv()

from telegram import Update, ReplyKeyboardMarkup, ReplyKeyboardRemove
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ConversationHandler,
    ContextTypes,
    filters,
)

from config.settings import settings, rules
from app.database.db import init_db, SessionLocal
from app.models.user import User
from app.models.vacation import LeaveType
from app.handlers import vacation, overtime, salary, admin, ai_chat
from app.utils import get_user, get_main_menu_keyboard

# Enable logging
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)


# Conversation states
(
    SETUP_NAME,
    SETUP_SALARY,
    SETUP_SERVICE_DATE,
    ADD_VACATION_TYPE,
    ADD_VACATION_START,
    ADD_VACATION_END,
    ADD_OVERTIME_DATE,
    ADD_OVERTIME_HOURS,
    ADD_OVERTIME_FRIDAY,
    CALC_MONTH_YEAR,
    CALC_MONTH_INCENTIVE,
) = range(11)


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /start command."""
    db = SessionLocal()
    try:
        user = await get_user(update, db)
        
        if not user.has_complete_profile:
            await update.message.reply_text(
                "👋 أهلاً بك! أنا بوت الحسابات والإجازات.\n\n"
                "هتحتاج تعمل setup الأول عشان أقدر أساعدك:\n\n"
                "📝 اسمك الكامل؟"
            )
            return SETUP_NAME
        
        await update.message.reply_text(
            f"أهلاً {user.name}! 👋\n\n"
            "أنا جاهز لمساعدتك:\n"
            "📋 رصيد إجازاتك\n"
            "⏰ تسجيل الإضافيات\n"
            "🧮 حساب الراتب الشهري\n"
            "🤖 محادثة ذكية مع AI\n\n"
            "اختار من القائمة:",
            reply_markup=get_main_menu_keyboard(),
        )
        return ConversationHandler.END
    
    finally:
        db.close()


async def setup_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Setup: get user name."""
    context.user_data["name"] = update.message.text
    
    await update.message.reply_text("💰 الراتب الأساسي الشهري (بدون حافز)؟")
    return SETUP_SALARY


async def setup_salary(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Setup: get base salary."""
    try:
        salary = float(update.message.text.replace(",", ""))
        context.user_data["base_salary"] = salary
    except ValueError:
        await update.message.reply_text("❌ رقم غير صحيح. اكتب الراتب الأساسي:")
        return SETUP_SALARY
    
    await update.message.reply_text(
        "📅 تاريخ بداية الخدمة (YYYY-MM-DD)\n"
        "مثال: 2023-01-15"
    )
    return SETUP_SERVICE_DATE


async def setup_service_date(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Setup: get service start date."""
    date_str = update.message.text.strip()
    
    try:
        from datetime import datetime
        datetime.strptime(date_str, "%Y-%m-%d")
    except ValueError:
        await update.message.reply_text("❌ تاريخ غير صحيح. استخدم format: YYYY-MM-DD")
        return SETUP_SERVICE_DATE
    
    context.user_data["service_start_date"] = date_str
    
    db = SessionLocal()
    try:
        user = await get_user(update, db)
        user.name = context.user_data["name"]
        user.base_salary = context.user_data["base_salary"]
        user.service_start_date = date_str
        
        # Create default leave types
        for vtype_name in rules.VACATION_TYPES.keys():
            existing = db.query(LeaveType).filter(LeaveType.name == vtype_name).first()
            if not existing:
                lt = LeaveType(
                    name=vtype_name,
                    annual_total_days=rules.get_vacation_days(vtype_name),
                    is_paid=rules.is_paid_vacation(vtype_name),
                )
                db.add(lt)
        
        db.commit()
        
        await update.message.reply_text(
            "✅ تم التسجيل بنجاح!\n\n"
            f"👤 الاسم: {user.name}\n"
            f"💰 الراتب: {user.base_salary:,.2f}\n"
            f"📅 منذ: {user.service_start_date}\n\n"
            "الآن تقدر تستخدم البوت! 🎉",
            reply_markup=get_main_menu_keyboard(),
        )
    finally:
        db.close()
    
    return ConversationHandler.END


async def cancel_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Cancel current conversation."""
    await update.message.reply_text(
        "❌ تم الإلغاء.",
        reply_markup=ReplyKeyboardRemove(),
    )
    return ConversationHandler.END


def run_bot():
    """Run the bot."""
    # Initialize database
    init_db()
    
    # Load token from env
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "")
    if not token:
        logger.error("TELEGRAM_BOT_TOKEN not set in .env file!")
        return
    
    logger.info(f"Bot token loaded: {token[:10]}...")
    
    # Check Gemini
    gemini_key = os.environ.get("GEMINI_API_KEY", "")
    if gemini_key:
        logger.info("Gemini AI enabled! 🤖")
    else:
        logger.warning("GEMINI_API_KEY not set - AI features disabled")
    
    # Create application
    app = Application.builder().token(token).build()
    
    # Add conversation handler for setup
    setup_conv = ConversationHandler(
        entry_points=[CommandHandler("start", start_command)],
        states={
            SETUP_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, setup_name)],
            SETUP_SALARY: [MessageHandler(filters.TEXT & ~filters.COMMAND, setup_salary)],
            SETUP_SERVICE_DATE: [MessageHandler(filters.TEXT & ~filters.COMMAND, setup_service_date)],
        },
        fallbacks=[CommandHandler("cancel", cancel_command)],
    )
    
    # Register handlers
    app.add_handler(setup_conv)
    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(CommandHandler("cancel", cancel_command))
    
    # Menu handlers
    app.add_handler(MessageHandler(
        filters.Regex("^📋 رصيد الإجازات$"),
        vacation.show_balance,
    ))
    app.add_handler(MessageHandler(
        filters.Regex("^➕ إضافة إجازة$"),
        vacation.add_vacation_start,
    ))
    app.add_handler(MessageHandler(
        filters.Regex("^⏰ الإضافيات$"),
        overtime.show_overtime_menu,
    ))
    app.add_handler(MessageHandler(
        filters.Regex("^🧮 حساب الراتب$"),
        salary.calc_month_start,
    ))
    app.add_handler(MessageHandler(
        filters.Regex("^🤖 محادثة AI$"),
        ai_chat.ai_chat_start,
    ))
    app.add_handler(MessageHandler(
        filters.Regex("^⚙️ الإعدادات$"),
        admin.show_settings,
    ))
    
    # AI Analyze data buttons
    app.add_handler(MessageHandler(
        filters.Regex("^📊 تحليل بياناتي$"),
        ai_chat.ai_analyze_data,
    ))
    app.add_handler(MessageHandler(
        filters.Regex("^❓ اسأل عن رواتبي$"),
        ai_chat.ai_ask_salary,
    ))
    app.add_handler(MessageHandler(
        filters.Regex("^❓ اسأل عن إجازاتي$"),
        ai_chat.ai_ask_vacation,
    ))
    
    # Direct command handlers
    app.add_handler(CommandHandler("balance", vacation.show_balance))
    app.add_handler(CommandHandler("add_vacation", vacation.add_vacation_start))
    app.add_handler(CommandHandler("overtime", overtime.show_overtime_menu))
    app.add_handler(CommandHandler("calc", salary.calc_month_start))
    app.add_handler(CommandHandler("ai", ai_chat.ai_chat_start))
    app.add_handler(CommandHandler("analyze", ai_chat.ai_analyze_data))
    app.add_handler(CommandHandler("settings", admin.show_settings))
    
    # Vacation conversation
    vacation_conv = ConversationHandler(
        entry_points=[MessageHandler(filters.Regex("^➕ إضافة إجازة$"), vacation.add_vacation_start)],
        states={
            vacation.ADD_VACATION_TYPE: [MessageHandler(filters.TEXT & ~filters.COMMAND, vacation.add_vacation_type)],
            vacation.ADD_VACATION_START: [MessageHandler(filters.TEXT & ~filters.COMMAND, vacation.add_vacation_start_date)],
            vacation.ADD_VACATION_END: [MessageHandler(filters.TEXT & ~filters.COMMAND, vacation.add_vacation_end)],
        },
        fallbacks=[CommandHandler("cancel", cancel_command)],
    )
    app.add_handler(vacation_conv)
    
    # Overtime conversation
    overtime_conv = ConversationHandler(
        entry_points=[MessageHandler(filters.Regex("^⏰ الإضافيات$"), overtime.show_overtime_menu)],
        states={
            overtime.ADD_OVERTIME_DATE: [MessageHandler(filters.TEXT & ~filters.COMMAND, overtime.add_overtime_date)],
            overtime.ADD_OVERTIME_HOURS: [MessageHandler(filters.TEXT & ~filters.COMMAND, overtime.add_overtime_hours)],
            overtime.ADD_OVERTIME_FRIDAY: [MessageHandler(filters.TEXT & ~filters.COMMAND, overtime.add_overtime_friday)],
        },
        fallbacks=[CommandHandler("cancel", cancel_command)],
    )
    app.add_handler(overtime_conv)
    
    # Salary calculation conversation
    salary_conv = ConversationHandler(
        entry_points=[MessageHandler(filters.Regex("^🧮 حساب الراتب$"), salary.calc_month_start)],
        states={
            salary.CALC_MONTH_YEAR: [MessageHandler(filters.TEXT & ~filters.COMMAND, salary.calc_month_year)],
            salary.CALC_MONTH_INCENTIVE: [MessageHandler(filters.TEXT & ~filters.COMMAND, salary.calc_month_incentive)],
        },
        fallbacks=[CommandHandler("cancel", cancel_command)],
    )
    app.add_handler(salary_conv)
    
    # AI chat handler (catches all text when in AI mode)
    app.add_handler(MessageHandler(
        filters.TEXT & ~filters.COMMAND & ~filters.Regex("^↩️ رجوع للقائمة$"),
        ai_chat.ai_chat_message,
    ))
    
    # Back to menu handler
    app.add_handler(MessageHandler(
        filters.Regex("^↩️ رجوع للقائمة$"),
        start_command,
    ))
    
    # Start bot
    logger.info("Bot starting...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    run_bot()