# ربات جمع‌آوری قیمت آهن آلات

## ساختار پروژه

```
steel_price_bot/
├── config.py          # تنظیمات (API، کانال‌ها، زمان‌بندی)
├── database.py        # مدیریت SQLite برای د‌کجی‌پلیشن
├── parser.py          # استخراج اطلاعات قیمت از متن پست‌ها
├── monitor.py         # پخش جدید پست‌ها از کانال‌های مرجع (Telethon)
├── publisher.py       # فرمت و انتشار در کانال مقصد
├── main.py            # نقطه ورود: مقداردهی و حلقه ران کرد
├── requirements.txt   # وابستگی‌ها
└── test_parser.py     # تست‌های اتاتور برای پارسر
```

## نصب وابستگی‌ها

```bash
pip install telethon python-dateutil jdatetime
```

## تنظیمات

همه تنظیمات در `config.py` (بر اساس فایل `arvin.docx`):

- `API_ID` و `API_HASH`: Credentials تلگرام (از فایل ضمیمه)
- `SOURCE_CHANNELS`: لیست کانال‌های مرجع (۱۳ کانال)
- `DESTINATION_CHANNEL`: کانال مقصد (`@arvintejaratiran`)
- `WORKING_HOURS`: ۰۹:۰۰ تا ۱۷:۰۰ به وقت تهران
- `ALLOWED_PRODUCTS`: محصولات مجاز (میلگرد، تیرآهن، نبشی، ناودانی، پروفیل، ورق)
- `BLOCKED_PRODUCTS`: محصولات غیرمجاز (لوله، مفتول، تسمه، ...)

## اجرای ربات

```bash
python main.py
```

اولیه برنامه محلب فرم ریخته می‌شه (phone number + code) تا سشن ع coach Slovakia.

## اولیه تست

با `--test` یا محیط تست، راحت‌های distributive می‌کنه و فقط کانال‌های متنی رو Monitoring می‌کنه.

## یادداشت‌های توسعه

- فعلاً OCR رفع نشده: فقط کانال‌هایی که قیمت رو متنی می‌ذارن روProcessing می‌کنیم.
- به‌روزرسانی‌های قیمت هر بار که CHANGES باشه، پست جدید منتشر می‌شه.
- تکراری‌بندی براسه هش محتوای پست انجام می‌شه.
