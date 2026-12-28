"""تنظیمات از فایل .env — تنها جایی که مقادیر محرمانه خوانده می‌شود."""

import os

from dotenv import load_dotenv

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

load_dotenv(os.path.join(ROOT, ".env"))


def _int(name, default):
    raw = os.environ.get(name, "").strip()
    try:
        return int(raw) if raw else default
    except ValueError:
        return default


def _float(name, default):
    raw = os.environ.get(name, "").strip()
    try:
        return float(raw) if raw else default
    except ValueError:
        return default


ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "admin").strip()
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "")

TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "").strip()

# بات: پیش‌فرض‌ها. مقدار واقعی از جدول settings (قابل تغییر در پنل) خوانده می‌شود؛
# این‌ها فقط وقتی به کار می‌آیند که چیزی در پنل تنظیم نشده باشد.
BOT_INTERVAL_MINUTES = _float("BOT_INTERVAL_MINUTES", 30)
BOT_SCORE_THRESHOLD = _float("BOT_SCORE_THRESHOLD", 70)

# قدیمی — دیگر استفاده نمی‌شود (زمان‌بند از FastAPI به بات منتقل شد)
NOTIFY_INTERVAL_HOURS = _float("NOTIFY_INTERVAL_HOURS", 0)

# فقط آگهی‌هایی که رهن معادلشان دست‌کم این‌قدر درصد کم شده پیام شوند
NOTIFY_PRICE_DROP_PCT = _float("NOTIFY_PRICE_DROP_PCT", 5)

# حداکثر چند آگهی در هر بار اطلاع‌رسانی
NOTIFY_MAX_ITEMS = _int("NOTIFY_MAX_ITEMS", 10)

# آدرس عمومی لینک آگهی‌ها (مثل https://radar.example.org). اگر ست باشد لینک آگهی در بات به
# /go/<token> پنل می‌رود که در اندروید اپ دیوار را باز می‌کند (web/app.py).
PUBLIC_URL = os.environ.get("PUBLIC_URL", "").strip().rstrip("/")

# کوکی sAccessToken نشست دیوار (چند ساعت اعتبار دارد)، برای دکمه «شماره تماس». خالی = دکمه کار نمی‌کند.
DIVAR_AUTH_TOKEN = os.environ.get("DIVAR_AUTH_TOKEN", "").strip()

# درخواست شماره از این پراکسی می‌رود: تونل معکوس به IP خانه (socks5h://127.0.0.1:1080).
# روی سرور باید ست باشد؛ شماره هیچ‌وقت با IP دیتاسنتر گرفته نشود.
DIVAR_PROXY = os.environ.get("DIVAR_PROXY", "").strip()


def telegram_ready():
    return bool(TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID)


def missing():
    """نام متغیرهایی که لازم‌اند ولی ست نشده‌اند."""
    out = []
    if not TELEGRAM_BOT_TOKEN:
        out.append("TELEGRAM_BOT_TOKEN")
    if not TELEGRAM_CHAT_ID:
        out.append("TELEGRAM_CHAT_ID")
    return out
