# -*- coding: utf-8 -*-
"""
تنظیمات ربات جمع‌آوری قیمت آهن آلات
بر اساس فایل arvin.docx
"""

from pathlib import Path

# ─── اعتبار домен API ─────────────────────────────
API_ID = 30539748
API_HASH = "b56c7af80f4469c906cfe532871d7164"

# ─── کانال‌های مرجع (فاصله-price) ──────────────────
SOURCE_CHANNELS = [
    "@oxintrading",
    "@saebsteelco",
    "@zafarSteelbonab",
    "@ArianSteel",
    "@FSDTABRIZ",
    "@dorpadtabriz_co",
    "@damirbazar",
    "@pardissteel1",
    "@sfk_steels",
    "@afasteel",
    "@Fuladnab",
    "@javidsteel_bonab",
    "@steelradhamedan",
]

# ─── کانال مقصد ─────────────────────────────────────
DESTINATION_CHANNEL = "@arvintejaratiran"

# ─── محدوده فعالیت (به وقت تهران) ─────────────────
WORKING_START = 9   # 09:00
WORKING_END = 17    # 17:00

# ─── محصولات مجاز ──────────────────────────────────
ALLOWED_PRODUCTS = [
    "میلگرد",
    "تیرآهن",
    "نبشی",
    "ناودانی",
    "پروفیل",
    "قطری",
    "ورق",
]

# ─── محصولات غیرمجاز (معمولاً حذف می‌شوند) ───────
BLOCKED_PRODUCTS = [
    "لوله",
    "مفتول",
    "تسمه",
    "چهارپهلو",
    "سپری",
    "ستونی",
    "بندآهن",
    "خאמה",
]

# ─── آدرس دیتابیس ────────────────────────────────────
DB_PATH = Path(__file__).parent / "bot.db"

# ─── اطلاعات تماس شعب (در انتهای هر پست) ─────────
BRANCHES = [
    ("شعبه تبریز", ["04134461257", "04134479961-4"]),
    ("شعبه مرکزی تهران", ["021-48814676", "021-48814677"]),
]

COMPANY_NAME = "شرکت فولاد آروین تجارت امین ایرانیان"
