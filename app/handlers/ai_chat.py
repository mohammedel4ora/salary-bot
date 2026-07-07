"""AI Chat handler for Telegram bot using OpenRouter."""

from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import ContextTypes, MessageHandler, filters

from app.database.db import SessionLocal
from app.models.user import User
from app.services.ai_service import get_openrouter_service, BOT_SYSTEM_PROMPT
from app.utils import get_user


def get_ai_keyboard():
    """Get AI chat keyboard."""
    return ReplyKeyboardMarkup([
        ["🤖 محادثة AI", "📊 تحليل بياناتي"],
        ["❓ اسأل عن رواتبي", "❓ اسأل عن إجازاتي"],
        ["↩️ رجوع للقائمة"],
    ], resize_keyboard=True)


async def ai_chat_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start AI chat."""
    ai = get_openrouter_service()
    
    if not ai:
        await update.message.reply_text(
            "❌ OpenRouter API غير مفعّل!\n\n"
            "أضف OPENROUTER_API_KEY في .env file"
        )
        return
    
    # Test connection first
    works, msg = ai.test_connection()
    if not works:
        await update.message.reply_text(
            f"❌ مشكلة في OpenRouter:\n{msg}"
        )
        return
    
    await update.message.reply_text(
        "🤖 *وضع المحادثة الذكية*\n\n"
        "اسألني أي سؤال عن:\n"
        "• راتبك وإضافياتك\n"
        "• إجازاتك وأرصدتها\n"
        "• قوانين العمل\n"
        "• أي استفسار آخر!\n\n"
        "اكتب سؤالك دلوقتي:",
        parse_mode="Markdown",
        reply_markup=get_ai_keyboard(),
    )


async def ai_chat_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle AI chat messages."""
    ai = get_openrouter_service()
    if not ai:
        return
    
    user_text = update.message.text
    
    # Don't respond to menu buttons here
    menu_buttons = ["↩️ رجوع للقائمة", "🤖 محادثة AI", "📊 تحليل بياناتي"]
    if user_text in menu_buttons:
        return
    
    # Get user data for context
    db = SessionLocal()
    try:
        user = await get_user(update, db)
        
        # Build context about user
        user_context = ""
        if user.has_complete_profile:
            user_context = f"""
معلومات المستخدم الحالي:
- الاسم: {user.name}
- الراتب الأساسي: {user.base_salary} ج.م
- تاريخ بداية الخدمة: {user.service_start_date}
"""
        else:
            user_context = "(المستخدم لم يكمل التسجيل بعد)"
        
        # Build prompt with user context
        full_prompt = f"""{user_context}

سؤال المستخدم: {user_text}

رد باللغة العربية وبأسلوب ودود ومختصر.
"""
        
        sending_msg = await update.message.reply_text("⏳ جاري التفكير...")
        
        response = ai.generate(
            prompt=full_prompt,
            system_prompt=BOT_SYSTEM_PROMPT,
            temperature=0.7,
            max_tokens=800,
        )
        
        # Delete "thinking" message and send response
        try:
            await sending_msg.delete()
        except:
            pass
        
        await update.message.reply_text(response, parse_mode="Markdown")
    
    finally:
        db.close()


async def ai_analyze_data(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Analyze user's data with AI."""
    ai = get_openrouter_service()
    if not ai:
        return
    
    db = SessionLocal()
    try:
        user = await get_user(update, db)
        
        if not user.has_complete_profile:
            await update.message.reply_text("❌ لازم تكمل التسجيل الأول!")
            return
        
        # Get user's vacations
        from app.models.vacation import VacationRecord, LeaveType
        from app.models.overtime import OvertimeRecord
        from app.services.calculator import get_vacation_balance
        from datetime import date, timedelta
        
        # Get vacation balance
        balances = get_vacation_balance(db, user)
        
        # Get recent overtimes
        last_month = date.today() - timedelta(days=30)
        overtimes = db.query(OvertimeRecord).filter(
            OvertimeRecord.user_id == user.id,
            OvertimeRecord.date >= last_month.isoformat(),
        ).all()
        
        total_overtime_hours = sum(o.hours for o in overtimes) if overtimes else 0
        
        # Build analysis prompt
        prompt = f"""
قم بتحليل بيانات الموظف التالية بشكل مختصر:

👤 الاسم: {user.name}
💰 الراتب الأساسي: {user.base_salary} ج.م
📅 منذ: {user.service_start_date}

📋 أرصدة الإجازات:
{chr(10).join([f"- {k}: متبقي {v['remaining']}/{v['total']} يوم (استخدم {v['used']})" for k, v in balances.items()])}

⏰ الإضافيات (آخر 30 يوم): {len(overtimes)} يوم
إجمالي الساعات: {total_overtime_hours}

━━━━━━━━━━━━━━━━━━━━━━━━━━━
قدم تحليل قصير (3-4 أسطر) يتضمن:
1. ملخص عام
2. نصيحة للراتب القادم
"""

        sending_msg = await update.message.reply_text("🔍 جاري تحليل بياناتك...")
        
        response = ai.generate(
            prompt=prompt,
            system_prompt=BOT_SYSTEM_PROMPT,
            temperature=0.5,
            max_tokens=600,
        )
        
        try:
            await sending_msg.delete()
        except:
            pass
        
        await update.message.reply_text(
            f"📊 *تحليل بياناتك*\n\n{response}",
            parse_mode="Markdown",
        )
    
    finally:
        db.close()


async def ai_ask_salary(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """AI salary assistant."""
    ai = get_openrouter_service()
    if not ai:
        return
    
    response = ai.generate(
        prompt="اسأل المستخدم: 'عندك سؤال معين عن راتبك أو إضافياتك؟' - رد بكلام بسيط",
        system_prompt="أنت مساعد ودود، اسأل سؤال قصير عن رواتب الموظف",
        temperature=0.7,
        max_tokens=150,
    )
    await update.message.reply_text(response)


async def ai_ask_vacation(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """AI vacation assistant."""
    ai = get_openrouter_service()
    if not ai:
        return
    
    response = ai.generate(
        prompt="اسأل المستخدم: 'عندك سؤال عن إجازاتك؟' - رد بكلام بسيط",
        system_prompt="أنت مساعد ودود، اسأل سؤال قصير عن إجازات الموظف",
        temperature=0.7,
        max_tokens=150,
    )
    await update.message.reply_text(response)