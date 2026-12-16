"""ساخت دیتابیس جدید amlak.db از اسکیمای داخل app.py v34 + داده نمونه"""
import sqlite3, os
from datetime import datetime
WS="/tmp/sider-harness/data/sessions/01M9TK1RHH8EAYYK344Q42YMF4/workspace/amlak-app"
DB=os.path.join(WS,"amlak.db")
if os.path.exists(DB): os.remove(DB)
conn=sqlite3.connect(DB); c=conn.cursor()
c.executescript("""
CREATE TABLE properties (
  id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT, type TEXT, location TEXT, district TEXT,
  rooms INTEGER, bathrooms INTEGER, area_m2 REAL, price REAL, currency TEXT, description TEXT,
  contact TEXT, date_added TEXT, source TEXT DEFAULT 'کاربر', status TEXT DEFAULT 'فعال',
  photo_path TEXT, map_query TEXT);
CREATE TABLE requests (
  id INTEGER PRIMARY KEY AUTOINCREMENT, requester_type TEXT, name TEXT, contact TEXT,
  desired_type TEXT, desired_location TEXT, min_rooms INTEGER, max_price REAL, notes TEXT, date_added TEXT);
CREATE TABLE price_alerts (
  id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, contact TEXT, location TEXT, prop_type TEXT,
  max_price REAL, currency TEXT, min_rooms INTEGER, date_added TEXT, active INTEGER DEFAULT 1);
CREATE INDEX idx_properties_type ON properties(type);
CREATE INDEX idx_properties_location ON properties(location);
""")
SAMPLE=[
 ("آپارتمان ۳ اطاقه لکس کرایی تایمنی","کرایی","تایمنی","ناحیه ۴",3,2,140,0,"تماس","آپارتمان نوساخت لکس در تایمنی، منزل چهارم","079xxxxxxx","عمومی"),
 ("آپارتمان سه خوابه مکمل فرنیچر فروشی کارته چهار","فروشی","کارته چهار","ناحیه",3,2,120,90000,"دالر","آپارتمان مفروش نوساخت در کارته چهار","070xxxxxxx","عمومی"),
 ("آپارتمان نوساخت ۴ اطاقه فول آفتاب‌رخ خیرخانه","فروشی","خیرخانه","ناحیه",4,2,150,75000,"دالر","آپارتمان آفتاب‌رخ در خیرخانه","078xxxxxxx","عمومی"),
 ("اپارتمان کرایی دو اطاقه تایمنی","کرایی","تایمنی","ناحیه ۴",2,1,80,13000,"افغانی","کرایی با مرکز گرمی","079xxxxxxx","عمومی"),
 ("خانه دومنزله فروشی قلعه میرزا","فروشی","قلعه میرزا","ناحیه",6,6,200,38000,"دالر","خانه دو منزله با ۶ اتاق و ۶ تشناب در قلعه میرزا","0799xxxxxxx","عمومی"),
 ("آپارتمان ۴ اطاقه فروشی خوشحال خان","فروشی","خوشحال خان","ناحیه ۵",4,2,292,0,"تماس","آپارتمان بزرگ در خوشحال خان","070xxxxxxx","عمومی"),
 ("حویلی فروشی ناحیه هفت","فروشی","ناحیه ۷","ناحیه ۷",4,3,187,4600000,"افغانی","یک دربند حویلی نوساخت","078xxxxxxx","عمومی"),
 ("آپارتمان کرایی شهرنو","کرایی","شهرنو","ناحیه ۱۰",4,3,175,0,"تماس","آپارتمان کرایی در شهرنو","079xxxxxxx","عمومی"),
 ("زمین برای شریک‌آباد تایمنی","شریک‌آباد","تایمنی","ناحیه ۴",0,0,300,0,"تماس","زمین آماده شراکت برای ساخت آپارتمان","078xxxxxxx","عمومی"),
 ("آپارتمان فروشی قلعه فتح‌الله","فروشی","قلعه فتح‌الله","ناحیه ۱۰",3,2,125,73000,"دالر","آپارتمان نوساز با تمام لوازم","070xxxxxxx","عمومی"),
 ("خانه کرایی کارته پروان","کرایی","کارته پروان","ناحیه",9,6,400,1400,"دالر","خانه VIP چهار منزله","079xxxxxxx","عمومی"),
 ("آپارتمان کرایی پروژه تایمنی","کرایی","پروژه تایمنی","ناحیه ۴",5,3,167,25000,"افغانی","آپارتمان ۵ اطاقه","078xxxxxxx","عمومی"),
]
today=datetime.now().strftime("%Y-%m-%d")
for p in SAMPLE:
    c.execute("INSERT INTO properties (title,type,location,district,rooms,bathrooms,area_m2,price,currency,description,contact,date_added,source,map_query) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
              (*p[:11], today, p[11], p[2]))
conn.commit()
for t in ("properties","requests","price_alerts"):
    print(t, c.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0])
print("integrity:", c.execute("PRAGMA integrity_check").fetchone())
conn.close(); print("size bytes:", os.path.getsize(DB))
