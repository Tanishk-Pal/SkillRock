import os
from pathlib import Path
from datetime import timedelta
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

_TRUTHY_VALUES = ("true", "1", "yes")
_IS_TESTING_ENV = os.getenv("TESTING", "").strip().lower() in _TRUTHY_VALUES
if _IS_TESTING_ENV:
    os.environ["MONGODB_URI"] = ""

class Config:
    # Testing / Isolation Flag
    TESTING = _IS_TESTING_ENV

    # Production & Deployment Detection
    is_render = bool(os.getenv("RENDER") or os.getenv("IS_RENDER"))
    is_prod = os.getenv("FLASK_ENV", "development").lower() == "production" or is_render

    # Flask Security
    SECRET_KEY = os.getenv("SECRET_KEY", "skillswap-campus-production-secret-key-change-me")
    FLASK_ENV = "production" if is_prod else os.getenv("FLASK_ENV", "development")
    DEBUG = False if is_prod else (os.getenv("FLASK_DEBUG", "False").lower() in ("true", "1", "yes"))

    # MongoDB Configuration (Connected to MongoDB Atlas)
    MONGODB_URI = "" if TESTING else os.getenv("MONGODB_URI", "").strip()
    MONGODB_DB_NAME = os.getenv("MONGODB_DB_NAME", "skillswap_campus").strip()

    # Domain & Canonical URL Configuration (Defaulting to https://skillrock.in)
    SITE_URL = (os.getenv("SITE_URL") or os.getenv("NEXT_PUBLIC_SITE_URL") or "https://skillrock.in").rstrip("/")

    # Google OAuth 2.0 Credentials
    GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID", "").strip()
    GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET", "").strip()
    GOOGLE_REDIRECT_URI = os.getenv("GOOGLE_REDIRECT_URI", "").strip() or f"{SITE_URL}/auth/google/callback"

    # Google Gemini AI API Key Pool (10 Slots for Auto-Failover)
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
    GEMINI_API_KEYS = []
    for _i in range(1, 11):
        _k = os.getenv(f"GEMINI_API_KEY_{_i}", "").strip()
        if _k.startswith('"') and _k.endswith('"'):
            _k = _k[1:-1].strip()
        elif _k.startswith("'") and _k.endswith("'"):
            _k = _k[1:-1].strip()
        if _k and "YOUR_GEMINI" not in _k and _k not in GEMINI_API_KEYS:
            GEMINI_API_KEYS.append(_k)
    if GEMINI_API_KEY:
        _clean_key = GEMINI_API_KEY.strip('\'"')
        if _clean_key and "YOUR_GEMINI" not in _clean_key and _clean_key not in GEMINI_API_KEYS:
            GEMINI_API_KEYS.insert(0, _clean_key)

    # Session & Cookie Security & Long-Term Persistence (60 days)
    PERMANENT_SESSION_LIFETIME = timedelta(days=60)
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = is_prod or os.getenv("SESSION_COOKIE_SECURE", "False").lower() in ("true", "1", "yes")

    # Flask-Login Persistent "Remember Me" Cookie (60 days)
    REMEMBER_COOKIE_DURATION = timedelta(days=60)
    REMEMBER_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_SAMESITE = "Lax"
    REMEMBER_COOKIE_SECURE = is_prod or os.getenv("SESSION_COOKIE_SECURE", "False").lower() in ("true", "1", "yes")

    # Official Gmail & SMTP Mail Delivery (Student Learning & Certificate Reminders)
    MAIL_SERVER = os.getenv("MAIL_SERVER", "smtp.gmail.com").strip()
    MAIL_PORT = int(os.getenv("MAIL_PORT", 587))
    MAIL_USE_TLS = os.getenv("MAIL_USE_TLS", "True").lower() in ("true", "1", "yes")
    MAIL_USERNAME = (os.getenv("GMAIL_USER") or os.getenv("MAIL_USERNAME") or "skillrockk@gmail.com").strip()
    MAIL_PASSWORD = (os.getenv("GMAIL_APP_PASSWORD") or os.getenv("MAIL_PASSWORD") or "TanishkDeepakPal062007").strip()
    MAIL_DEFAULT_SENDER = ("SkillRock Student Academy", "skillrockk@gmail.com")
    ADMIN_NOTIFICATION_EMAIL = os.getenv("ADMIN_NOTIFICATION_EMAIL", "palt51419@gmail.com").strip()

    # Dynamic UPI Payment Gateway Configuration
    MERCHANT_UPI_ID = os.getenv("MERCHANT_UPI_ID", "9243494968@nyes").strip() or "9243494968@nyes"
    MERCHANT_NAME = os.getenv("MERCHANT_NAME", "SkillRock").strip() or "SkillRock"
    BANK_SMS_WEBHOOK_SECRET = os.getenv("BANK_SMS_WEBHOOK_SECRET", "skillrock_bank_hook_sec_2026").strip() or "skillrock_bank_hook_sec_2026"

    # Official Razorpay Standard Web Checkout Configuration
    RAZORPAY_KEY_ID = os.getenv("RAZORPAY_KEY_ID", "rzp_live_TxhxjLBNvNoKme").strip()
    RAZORPAY_KEY_SECRET = os.getenv("RAZORPAY_KEY_SECRET", "0rMbDhcWrFr5dMKzxhszCfSt").strip()

    # Supabase Storage Configuration (Tanx StudyHub — private bucket)
    SUPABASE_URL = (os.getenv("SUPABASE_URL") or os.getenv("NEXT_PUBLIC_SUPABASE_URL") or "").strip().rstrip("/")
    SUPABASE_PUBLISHABLE_KEY = (
        os.getenv("SUPABASE_PUBLISHABLE_KEY")
        or os.getenv("NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY")
        or os.getenv("SUPABASE_ANON_KEY")
        or ""
    ).strip()
    SUPABASE_SERVICE_ROLE_KEY = (
        os.getenv("SUPABASE_SERVICE_ROLE_KEY")
        or os.getenv("SUPABASE_SECRET_KEY")
        or ""
    ).strip()
    SUPABASE_STUDYHUB_BUCKET = os.getenv("SUPABASE_STUDYHUB_BUCKET", "skillrock-study-materials").strip() or "skillrock-study-materials"
    STUDYHUB_MAX_UPLOAD_MB = int(os.getenv("STUDYHUB_MAX_UPLOAD_MB", "25") or 25)
    STUDYHUB_RETENTION_MONTHS = max(1, int(os.getenv("STUDYHUB_RETENTION_MONTHS", "4") or 4))
    STUDYHUB_POOL_TOTAL_MB = max(10, int(os.getenv("STUDYHUB_POOL_TOTAL_MB", "500") or 500))
    STUDYHUB_SAFETY_RESERVE_PCT = max(0, min(50, int(os.getenv("STUDYHUB_SAFETY_RESERVE_PCT", "15") or 15)))
    STUDYHUB_DEFAULT_TEACHER_QUOTA_MB = max(1, int(os.getenv("STUDYHUB_DEFAULT_TEACHER_QUOTA_MB", "40") or 40))
    STUDYHUB_DEFAULT_TEACHER_MAX_FILES = max(1, int(os.getenv("STUDYHUB_DEFAULT_TEACHER_MAX_FILES", "10") or 10))

