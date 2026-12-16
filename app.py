import streamlit as st
import sqlite3
import pandas as pd
import re
from datetime import datetime
import os
import base64
from io import BytesIO

# تنظیمات صفحه
st.set_page_config(page_title="موتور جستجوی هوشمند املاک کابل", page_icon="🏠", layout="wide")

DB_PATH = "amlak.db"
PHOTOS_DIR = "property_photos"
os.makedirs(PHOTOS_DIR, exist_ok=True)

# ایجاد دیتابیس و جداول
def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS properties (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT,
            type TEXT,
            location TEXT,
            district TEXT,
            rooms INTEGER,
            bathrooms INTEGER,
            area_m2 REAL,
            price REAL,
            currency TEXT,
            description TEXT,
            contact TEXT,
            date_added TEXT,
            source TEXT DEFAULT 'کاربر',
            status TEXT DEFAULT 'فعال',
            photo_path TEXT,
            map_query TEXT
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            requester_type TEXT,
            name TEXT,
            contact TEXT,
            desired_type TEXT,
            desired_location TEXT,
            min_rooms INTEGER,
            max_price REAL,
            notes TEXT,
            date_added TEXT
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS price_alerts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            contact TEXT,
            location TEXT,
            prop_type TEXT,
            max_price REAL,
            currency TEXT,
            min_rooms INTEGER,
            date_added TEXT,
            active INTEGER DEFAULT 1
        )
    ''')
    # اضافه کردن ستون‌های جدید اگر جدول قدیمی باشد
    try:
        c.execute("ALTER TABLE properties ADD COLUMN photo_path TEXT")
    except Exception:
        pass
    try:
        c.execute("ALTER TABLE properties ADD COLUMN map_query TEXT")
    except Exception:
        pass
    conn.commit()
    conn.close()

init_db()

# داده‌های نمونه
SAMPLE_PROPERTIES = [
    ("آپارتمان ۳ اطاقه لکس کرایی تایمنی", "کرایی", "تایمنی", "ناحیه ۴", 3, 2, 140, 0, "تماس", "آپارتمان نوساخت لکس در تایمنی، منزل چهارم", "079xxxxxxx", "عمومی"),
    ("آپارتمان سه خوابه مکمل فرنیچر فروشی کارته چهار", "فروشی", "کارته چهار", "ناحیه", 3, 2, 120, 90000, "دالر", "آپارتمان مفروش نوساخت در کارته چهار", "070xxxxxxx", "عمومی"),
    ("آپارتمان نوساخت ۴ اطاقه فول آفتاب‌رخ خیرخانه", "فروشی", "خیرخانه", "ناحیه", 4, 2, 150, 75000, "دالر", "آپارتمان آفتاب‌رخ در خیرخانه", "078xxxxxxx", "عمومی"),
    ("اپارتمان کرایی دو اطاقه تایمنی", "کرایی", "تایمنی", "ناحیه ۴", 2, 1, 80, 13000, "افغانی", "کرایی با مرکز گرمی", "079xxxxxxx", "عمومی"),
    ("خانه دومنزله فروشی قلعه میرزا", "فروشی", "قلعه میرزا", "ناحیه", 6, 6, 200, 38000, "دالر", "خانه دو منزله با ۶ اتاق و ۶ تشناب در قلعه میرزا", "0799xxxxxxx", "عمومی"),
    ("آپارتمان ۴ اطاقه فروشی خوشحال خان", "فروشی", "خوشحال خان", "ناحیه ۵", 4, 2, 292, 0, "تماس", "آپارتمان بزرگ در خوشحال خان", "070xxxxxxx", "عمومی"),
    ("حویلی فروشی ناحیه هفت", "فروشی", "ناحیه ۷", "ناحیه ۷", 4, 3, 187, 4600000, "افغانی", "یک دربند حویلی نوساخت", "078xxxxxxx", "عمومی"),
    ("آپارتمان کرایی شهرنو", "کرایی", "شهرنو", "ناحیه ۱۰", 4, 3, 175, 0, "تماس", "آپارتمان کرایی در شهرنو", "079xxxxxxx", "عمومی"),
    ("زمین برای شریک‌آباد تایمنی", "شریک‌آباد", "تایمنی", "ناحیه ۴", 0, 0, 300, 0, "تماس", "زمین آماده شراکت برای ساخت آپارتمان", "078xxxxxxx", "عمومی"),
    ("آپارتمان فروشی قلعه فتح‌الله", "فروشی", "قلعه فتح‌الله", "ناحیه ۱۰", 3, 2, 125, 73000, "دالر", "آپارتمان نوساز با تمام لوازم", "070xxxxxxx", "عمومی"),
    ("خانه کرایی کارته پروان", "کرایی", "کارته پروان", "ناحیه", 9, 6, 400, 1400, "دالر", "خانه VIP چهار منزله", "079xxxxxxx", "عمومی"),
    ("آپارتمان کرایی پروژه تایمنی", "کرایی", "پروژه تایمنی", "ناحیه ۴", 5, 3, 167, 25000, "افغانی", "آپارتمان ۵ اطاقه", "078xxxxxxx", "عمومی"),
]

def seed_sample_data():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM properties")
    if c.fetchone()[0] == 0:
        for p in SAMPLE_PROPERTIES:
            # p = title, type, location, district, rooms, bathrooms, area, price, currency, desc, contact, source
            values = list(p[:11]) + [datetime.now().strftime("%Y-%m-%d"), p[11] if len(p) > 11 else "نمونه"]
            c.execute('''
                INSERT INTO properties (title, type, location, district, rooms, bathrooms, area_m2, price, currency, description, contact, date_added, source)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', values)
        conn.commit()
    conn.close()

seed_sample_data()

# لیست گروپ‌های عمومی فیسبوک برای کپی آگهی (به‌روز شده نوامبر ۲۰۲۶)
PUBLIC_FB_GROUPS = [
    "https://www.facebook.com/groups/afghanproperties/ (Real Estate Afghanistan - بیش از ۱۵۴ هزار عضو)",
    "https://www.facebook.com/groups/683091550155799/ (Top Estates Kabul)",
    "https://www.facebook.com/groups/298971405333411/ (خانه یابی در کابل)",
    "https://www.facebook.com/groups/afghanmaskan.af/ (رهنمای معاملات آنلاین)",
    "https://www.facebook.com/groups/763224826064067/ (Kabul Real Estate)",
    "https://www.facebook.com/groups/1629822770743346/ (خانه های فروشی Home For Sale)",
    "https://www.facebook.com/groups/2477377332580848/ (راهنمای معاملات کابل)",
    "https://www.facebook.com/groups/152775218676336/ (خرید و فروش زمین و خانه در کابل)",
    "https://www.facebook.com/groups/275631787581748/ (خانه های فروشی، کرایی، گیروی، غرب کابل)",
    "و گروپ‌های دیگر مرتبط با املاک کابل را جستجو کنید و عضو شوید.",
]

# لیست مناطق گسترش‌یافته با اولویت برای میرزایی، گرویی و شریک‌آباد
LOCATIONS = ["میرزایی", "قلعه میرزا", "قلعهمیرزا", "گرویی", "گیروی", "گرو", "گروی", "شریک‌آباد", "شریک آباد", "شریکآباد", "شریک آبادی",
             "تایمنی", "شهرنو", "کارته چهار", "کارته پروان", "خیرخانه", "قلعه فتح‌الله",
             "چهلستون", "خوشحال خان", "ناحیه ۷", "ناحیه 7", "پروژه تایمنی", "کارته سه", "کارته نو", "قلعه زمان",
             "پول خشتی", "دروازه", "کارته سخی", "بگرامی", "برچی", "دشت برچی", "ده دانا", "ده سبز",
             "قلعه لوگری", "نواحی کابل", "شرکت", "شرکت ساختمانی", "سایر"]

def normalize_text(text):
    if not text:
        return ""
    text = str(text).lower()
    text = re.sub(r'[^\w\s]', ' ', text)
    synonyms = {
        'کرایی': 'اجاره کرایه رنت کرایه گی کرایه‌گی کرایه گی',
        'اجاره': 'کرایی کرایه',
        'فروشی': 'فروش خرید فروش',
        'گرویی': 'گرو رهن گیروی گرویی گروی گرویی',
        'خانه': 'حویلی کور منزل خانه',
        'حویلی': 'خانه کور',
        'آپارتمان': 'اپارتمان بلاک اپارتمان',
        'شریک آباد': 'شریک‌آباد شراکت شراکت آباد شریکآباد شریک آباد شریک آبادی',
        'میرزا': 'قلعه میرزا قلعهمیرزا میرزایی میرزا میرزایی',
        'تایمنی': 'تایمنی',
        'شهرنو': 'شهرنو شهر نو',
        'خیرخانه': 'خیرخانه خیر خانه',
        'کارته': 'کارته',
        'گرویی': 'گرویی گیروی گرو رهن',
    }
    for k, v in synonyms.items():
        if k in text:
            text += " " + v
    return text

def smart_score(query, title, description, location):
    query_norm = normalize_text(query)
    content = normalize_text(f"{title} {description} {location}")
    if not query_norm.strip():
        return 1.0
    words = set(query_norm.split())
    content_words = set(content.split())
    overlap = len(words & content_words)
    return overlap / max(len(words), 1)

def persian_to_english_digits(text):
    if not text:
        return ""
    persian = "۰۱۲۳۴۵۶۷۸۹"
    english = "0123456789"
    trans = str.maketrans(persian, english)
    return str(text).translate(trans)

def parse_listing_text(raw_text):
    text = persian_to_english_digits(raw_text.strip())
    if not text or len(text) < 10:
        return None
    result = {
        "title": "", "type": "فروشی", "location": "", "district": "",
        "rooms": 0, "bathrooms": 0, "area_m2": 0.0, "price": 0.0,
        "currency": "تماس", "description": text[:800], "contact": "",
        "source": "وارد شده از شبکه اجتماعی",
        "quality": 0
    }
    t_lower = text.lower()

    # نوع معامله (بهبود یافته با اولویت و کلمات بیشتر)
    if any(w in text for w in ["کرایی", "اجاره", "کرایه", "رنت", "rent", "monthly", "ماهانه", "کرایه گی", "کرایه‌گی", "کرایه گی"]):
        result["type"] = "کرایی"
    elif any(w in text for w in ["گرو", "گرویی", "رهن", "gharaw", "گرو", "گیروی", "گروی", "گرویی"]):
        result["type"] = "گرویی"
    elif any(w in text for w in ["شریک", "شراکت", "شریک آباد", "شریک‌آباد", "partnership", "شریکآباد", "شریک آبادی"]):
        result["type"] = "شریک‌آباد"
    else:
        result["type"] = "فروشی"

    # تماس بهبود یافته (چند شماره ممکن)
    phones = re.findall(r'(07\d{8}|07\d{2}\s?\d{3}\s?\d{3}|\+93\s?\d{9}|07\d{9}|۰۷\d{8}|0093\d{9}|۰۷\d{2}\s?۰?\d{3}\s?۰?\d{3}|07\d{2}-\d{3}-\d{3})', text)
    if phones:
        result["contact"] = ", ".join([re.sub(r'\s+|-+', '', p) for p in phones[:3]])  # تا ۳ شماره

    # قیمت بهبود یافته (با پشتیبانی بهتر از فرمت‌های افغانی و دالر و لک و هزار و بسوه و میلیون)
    price_patterns = [
        r'(\d{1,3}(?:,\d{3})+|\d{4,}|\d+\.?\d*)\s*(هزار|هزار افغانی|هزار دالر|هزار دلار|میلیون|لک|لک افغانی)?\s*(دالر|دلار|USD|usd|افغانی|AFN|اف|دالر|لک)?',
        r'(\d+)\s*(دالر|افغانی|هزار|لک|USD|AFN|میلیون)',
        r'قیمت[:\s]*(\d[\d,\.]*)',
        r'(\d{2,6})\s*(AFN|USD|افغانی|دالر)',
        r'(\d+)\s*لک',
        r'(\d{1,3}(?:,\d{3})*)\s*(افغانی|دالر)',
        r'(\d+)\s*هزار\s*(دالر|افغانی)',
        r'(\d{1,3}(?:\.\d{3})+)',  # فرمت اروپایی
        r'(\d+(?:\.\d+)?)\s*(بسوه|بسو)',
        r'(\d+)\s*میلیون',
    ]
    for pat in price_patterns:
        m = re.search(pat, text, re.IGNORECASE)
        if m:
            try:
                p_str = m.group(1).replace(",", "").replace("٫", "").replace(".", "").replace(" ", "")
                p = float(p_str)
                multiplier = 1
                g2 = (m.group(2) or "") + " " + (m.group(3) or "" if len(m.groups()) > 2 else "")
                full_context = text[max(0, m.start()-10):m.end()+30]
                if "هزار" in g2 or "هزار" in full_context:
                    multiplier = 1000
                elif "لک" in g2 or "لک" in full_context:
                    multiplier = 100000
                elif "میلیون" in g2 or "میلیون" in full_context:
                    multiplier = 1000000
                if p * multiplier > 50:
                    result["price"] = p * multiplier
                    cur = g2 + full_context
                    result["currency"] = "دالر" if any(x in str(cur).lower() for x in ["دالر", "دلار", "usd", "$"]) else "افغانی"
                    break
            except:
                pass

    # اتاق و تشناب (بهبود)
    room_m = re.search(r'(\d+)\s*(اطاق|اتاق|خواب|روم|bedroom|room|اتاقه|اطاقه|خوابه|اطاقه)', text, re.IGNORECASE)
    if room_m:
        result["rooms"] = int(room_m.group(1))
    bath_m = re.search(r'(\d+)\s*(تشناب|حمام|bathroom|bath|توالیت|سرویس|توالیت)', text, re.IGNORECASE)
    if bath_m:
        result["bathrooms"] = int(bath_m.group(1))

    # مساحت (متر و بسوه)
    area_m = re.search(r'(\d{2,4})\s*(متر|مترمربع|متر مربع|m2|m²|sqm|متر۲|م۲)', text, re.IGNORECASE)
    if area_m:
        result["area_m2"] = float(area_m.group(1))
    biswa_m = re.search(r'(\d+(?:\.\d+)?)\s*(بسوه|بسو|biswa)', text, re.IGNORECASE)
    if biswa_m and result["area_m2"] == 0:
        # تقریب: ۱ بسوه ≈ ۱۰۰ متر مربع
        result["area_m2"] = float(biswa_m.group(1)) * 100

    # محل (لیست گسترش‌یافته و اولویت)
    for loc in LOCATIONS:
        if loc != "سایر" and loc in text:
            result["location"] = loc
            break
    # نواحی
    dist_m = re.search(r'ناحیه\s*(\d+)', text)
    if dist_m:
        result["district"] = f"ناحیه {dist_m.group(1)}"

    # عنوان هوشمند
    if result["location"]:
        result["title"] = f"{result['type']} در {result['location']}"
        if result["rooms"]:
            result["title"] += f" ({result['rooms']} اتاقه)"
    else:
        first_line = text.split("\n")[0][:90].strip()
        result["title"] = first_line if first_line else "آگهی وارد شده"

    # امتیاز کیفیت بهبود یافته + ویژگی‌های خاص کابل (بهینه‌شده نوامبر ۲۰۲۶ v3.4)
    q = 0
    if result["price"] > 0: q += 30
    if result["contact"]: q += 25
    if result["location"]: q += 20
    if result["rooms"] > 0: q += 15
    if result["area_m2"] > 0: q += 10
    if result["district"]: q += 5
    if len(result["description"]) > 50: q += 5
    # امتیازهای اضافی برای کیفیت آگهی
    if any(w in text for w in ["نوساخت", "نو ساخت", "نوساز", "VIP", "وی‌آی‌پی", "فول", "مفروش", "فرنیچر", "لکس", "لوکس", "عصری", "مدرن"]):
        q += 12
    if any(w in text for w in ["عاجل", "فوری", "urgent", "فوری", "سریع", "عاجل فروش"]):
        q += 6
    if any(w in text for w in ["قباله", "سند", "شرعی", "عرفی", "طپو", "قواله", "قباله شرعی", "سند شرعی"]):
        q += 12
    if any(w in text for w in ["شرکت", "شریک", "شراکت آباد", "شریک آباد", "شریک‌آباد", "شریک آبادی"]):
        q += 10
    if any(w in text for w in ["میرزایی", "قلعه میرزا", "گرویی", "گیروی", "گرو", "گروی", "قلعه میرزا", "میرزایی"]):
        q += 12
    if any(w in text for w in ["آفتاب رخ", "آفتاب‌رخ", "جنوب", "شمال", "شرق", "غرب", "آفتابرو", "آفتاب", "رو به آفتاب"]):
        q += 5
    if "بسوه" in text or "بسو" in text:
        q += 5
    if any(w in text for w in ["پارکینگ", "پارکین", "گاراژ", "لیفت", "آسانسور", "پارکینگ"]):
        q += 4
    result["quality"] = min(q, 100)

    return result

def parse_whatsapp_export(text):
    """استخراج پیام‌های آگهی از فایل اکسپورت واتساپ (.txt)"""
    messages = []
    # الگوهای رایج واتساپ (اندروید و آیفون)
    patterns = [
        r'\[\d{1,2}/\d{1,2}/\d{2,4},\s*\d{1,2}:\d{2}(?::\d{2})?\]\s*[^:]+:\s*(.+)',
        r'\d{1,2}/\d{1,2}/\d{2,4},\s*\d{1,2}:\d{2}\s*-\s*[^:]+:\s*(.+)',
    ]
    for line in text.splitlines():
        for pat in patterns:
            m = re.search(pat, line)
            if m:
                content = m.group(1).strip()
                if len(content) > 15 and not content.startswith("http") and "media omitted" not in content.lower():
                    messages.append(content)
                break
        else:
            # خطوط ادامه پیام
            if messages and not re.match(r'^(\[|\d{1,2}/)', line) and len(line.strip()) > 5:
                messages[-1] += " " + line.strip()
    return messages

def scrape_azadbazar_kabul(max_pages=4):
    """اسکرپ آخرین آگهی‌های عمومی از AzadBazar برای کابل - بهینه‌شده"""
    import requests
    from bs4 import BeautifulSoup
    listings = []
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"}
    for page in range(1, max_pages + 1):
        try:
            url = f"https://azadbazar.af/fa/real-estate?region=kabul&page={page}"
            r = requests.get(url, headers=headers, timeout=20)
            if r.status_code != 200:
                continue
            soup = BeautifulSoup(r.text, "html.parser")
            for card in soup.find_all(["h3", "h2", "article", "div"]):
                text = card.get_text(" ", strip=True)
                if len(text) < 20 or "کابل" not in text:
                    continue
                # محدود کردن به متن مرتبط
                if any(kw in text for kw in ["کرایی", "فروشی", "گرویی", "آپارتمان", "خانه", "حویلی", "زمین"]):
                    parsed = parse_listing_text(text[:600])
                    if parsed and (parsed["price"] > 0 or parsed["rooms"] > 0 or parsed["location"]):
                        parsed["source"] = "AzadBazar (عمومی)"
                        parsed["title"] = (text[:80] + "...") if len(text) > 80 else text
                        listings.append(parsed)
            if len(listings) >= 40:
                break
        except Exception:
            continue
    # حذف تکراری
    seen = set()
    unique = []
    for l in listings:
        key = (l["title"][:50], round(l.get("price", 0), -2), l.get("contact", "")[:10])
        if key not in seen:
            seen.add(key)
            unique.append(l)
    return unique[:25]

def map_url(location):
    if not location:
        return None
    q = f"{location} کابل"
    return f"https://www.google.com/maps/search/?api=1&query={q.replace(' ', '+')}"

def find_matches_for_request(req):
    """تطبیق هوشمند درخواست (خریدار/کرایه‌گیر/شرکت) با املاک - بهبود یافته"""
    conn = sqlite3.connect(DB_PATH)
    props = pd.read_sql_query("SELECT * FROM properties WHERE status != 'فروخته‌شده' OR status IS NULL OR status = 'فعال'", conn)
    conn.close()
    if props.empty:
        return pd.DataFrame()
    matches = []
    for _, p in props.iterrows():
        score = 0
        if req.get("desired_type") and p["type"] == req["desired_type"]:
            score += 40
        if req.get("desired_location") and req["desired_location"] in str(p.get("location", "")):
            score += 30
        elif req.get("desired_location") and any(loc in str(p.get("location", "")) for loc in [req["desired_location"], "میرزایی", "گرویی", "شریک"]):
            score += 15
        if req.get("min_rooms") and p.get("rooms", 0) >= req["min_rooms"]:
            score += 15
        if req.get("max_price") and p.get("price", 0) > 0 and p["price"] <= req["max_price"]:
            score += 15
        elif req.get("max_price") == 0 or not req.get("max_price"):
            score += 5
        # امتیاز اضافی برای کیفیت آگهی اگر موجود باشد
        if "quality" in p and p["quality"] > 70:
            score += 10
        if score >= 35:  # حداقل تطبیق پایین‌تر برای نتایج بیشتر
            matches.append({**p.to_dict(), "match_score": score})
    if matches:
        return pd.DataFrame(matches).sort_values("match_score", ascending=False)
    return pd.DataFrame()

def get_price_stats():
    """آمار قیمت بر اساس محل و نوع"""
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query("SELECT location, type, price, currency, area_m2 FROM properties WHERE price > 0", conn)
    conn.close()
    if df.empty:
        return None
    stats = df.groupby(["location", "type", "currency"]).agg(
        تعداد=("price", "count"),
        میانگین_قیمت=("price", "mean"),
        حداقل=("price", "min"),
        حداکثر=("price", "max")
    ).reset_index()
    return stats

def check_alerts_for_property(prop):
    """بررسی هشدارهای قیمت برای یک ملک جدید"""
    conn = sqlite3.connect(DB_PATH)
    alerts = pd.read_sql_query("SELECT * FROM price_alerts WHERE active=1", conn)
    conn.close()
    matches = []
    for _, a in alerts.iterrows():
        ok = True
        if a["location"] and a["location"] != "هر محل" and a["location"] not in str(prop.get("location", "")):
            ok = False
        if a["prop_type"] and a["prop_type"] != "هر نوع" and a["prop_type"] != prop.get("type"):
            ok = False
        if a["max_price"] and prop.get("price", 0) > 0 and prop.get("price", 0) > a["max_price"]:
            ok = False
        if a["min_rooms"] and prop.get("rooms", 0) < a["min_rooms"]:
            ok = False
        if ok:
            matches.append(a)
    return matches

# رابط کاربری
st.title("🏠 موتور جستجوی هوشمند املاک کابل")
st.caption("آفلاین • عکس • اکسل • هشدار قیمت • نقشه • فیسبوک/واتساپ اکسپورت پیشرفته با اسلایدر کیفیت • دریافت از AzadBazar • امتیاز کیفیت بهبودیافته برای میرزایی/گرویی/شریک‌آباد • تطبیق هوشمند خریدار/کرایه‌گیر/شرکت • آمار قیمت • بهینه‌شده نوامبر ۲۰۲۶ v3.4")

tab1, tab2, tab3, tab4, tab5, tab6, tab7 = st.tabs([
    "🔍 جستجو",
    "➕ افزودن ملک + عکس",
    "📥 فیسبوک/واتساپ + اکسل",
    "🔔 هشدار قیمت",
    "👤 درخواست‌ها",
    "📊 آمار",
    "📋 همه املاک"
])

# تب جستجو
with tab1:
    st.subheader("جستجوی هوشمند")
    col1, col2, col3 = st.columns(3)
    with col1:
        search_query = st.text_input("کلمات کلیدی (مثال: آپارتمان تایمنی کرایی)")
        prop_type = st.multiselect("نوع ملک", ["فروشی", "کرایی", "گرویی", "شریک‌آباد"], default=[])
    with col2:
        locations = st.multiselect("محل", LOCATIONS, default=[])
        min_rooms = st.number_input("حداقل اتاق", min_value=0, value=0)
    with col3:
        max_price = st.number_input("حداکثر قیمت", min_value=0.0, value=0.0)
        currency_filter = st.selectbox("واحد پول", ["همه", "افغانی", "دالر"])

    if st.button("جستجو کن", type="primary"):
        conn = sqlite3.connect(DB_PATH)
        df = pd.read_sql_query("SELECT * FROM properties WHERE status != 'فروخته‌شده' OR status IS NULL OR status = 'فعال'", conn)
        conn.close()

        if df.empty:
            st.warning("هنوز ملکی ثبت نشده است.")
        else:
            if prop_type:
                df = df[df['type'].isin(prop_type)]
            if locations and "سایر" not in locations:
                df = df[df['location'].isin(locations)]
            if min_rooms > 0:
                df = df[df['rooms'] >= min_rooms]
            if max_price > 0:
                df = df[(df['price'] <= max_price) | (df['price'] == 0)]
            if currency_filter != "همه":
                df = df[df['currency'] == currency_filter]

            if search_query:
                df['score'] = df.apply(lambda r: smart_score(search_query, r['title'], r['description'], r['location']), axis=1)
                df = df[df['score'] > 0].sort_values('score', ascending=False)
            else:
                df['score'] = 1

            if df.empty:
                st.info("ملکی با این مشخصات پیدا نشد.")
            else:
                st.success(f"{len(df)} ملک پیدا شد")
                for _, row in df.iterrows():
                    with st.expander(f"{row['title']} | {row['type']} | {row['location']}"):
                        if row.get('photo_path') and os.path.exists(str(row['photo_path'])):
                            st.image(row['photo_path'], width=320)
                        st.write(f"**قیمت:** {row['price'] if row['price'] > 0 else 'تماس'} {row['currency']}")
                        st.write(f"**اتاق:** {row['rooms']} | **تشناب:** {row['bathrooms']} | **مساحت:** {row['area_m2']} متر")
                        if row['area_m2'] and row['price'] and row['price'] > 0:
                            st.write(f"**قیمت هر متر:** {round(row['price']/row['area_m2'], 1)} {row['currency']}")
                        st.write(f"**توضیحات:** {row['description']}")
                        st.write(f"**تماس:** {row['contact']}")
                        url = map_url(row['location'])
                        if url:
                            st.markdown(f"[🗺️ باز کردن نقشه {row['location']}]({url})")
                        st.caption(f"منبع: {row['source']} | تاریخ: {row['date_added']} | امتیاز کیفیت: محاسبه شده")

# تب افزودن ملک + عکس
with tab2:
    st.subheader("افزودن ملک جدید + عکس")
    with st.form("add_property"):
        title = st.text_input("عنوان آگهی")
        ptype = st.selectbox("نوع", ["فروشی", "کرایی", "گرویی", "شریک‌آباد"])
        location = st.text_input("محل (مثال: تایمنی، شهرنو، شریک‌آباد)")
        district = st.text_input("ناحیه")
        rooms = st.number_input("تعداد اتاق", min_value=0, value=3)
        bathrooms = st.number_input("تعداد تشناب", min_value=0, value=2)
        area = st.number_input("مساحت (متر مربع)", min_value=0.0, value=100.0)
        price = st.number_input("قیمت", min_value=0.0, value=0.0)
        currency = st.selectbox("واحد", ["افغانی", "دالر", "تماس"])
        description = st.text_area("توضیحات")
        contact = st.text_input("شماره تماس")
        source = st.selectbox("منبع", ["کاربر", "فیسبوک", "واتساپ", "سایر"])
        photo = st.file_uploader("عکس ملک (اختیاری)", type=["jpg", "jpeg", "png", "webp"])
        submitted = st.form_submit_button("ثبت ملک")
        if submitted and title:
            photo_path = None
            if photo is not None:
                ext = photo.name.split(".")[-1]
                photo_path = os.path.join(PHOTOS_DIR, f"{datetime.now().strftime('%Y%m%d%H%M%S')}_{title[:20].replace(' ', '_')}.{ext}")
                with open(photo_path, "wb") as f:
                    f.write(photo.getbuffer())
            conn = sqlite3.connect(DB_PATH)
            c = conn.cursor()
            c.execute('''
                INSERT INTO properties (title, type, location, district, rooms, bathrooms, area_m2, price, currency, description, contact, date_added, source, photo_path, map_query)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (title, ptype, location, district, rooms, bathrooms, area, price, currency, description, contact,
                  datetime.now().strftime("%Y-%m-%d"), source, photo_path, location))
            conn.commit()
            conn.close()
            # بررسی هشدارها
            matches = check_alerts_for_property({
                "location": location, "type": ptype, "price": price, "rooms": rooms
            })
            st.success("ملک با موفقیت ثبت شد!" + (f" و با {len(matches)} هشدار مطابقت داشت." if matches else ""))

# تب فیسبوک/واتساپ + اکسل
with tab3:
    st.subheader("📥 وارد کردن از فیسبوک / واتساپ (بهینه‌شده)")
    st.info("""
    **راه‌های عملی، امن و مؤثر برای اتصال اطلاعات فیسبوک و واتساپ به موتور (برای نتیجه بهتر و ارزیابی هوشمند اطلاعات):**
    
    1. **کپی و چسباندن سریع (بهترین روش روزانه)**: آگهی را از گروپ یا صفحه کپی کنید → اینجا بچسبانید (چند آگهی را با خط خالی جدا کنید) → موتور هوشمندانه ارزیابی کیفیت می‌کند و فقط آگهی‌های خوب (امتیاز بالا) را ثبت می‌کند.
    2. **اکسپورت واتساپ (.txt)**: در گروپ واتساپ → منو (سه نقطه) → Export chat → بدون رسانه → فایل .txt را آپلود کنید. موتور پیام‌ها را استخراج، ارزیابی و ثبت می‌کند.
    3. **گروپ‌های عمومی فیسبوک** (عضو شوید و آگهی‌ها را کپی کنید):
       """ + "\n".join([f"   - {g}" for g in PUBLIC_FB_GROUPS]) + """
    
    **نکته مهم**: اتصال مستقیم خودکار کامل به گروپ‌های خصوصی یا صفحات خصوصی به دلیل محدودیت‌های فنی، حریم خصوصی و قوانین فیسبوک/واتساپ ممکن نیست. اما این روش‌ها بهترین، سریع‌ترین و قانونی‌ترین راه برای ارزیابی اطلاعات و نتایج دقیق‌تر است.
    موتور به صورت هوشمند قیمت (با پشتیبانی میلیون، لک، هزار، بسوه)، نوع (کرایی/فروشی/گرویی/شریک‌آباد)، محل (میرزایی، قلعه میرزا، شریک‌آباد، تایمنی و غیره)، اتاق، تماس (چند شماره) و امتیاز کیفیت را استخراج و ارزیابی می‌کند.
    
    **پیشنهاد بهینه‌سازی**: روزانه ۵-۱۰ آگهی خوب را کپی کنید یا هفته‌ای یک بار اکسپورت واتساپ بگیرید تا پایگاه داده به‌روز بماند و تطبیق خریدار/کرایه‌گیر/شرکت دقیق‌تر شود.
    **نسخه بهینه‌شده v3.4**: استخراج بهتر برای مناطق میرزایی/گرویی/شریک‌آباد، امتیاز کیفیت بالاتر برای این مناطق، پشتیبانی کامل از فرمت‌های قیمت و چند شماره تماس.
    """)
    min_quality = st.slider("حداقل امتیاز کیفیت برای ثبت خودکار", 20, 80, 40, help="آگهی‌های با امتیاز بالاتر از این مقدار ثبت می‌شوند.")
    raw_text = st.text_area("متن آگهی‌ها (چند آگهی را با خط خالی جدا کنید)", height=180,
                            placeholder="خانه فروشی در تایمنی\n۳ اتاقه\nقیمت ۵۰۰۰۰ دالر\nتماس: 079xxxxxxx")
    if st.button("تحلیل و ثبت از متن", type="primary"):
        if raw_text.strip():
            listings = re.split(r'\n\s*\n|---+|\n{2,}', raw_text)
            added = 0
            previews = []
            conn = sqlite3.connect(DB_PATH)
            c = conn.cursor()
            for listing in listings:
                parsed = parse_listing_text(listing)
                if parsed and (parsed["title"] or parsed["location"] or parsed["contact"]):
                    quality = parsed.get("quality", 0)
                    previews.append({
                        "عنوان": parsed["title"][:50],
                        "نوع": parsed["type"],
                        "محل": parsed["location"],
                        "قیمت": parsed["price"],
                        "کیفیت": quality,
                        "تماس": parsed["contact"]
                    })
                    if quality >= min_quality:
                        c.execute("SELECT id FROM properties WHERE title=? AND contact=? AND price=?",
                                  (parsed["title"], parsed["contact"], parsed["price"]))
                        if not c.fetchone():
                            c.execute('''
                                INSERT INTO properties (title, type, location, district, rooms, bathrooms, area_m2, price, currency, description, contact, date_added, source, map_query)
                                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                            ''', (
                                parsed["title"], parsed["type"], parsed["location"], parsed["district"],
                                parsed["rooms"], parsed["bathrooms"], parsed["area_m2"], parsed["price"],
                                parsed["currency"], parsed["description"], parsed["contact"],
                                datetime.now().strftime("%Y-%m-%d"), parsed["source"], parsed["location"]
                            ))
                            added += 1
            conn.commit()
            conn.close()
            if previews:
                st.write("**پیش‌نمایش آگهی‌های تحلیل‌شده:**")
                st.dataframe(pd.DataFrame(previews), use_container_width=True)
            st.success(f"✅ {added} آگهی جدید با کیفیت مناسب (بالاتر از {min_quality}) ثبت شد!") if added else st.warning("آگهی قابل تشخیص یا تکراری یا کیفیت پایین بود.")
        else:
            st.warning("متن وارد کنید.")

    st.divider()
    st.subheader("📂 آپلود فایل اکسپورت واتساپ (.txt)")
    st.caption("در واتساپ: چت → منو → Export chat → بدون رسانه → فایل .txt را اینجا آپلود کنید.")
    wa_file = st.file_uploader("فایل .txt واتساپ", type=["txt"])
    if wa_file and st.button("تحلیل فایل واتساپ"):
        content = wa_file.read().decode("utf-8", errors="ignore")
        messages = parse_whatsapp_export(content)
        st.write(f"تعداد پیام‌های استخراج‌شده: {len(messages)}")
        added = 0
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        for msg in messages:
            parsed = parse_listing_text(msg)
            if parsed and parsed.get("quality", 0) >= min_quality:  # فقط آگهی‌های با کیفیت خوب (بر اساس تنظیم کاربر)
                c.execute("SELECT id FROM properties WHERE title=? AND contact=?",
                          (parsed["title"], parsed["contact"]))
                if not c.fetchone():
                    c.execute('''
                        INSERT INTO properties (title, type, location, district, rooms, bathrooms, area_m2, price, currency, description, contact, date_added, source, map_query)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (
                        parsed["title"], parsed["type"], parsed["location"], parsed["district"],
                        parsed["rooms"], parsed["bathrooms"], parsed["area_m2"], parsed["price"],
                        parsed["currency"], parsed["description"], parsed["contact"],
                        datetime.now().strftime("%Y-%m-%d"), "واتساپ اکسپورت", parsed["location"]
                    ))
                    added += 1
        conn.commit()
        conn.close()
        st.success(f"✅ {added} آگهی با کیفیت از واتساپ ثبت شد!")

    st.divider()
    st.subheader("🌐 دریافت خودکار از منابع عمومی (AzadBazar)")
    st.caption("آخرین آگهی‌های عمومی کابل را از سایت AzadBazar می‌گیرد (نیاز به اینترنت).")
    if st.button("دریافت آگهی‌های جدید از AzadBazar", type="secondary"):
        with st.spinner("در حال دریافت آگهی‌ها..."):
            new_listings = scrape_azadbazar_kabul(max_pages=3)
        if new_listings:
            conn = sqlite3.connect(DB_PATH)
            c = conn.cursor()
            added = 0
            for p in new_listings:
                c.execute("SELECT id FROM properties WHERE title LIKE ? OR (price=? AND location=?)",
                          (p["title"][:30] + "%", p["price"], p["location"]))
                if not c.fetchone():
                    c.execute('''
                        INSERT INTO properties (title, type, location, district, rooms, bathrooms, area_m2, price, currency, description, contact, date_added, source, map_query)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (
                        p["title"], p["type"], p["location"], p["district"],
                        p["rooms"], p["bathrooms"], p["area_m2"], p["price"],
                        p["currency"], p["description"][:500], p["contact"],
                        datetime.now().strftime("%Y-%m-%d"), p["source"], p["location"]
                    ))
                    added += 1
            conn.commit()
            conn.close()
            st.success(f"✅ {added} آگهی جدید از AzadBazar اضافه شد!")
            st.json([{"عنوان": x["title"][:60], "نوع": x["type"], "قیمت": x["price"]} for x in new_listings[:5]])
        else:
            st.warning("آگهی جدیدی پیدا نشد یا سایت در دسترس نبود.")

    st.divider()
    st.subheader("📂 وارد کردن از فایل اکسل")
    st.markdown("""
    ستون‌های مورد نیاز (نام ستون‌ها دقیق باشد):
    `title, type, location, district, rooms, bathrooms, area_m2, price, currency, description, contact, source`
    """)
    # دانلود قالب نمونه
    sample_df = pd.DataFrame([{
        "title": "آپارتمان ۳ اطاقه تایمنی",
        "type": "کرایی",
        "location": "تایمنی",
        "district": "ناحیه ۴",
        "rooms": 3,
        "bathrooms": 2,
        "area_m2": 120,
        "price": 15000,
        "currency": "افغانی",
        "description": "نمونه",
        "contact": "079xxxxxxx",
        "source": "اکسل"
    }])
    buf = BytesIO()
    sample_df.to_excel(buf, index=False)
    st.download_button("⬇️ دانلود قالب اکسل نمونه", buf.getvalue(), "namone_amlak.xlsx",
                       "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

    excel_file = st.file_uploader("فایل اکسل را انتخاب کنید", type=["xlsx", "xls"])
    if excel_file and st.button("وارد کردن از اکسل"):
        try:
            df_imp = pd.read_excel(excel_file)
            required = ["title", "type", "location"]
            missing = [c for c in required if c not in df_imp.columns]
            if missing:
                st.error(f"ستون‌های ضروری کم است: {missing}")
            else:
                conn = sqlite3.connect(DB_PATH)
                c = conn.cursor()
                count = 0
                for _, r in df_imp.iterrows():
                    c.execute('''
                        INSERT INTO properties (title, type, location, district, rooms, bathrooms, area_m2, price, currency, description, contact, date_added, source, map_query)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (
                        str(r.get("title", "")),
                        str(r.get("type", "فروشی")),
                        str(r.get("location", "")),
                        str(r.get("district", "")),
                        int(r.get("rooms", 0) or 0),
                        int(r.get("bathrooms", 0) or 0),
                        float(r.get("area_m2", 0) or 0),
                        float(r.get("price", 0) or 0),
                        str(r.get("currency", "تماس")),
                        str(r.get("description", "")),
                        str(r.get("contact", "")),
                        datetime.now().strftime("%Y-%m-%d"),
                        str(r.get("source", "اکسل")),
                        str(r.get("location", ""))
                    ))
                    count += 1
                conn.commit()
                conn.close()
                st.success(f"✅ {count} ملک از اکسل وارد شد!")
        except Exception as e:
            st.error(f"خطا در خواندن فایل: {e}")

# تب هشدار قیمت
with tab4:
    st.subheader("🔔 هشدار قیمت")
    st.info("وقتی ملکی مطابق شرایط شما ثبت شود، در بخش افزودن ملک اطلاع داده می‌شود. بعداً می‌توانید شماره خود را برای پیامک/واتساپ نگه دارید.")
    with st.form("add_alert"):
        a_name = st.text_input("نام شما")
        a_contact = st.text_input("شماره تماس / واتساپ")
        a_loc = st.selectbox("محل مورد نظر", ["هر محل"] + [l for l in LOCATIONS if l != "سایر"])
        a_type = st.selectbox("نوع ملک", ["هر نوع", "فروشی", "کرایی", "گرویی", "شریک‌آباد"])
        a_max = st.number_input("حداکثر قیمت", min_value=0.0, value=0.0)
        a_cur = st.selectbox("واحد", ["افغانی", "دالر"])
        a_rooms = st.number_input("حداقل اتاق", min_value=0, value=0)
        if st.form_submit_button("ثبت هشدار"):
            if a_name:
                conn = sqlite3.connect(DB_PATH)
                c = conn.cursor()
                c.execute('''
                    INSERT INTO price_alerts (name, contact, location, prop_type, max_price, currency, min_rooms, date_added, active)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1)
                ''', (a_name, a_contact, a_loc, a_type, a_max, a_cur, a_rooms, datetime.now().strftime("%Y-%m-%d")))
                conn.commit()
                conn.close()
                st.success("هشدار ثبت شد!")
            else:
                st.warning("نام را وارد کنید.")

    st.subheader("هشدارهای فعال")
    conn = sqlite3.connect(DB_PATH)
    alerts_df = pd.read_sql_query("SELECT * FROM price_alerts WHERE active=1 ORDER BY id DESC", conn)
    conn.close()
    if not alerts_df.empty:
        st.dataframe(alerts_df[["id", "name", "contact", "location", "prop_type", "max_price", "currency", "min_rooms"]], use_container_width=True)
    else:
        st.caption("هنوز هشداری ثبت نشده.")

# تب درخواست‌ها
with tab5:
    st.subheader("ثبت درخواست خریدار / کرایه‌گیر / شرکت")
    with st.form("add_request"):
        rtype = st.selectbox("نوع درخواست‌کننده", ["خریدار", "کرایه‌گیر", "شرکت ساختمانی"])
        name = st.text_input("نام")
        contact = st.text_input("تماس")
        desired_type = st.selectbox("نوع ملک مورد نظر", ["فروشی", "کرایی", "گرویی", "شریک‌آباد", "هر کدام"])
        desired_loc = st.text_input("محل مورد نظر")
        min_rooms_r = st.number_input("حداقل اتاق", min_value=0, value=0, key="req_rooms")
        max_price_r = st.number_input("حداکثر بودجه", min_value=0.0, value=0.0, key="req_price")
        notes = st.text_area("توضیحات اضافی")
        submitted_r = st.form_submit_button("ثبت درخواست")
        if submitted_r and name:
            conn = sqlite3.connect(DB_PATH)
            c = conn.cursor()
            c.execute('''
                INSERT INTO requests (requester_type, name, contact, desired_type, desired_location, min_rooms, max_price, notes, date_added)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (rtype, name, contact, desired_type, desired_loc, min_rooms_r, max_price_r, notes, datetime.now().strftime("%Y-%m-%d")))
            conn.commit()
            conn.close()
            st.success("درخواست ثبت شد!")

    st.subheader("درخواست‌ها و تطبیق")
    conn = sqlite3.connect(DB_PATH)
    req_df = pd.read_sql_query("SELECT * FROM requests", conn)
    prop_df = pd.read_sql_query("SELECT * FROM properties", conn)
    conn.close()
    if not req_df.empty:
        for _, req in req_df.iterrows():
            with st.expander(f"{req['requester_type']}: {req['name']} - {req['desired_location'] or 'هر محل'}"):
                st.write(f"تماس: {req['contact']}")
                st.write(f"توضیحات: {req['notes']}")
                matches = prop_df.copy()
                if req['desired_type'] != "هر کدام":
                    matches = matches[matches['type'] == req['desired_type']]
                if req['desired_location']:
                    matches = matches[matches['location'].str.contains(str(req['desired_location']), case=False, na=False)]
                if req['min_rooms'] > 0:
                    matches = matches[matches['rooms'] >= req['min_rooms']]
                if req['max_price'] > 0:
                    matches = matches[(matches['price'] <= req['max_price']) | (matches['price'] == 0)]
                if not matches.empty:
                    st.write(f"**{len(matches)} ملک مطابق:**")
                    st.dataframe(matches[['title', 'type', 'location', 'price', 'currency', 'rooms', 'contact']].head(8), use_container_width=True)
                else:
                    st.info("ملک مطابقی فعلاً وجود ندارد.")

# تب آمار
with tab6:
    st.subheader("📊 آمار و تحلیل پیشرفته")
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query("SELECT * FROM properties", conn)
    conn.close()
    if not df.empty:
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("کل املاک", len(df))
        c2.metric("فروشی", len(df[df['type'] == 'فروشی']))
        c3.metric("کرایی", len(df[df['type'] == 'کرایی']))
        c4.metric("گرویی / شریک‌آباد", len(df[df['type'].isin(['گرویی', 'شریک‌آباد'])]))
        st.subheader("توزیع بر اساس محل")
        st.bar_chart(df['location'].value_counts().head(12))
        priced = df[df['price'] > 0]
        if not priced.empty:
            st.subheader("میانگین قیمت بر اساس محل و نوع")
            st.dataframe(priced.groupby(['location', 'type', 'currency'])['price'].mean().round(0).reset_index().rename(columns={'price': 'میانگین'}), use_container_width=True)
            # قیمت هر متر
            with_area = priced[priced['area_m2'] > 0]
            if not with_area.empty:
                with_area['price_per_m2'] = with_area['price'] / with_area['area_m2']
                st.subheader("میانگین قیمت هر متر مربع")
                st.dataframe(with_area.groupby(['location', 'type'])['price_per_m2'].mean().round(1).reset_index(), use_container_width=True)
        stats = get_price_stats()
        if stats is not None:
            st.subheader("آمار کامل قیمت")
            st.dataframe(stats, use_container_width=True)
    else:
        st.info("هنوز داده‌ای نیست.")

# تب همه املاک
with tab7:
    st.subheader("همه املاک ثبت‌شده")
    conn = sqlite3.connect(DB_PATH)
    all_df = pd.read_sql_query(
        "SELECT id, title, type, location, rooms, price, currency, contact, source, date_added FROM properties ORDER BY date_added DESC",
        conn)
    conn.close()
    if not all_df.empty:
        st.dataframe(all_df, use_container_width=True)
        excel_buf = BytesIO()
        all_df.to_excel(excel_buf, index=False)
        st.download_button("⬇️ دانلود همه املاک به اکسل", excel_buf.getvalue(),
                           "amlak_kabul.xlsx",
                           "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    else:
        st.info("هنوز ملکی ثبت نشده است.")
