# 🤖 Salary & Vacation Telegram Bot

بوت تيليجرام لإدارة الرواتب والإجازات مع قدرات AI.

## ✨ المميزات

- 📋 **إدارة الإجازات** - تتبع رصيد الإجازات (اعتيادي / عارضة / مرضي)
- ⏰ **تسجيل الإضافيات** - حساب الوقت الإضافي (1.2x weekday, 1.5x Friday)
- 💰 **حساب الراتب** - حساب الراتب الشهري مع البدلات
- 🤖 **محادثة AI** - chatbot ذكي يجيب على أسئلتك
- 👤 **بيانات مستقلة** - كل مستخدم له بياناته الخاصة

## 🛠️ التقنيات

- **Python 3.10+**
- **python-telegram-bot v20** (async)
- **SQLAlchemy** (SQLite)
- **OpenRouter API** (Gemini 2.5 Flash)

## 🚀 التثبيت

```bash
# استنساخ المشروع
git clone <repo-url>
cd salary-bot

# تثبيت المكتبات
pip install -r requirements.txt

# إعداد المتغيرات
cp .env.example .env
# عدل .env وأضف الـ tokens

# تشغيل البوت
python app/main.py
```

## ⚙️ الإعداد

أنشئ ملف `.env`:

```env
TELEGRAM_BOT_TOKEN=your_telegram_token
OPENROUTER_API_KEY=your_openrouter_key
```

## 📖 الأوامر

| Command | الوصف |
|---------|-------|
| `/start` | بدء التسجيل |
| `📋 رصيد الإجازات` | عرض أرصدة الإجازات |
| `➕ إضافة إجازة` | تسجيل إجازة جديدة |
| `⏰ الإضافيات` | إدارة الإضافيات |
| `🧮 حساب الراتب` | حساب راتب الشهر |
| `🤖 محادثة AI` | محادثة مع AI |

## 📅 قوانين العمل

- ⏰ 8 ساعات عمل يومي
- 📈 1.2x للإضافي (> 8 ساعات)
- 🕌 1.5x ليوم الجمعة
- 📆 شهر الحساب: 26 → 25

## 📂 هيكل المشروع

```
telegram-bot/
├── app/
│   ├── main.py          # نقطة الدخول
│   ├── utils.py         # دوال مشتركة
│   ├── database/
│   │   └── db.py        # قاعدة البيانات
│   ├── models/
│   │   ├── user.py
│   │   ├── vacation.py
│   │   ├── overtime.py
│   │   └── snapshot.py
│   ├── handlers/
│   │   ├── vacation.py
│   │   ├── overtime.py
│   │   ├── salary.py
│   │   └── ai_chat.py
│   └── services/
│       ├── calculator.py
│       └── ai_service.py
├── config/
│   └── settings.py
├── tests/
├── requirements.txt
└── .env.example
```

## 📄 الرخصة

MIT License