# -*- coding: utf-8 -*-
"""
پارسر استخراج اطلاعات قیمت از متن پست‌های تلگرام
قابل استفاده با ارقام فارسی/عربی
"""

import re
import hashlib
from typing import Optional, List, Dict

# ─── تبدیل ارقام فارسی/عربی به ASCII ─────────────────────────

DIGIT_MAP = {
    "\u06F0": "0", "\u06F1": "1", "\u06F2": "2", "\u06F3": "3", "\u06F4": "4",
    "\u06F5": "5", "\u06F6": "6", "\u06F7": "7", "\u06F8": "8", "\u06F9": "9",
    "\u0660": "0", "\u0661": "1", "\u0662": "2", "\u0663": "3", "\u0664": "4",
    "\u0665": "5", "\u0666": "6", "\u0667": "7", "\u0668": "8", "\u0669": "9",
}

DIGIT_RE = re.compile("[" + "".join(DIGIT_MAP) + "]")

def normalize_digits(text: str) -> str:
    """تبدیل ارقام فارسی/عربی به 0-9"""
    return DIGIT_RE.sub(lambda m: DIGIT_MAP[m.group(0)], text)


# ─── لیست محصولات ────────────────────────────────────────────

ALLOWED = [
    "میلگرد", "تیرآهن", "نبشی", "ناودانی", "پروفیل",
    "قطری", "ورق",
]

BLOCKED = [
    "لوله", "مفتول", "تسمه", "چهارپهلو", "سپری",
    "ستونی", "بندآهن", "خام",
]


# ─── توابعتشخیص ──────────────────────────────────────────────

def _has_blocked(line: str) -> bool:
    return any(b in line for b in BLOCKED)

def _get_product(line: str) -> Optional[str]:
    for p in ALLOWED:
        if p in line:
            return p
    return None


# ─── استخراج قیمت از یک خط ────────────────────────────────────

def extract_price_from_line(line: str) -> Optional[int]:
    """
    اگر در خط "قیمت: XXX تومان" یا "XXX تومان" بود، عدد قیمت را برگردان.
    روش: پیدا کردن "تومان"، برگردandau بهbefore، استخراج عدد.
    """
    idx = line.rfind("تومان")
    if idx == -1:
        return None

    before = line[:idx].rstrip()  # حذف فاصله‌های انتهای

    # استخراج عدد از انتهای before تا قبل‌تر
    # عدد می‌تواند شامل ارقام ASCII و فارسی، با الفاصله یا کاما باشد
    m = re.search(
        r"([\d\u06F0-\u06F9\u0660-\u0669][\d\u06F0-\u06F9\u0660-\u0669،,\s]*)$",
        before,
    )
    if not m:
        return None

    raw = m.group(1)
    cleaned = normalize_digits(raw)
    cleaned = cleaned.replace(",", "").replace(" ", "").replace("،", "")
    if not cleaned:
        return None
    try:
        return int(cleaned)
    except ValueError:
        return None


# ─── استخراج متا از یک خط ─────────────────────────────────────

def extract_product_meta(line: str) -> Optional[Dict[str, Optional[str]]]:
    """
    اگر در خط محصول مجاز وجود داشت، {"name","size","factory"}
    را برگردان.
    """
    if _has_blocked(line):
        return None

    name = _get_product(line)
    if not name:
        return None

    # استخراج سایز: "سایز ۱۴" یا "سایز: ۱۴"
    size = None
    m = re.search(
        r"سایز\s*[:=]?\s*(?P<size>[\d\u06F0-\u06F9\u0660-\u0669]+)",
        line,
    )
    if m:
        raw = m.group("size")
        size = normalize_digits(raw).strip()

    # استخراج کارخانه/برند
    factory = None
    patterns = [
        r"کارخانه\s*[:=]?\s*(?P<f>[^\n|]+?)(?:\||$)",
        r"برند\s*[:=]?\s*(?P<f>[^\n|]+?)(?:\||$)",
        r"صنایع\s*[:=]?\s*(?P<f>[^\n|]+?)(?:\||$)",
        r"فابریک\s*[:=]?\s*(?P<f>[^\n|]+?)(?:\||$)",
        r"تولید\s*[:=]?\s*(?P<f>[^\n|]+?)(?:\||$)",
        r"فولاد\s+(?P<f>[^\n|]+?)(?:\||$)",
        r"ذوب[\s\-]?\s*(?P<f>[^\n|]+?)(?:\||$)",
    ]
    for pat in patterns:
        m = re.search(pat, line, re.IGNORECASE)
        if m:
            raw = m.group("f").strip()
            # اگر "قیمت" در middle بود، فقط before part بگیر
            raw = re.split(r"\s*قیمت\s*[:=]?\s*", raw)[0].strip()
            raw = re.split(r"\s*تومان", raw)[0].strip()
            factory = raw.strip()
            break

    return {"name": name, "size": size, "factory": factory}


# ─── موتور اصلی استخراج ───────────────────────────────────────

def extract_price_lines(message_text: str) -> List[Dict]:
    """
    از متن پیام، خطوط.price-محمول را استخراج کند.

    پشتیبانی از دو سبک:
      A) یک‌خطی:   میگرد آجدار A3 | سایز ۱۴ | فولاد تیکمه‌داش | قیمت: ۵۸,۷۰۰ تومان
      B) دو‌خطی:   میگرد آجدار A3 | سایز ۱۴ | فولاد تیکمه‌داش
                   قیمت: ۵۸,۷۰۰ تومان
    """
    results = []
    lines = message_text.strip().split("\n")
    n = len(lines)

    # 사전 উ평점: هر خط scopeه meta ه branched
    meta_by_line: Dict[int, Optional[Dict]] = {}
    for i, line in enumerate(lines):
        line = line.strip()
        if line and not _has_blocked(line):
            meta_by_line[i] = extract_product_meta(line)
        else:
            meta_by_line[i] = None

    i = 0
    while i < n:
        line = lines[i].strip()
        if not line:
            i += 1
            continue

        if _has_blocked(line):
            i += 1
            continue

        if "تومان" not in line and "قیمت" not in line:
            i += 1
            continue

        price = extract_price_from_line(line)
        if price is None:
            i += 1
            continue

        # محصول scope این خط scope
        meta = meta_by_line.get(i)
        if meta:
            # فرمت یک‌خطی: همه در یک خط
            results.append({
                "name": meta["name"],
                "size": meta["size"],
                "factory": meta["factory"],
                "price": price,
                "raw_line": line,
            })
            i += 1
            continue

        # scope scope خط scope_scopeScope没有scope meta
        # scope 前一 scope خطوط scope 제품정보が scope 検索します
        for j in range(i - 1, -1, -1):
            prev_meta = meta_by_line.get(j)
            if prev_meta and not _has_blocked(lines[j]):
                results.append({
                    "name": prev_meta["name"],
                    "size": prev_meta["size"],
                    "factory": prev_meta["factory"],
                    "price": price,
                    "raw_line": lines[j].strip() + " || " + line,
                })
                i += 1
                break
        else:
            i += 1
            continue

        i += 1

    return results


# ─── توابع کمکی ────────────────────────────────────────────────

def compute_content_hash(msg_text: str, channel: str,
                         msg_id: int) -> str:
    raw = f"{channel}|{msg_id}|{msg_text}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def extract_jalali_date(msg_text: str) -> Optional[str]:
    """
    استخراج تاریخ شمسی از متن.
    فرمت‌های پشتیبانی‌شونده:
      - ۱۴۰۵/۰۵/۱۵
      - ۱۵ مهر ۱۴۰۵
    """
    # فرمت شمسی عددی: ۱۴۰۵/۰۵/۱۵
    m = re.search(
        r"(\d{4})\s*/\s*(\d{1,2})\s*/\s*(\d{1,2})", msg_text
    )
    if m:
        y, m_, d = map(int, m.groups())
        return f"{y}/{m_:02d}/{d:02d}"

    # فرمت متنی: ۱۵ مهر ۱۴۰۵
    MONTHS = [
        "فروردین", "اردیبهشت", "خرداد", "تیر",
        "مرداد", "شهریور", "مهر", "آبان",
        "آذر", "دی", "بهمن", "اسفند",
    ]
    m = re.search(
        r"(\d{1,2})\s+(" + "|".join(MONTHS) + r")\s+(\d{4})",
        msg_text,
    )
    if m:
        d, month, y = m.groups()
        m_idx = MONTHS.index(month) + 1
        return f"{y}/{m_idx:02d}/{int(d):02d}"

    return None


def parse_working_hours(msg_text: str) -> Optional[str]:
    """
    تشخیص ساعت بروزرسانی از متن.
    """
    for pat in [
        r"بروزرسانی\s*[:=]?\s*(\d{1,2}:\d{2})",
        r"آخرین\s*بروزرسانی\s*[:=]?\s*(\d{1,2}:\d{2})",
        r"ساعت\s*[:=]?\s*(\d{1,2}:\d{2})",
    ]:
        m = re.search(pat, msg_text, re.IGNORECASE)
        if m:
            return m.group(1)
    return None


# ─── تست ────────────────────────────────────────────────────────

if __name__ == "__main__":
    TESTS = [
        # ۱) یک‌خطی میگرد
        ("میلگرد آجدار A3 | سایز ۱۴ | فولاد تیکمه‌داش | "
         "قیمت: ۵۸,۷۰۰ تومان"),
        # ۲) دو‌خطی میگرد
        ("میلگرد آجدار A3 | سایز ۱۴ | فولاد تیکمه‌داش\n"
         "قیمت: ۵۸,۷۰۰ تومان"),
        # ۳) تیرآهن دو‌خطی
        ("تیرآهن ۱۴ | ذوب‌آهن\n"
         "قیمت: ۳۲,۴۰۰ تومان"),
        # ۴) نبشی یک‌خطی
        ("نبشی ۱۲ | کارخانه اپل\n"
         "قیمت ۱۲۰,۰۰۰ تومان"),
        # ۵) ورق یک‌خطی
        ("ورق ۱۸ | استاندارد A۳ | قیمت: ۴۵,۰۰۰ تومان"),
        # ۶) بلاک‌شده
        ("⚠️ تخفیف ویژه لوله و مفتول\n"
         "قیمت: ۲۵,۰۰۰ تومان"),
        # ۷) میگرد دو‌خطی variant
        ("میلگرد آجدار A3 | سایز ۱۶ | فولاد تیکمه‌داش\n"
         "قیمت: ۵۸,۵۰۰ تومان"),
        # ۸) اعلام قیمت + تیرآهن
        ("📢 اعلام قیمت جدید\n"
         "تیرآهن ۱۴ | ذوب‌آهن\n"
         "قیمت: ۳۲,۴۰۰ تومان"),
        # ۹) price بی‌پیش‌فیکس
        ("تیرآهن ۱۴ ذوب‌آهن قیمت: ۳۲,۴۰۰ تومان"),
        # ۱۰) پروفیل
        ("پروفیل قConnectivity U | سایز ۵۰ | فولاد رارد\n"
         "قیمت: ۱۸,۰۰۰ تومان"),
        # ۱۱) ناودانی
        ("ناودانی ۴ | فولاد قرمز\n"
         "قیمت: ۴,۲۰۰ تومان"),
        # ۱۲) بلاک‌شده خام
        ("خام employer\n"
         "قیمت: ۹,۰۰۰ تومان"),
        # ۱۳) spaced thousands
        ("میلگرد ۱۲ | فولاد آجدار\n"
         "قیمت: ۱۳۵ ۰۰۰ تومان"),
    ]

    print("=== تست‌های پارسر ===\n")
    passed = failed = 0
    for idx, test in enumerate(TESTS, 1):
        lines = extract_price_lines(test)
        status = "✅" if lines else "❌"
        if lines:
            passed += 1
        else:
            failed += 1
        print(f"[{status}] Test {idx}")
        print(f"  ورودی: {test[:100]}")
        if lines:
            for l in lines:
                print(f"  → name={l['name']}, size={l['size']}, "
                      f"factory={l['factory']}, price={l['price']:,}")
        else:
            print("  → (هیچ)")
        print()
    print(f"نتیجه: {passed} passed, {failed} failed")
