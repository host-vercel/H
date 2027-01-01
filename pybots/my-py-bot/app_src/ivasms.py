import time
import math
import re
import json
import os
import html
import random
import uuid
import hashlib
import pickle
import cloudscraper
import requests
import phonenumbers
from phonenumbers import geocoder
from bs4 import BeautifulSoup
from datetime import datetime, date, timedelta
from threading import Thread, Event
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import quote_plus, urlparse
import shutil

BOT_TOKEN =" 7917611753:AAEPKDoeXHme9eOTn7_8umupQdwMjdULRE4"
MAIN_ADMIN_ID = 8741083254

# ── Multilang helper ──────────────────────────────────────────────────────────
_ML = {
    "not_subscribed": {
        "en": "⚠️ You haven't joined all channels yet!",
        "ar": "⚠️ لم تنضم إلى جميع القنوات بعد!",
        "ru": "⚠️ Вы ещё не вступили во все каналы!",
        "bn": "⚠️ আপনি এখনো সব চ্যানেলে যোগ দেননি!",
    },
    "join_first": {
        "en": "❌ Join all channels first!",
        "ar": "❌ انضم إلى جميع القنوات أولاً!",
        "ru": "❌ Сначала вступите во все каналы!",
        "bn": "❌ আগে সব চ্যানেলে যোগ দিন!",
    },
    "subscribe_first": {
        "en": "❌ Please subscribe to all channels first!",
        "ar": "❌ يرجى الاشتراك في جميع القنوات أولاً!",
        "ru": "❌ Пожалуйста, подпишитесь на все каналы сначала!",
        "bn": "❌ অনুগ্রহ করে আগে সব চ্যানেলে সাবস্ক্রাইব করুন!",
    },
    "country_not_found": {
        "en": "❌ Country not found!",
        "ar": "❌ الدولة غير موجودة!",
        "ru": "❌ Страна не найдена!",
        "bn": "❌ দেশ পাওয়া যায়নি!",
    },
    "no_numbers": {
        "en": "❌ No numbers available for this country!",
        "ar": "❌ لا توجد أرقام متاحة لهذه الدولة!",
        "ru": "❌ Нет доступных номеров для этой страны!",
        "bn": "❌ এই দেশের জন্য কোনো নম্বর পাওয়া যাচ্ছে না!",
    },
    "no_countries": {
        "en": "❌ No countries available!",
        "ar": "❌ لا توجد دول متاحة!",
        "ru": "❌ Нет доступных стран!",
        "bn": "❌ কোনো দেশ পাওয়া যাচ্ছে না!",
    },
    "no_country_selected": {
        "en": "❌ No country selected!",
        "ar": "❌ لم يتم اختيار دولة!",
        "ru": "❌ Страна не выбрана!",
        "bn": "❌ কোনো দেশ নির্বাচন করা হয়নি!",
    },
    "number_changed": {
        "en": "✅ Number changed!",
        "ar": "✅ تم تغيير الرقم!",
        "ru": "✅ Номер изменён!",
        "bn": "✅ নম্বর পরিবর্তিত হয়েছে!",
    },
    "choose_country": {
        "en": "<tg-emoji emoji-id='5447410659077661506'>🌐</tg-emoji><b> Select a country </b><tg-emoji emoji-id='5406745015365943482'>⬇️</tg-emoji>",
        "ar": "<tg-emoji emoji-id='5447410659077661506'>🌐</tg-emoji><b> اختر دولة </b><tg-emoji emoji-id='5406745015365943482'>⬇️</tg-emoji>",
        "ru": "<b><tg-emoji emoji-id='5447410659077661506'>🌐</tg-emoji></b><b> Выберите страну </b><b><tg-emoji emoji-id='5406745015365943482'>⬇️</tg-emoji></b>",
        "bn": "<tg-emoji emoji-id='5447410659077661506'>🌐</tg-emoji><b> একটি দেশ বেছে নিন </b><tg-emoji emoji-id='5406745015365943482'>⬇️</tg-emoji>",
    },
    "change_number": {
        "en": "Change Number",
        "ar": "تغيير الرقم",
        "ru": "Сменить номер",
        "bn": "নম্বর পরিবর্তন",
    },
    "change_country": {
        "en": "Change Country",
        "ar": "تغيير الدولة",
        "ru": "Сменить страну",
        "bn": "দেশ পরিবর্তন",
    },
    "back": {
        "en": "Back",
        "ar": "رجوع",
        "ru": "Назад",
        "bn": "ফিরে যান",
    },
    "banned": {
        "en": "⛔ You have been banned from using this bot.",
        "ar": "⛔ لقد تم حظرك من استخدام هذا البوت.",
        "ru": "⛔ Вы заблокированы в этом боте.",
        "bn": "⛔ আপনাকে এই বটে নিষিদ্ধ করা হয়েছে।",
    },
    "waiting_otp": {
        "en": "⏳ Status: Waiting For OTP..",
        "ar": "⏳ الحالة: في انتظار كود التحقق..",
        "ru": "⏳ Статус: Ожидание OTP..",
        "bn": "⏳ অবস্থা: OTP-এর জন্য অপেক্ষা করছি..",
    },
    "tap_copy": {
        "en": "Tap any number to copy it",
        "ar": "اضغط على أي رقم لنسخه",
        "ru": "Нажмите на любой номер, чтобы скопировать",
        "bn": "কপি করতে যেকোনো নম্বর ট্যাপ করুন",
    },
    "numbers_assigned": {
        "en": "Numbers Assigned!",
        "ar": "تم تعيين الأرقام!",
        "ru": "Номера назначены!",
        "bn": "নম্বর নির্ধারিত!",
    },
    "numbers_changed": {
        "en": "Numbers Changed!",
        "ar": "تم تغيير الأرقام!",
        "ru": "Номера изменены!",
        "bn": "নম্বর পরিবর্তিত!",
    },
    "number_selected": {
        "en": "Number Selected!",
        "ar": "تم اختيار الرقم!",
        "ru": "Номер выбран!",
        "bn": "নম্বর নির্বাচিত!",
    },
    "otp_group": {
        "en": "OTP Group",
        "ar": "جروب OTP",
        "ru": "OTP Группа",
        "bn": "OTP গ্রুপ",
    },
    "get_number_btn": {
        "en": "📲 Take a number",
        "ar": "📲 احصل على رقم",
        "ru": "📲 Получить номер",
        "bn": "📲 নম্বর নিন",
    },
    "my_account_btn": {
        "en": "👤 My Account",
        "ar": "👤 حسابي",
        "ru": "👤 Мой аккаунт",
        "bn": "👤 আমার অ্যাকাউন্ট",
    },
    "change_lang_btn": {
        "en": "🌍 Language",
        "ru": "🌍 Язык",
        "bn": "🌍 ভাষা",
        "es": "🌍 Idioma",
        "hi": "🌍 भाषा",
        "ur": "🌍 زبان",
        "id": "🌍 Bahasa",
    },
}

def ml(user_id_or_lang, key):
    """Get multilang string by user_id or lang code"""
    if isinstance(user_id_or_lang, str) and user_id_or_lang in ("en","ru","bn","ar","es","hi","ur","id"):
        lang = user_id_or_lang
    else:
        lang = get_user_language(user_id_or_lang)
    return _ML.get(key, {}).get(lang, _ML.get(key, {}).get("en", key))

# ─────────────────────────────────────────────────────────────────────────────
#  🌐 اللغات الأربعة: عربي / إنجليزي / بنغالي (bn) / أردو (ur)
#   get_lang4(user) → en / ar / bn / ur
#   tr(user_or_lang, key) → النص بلغة المستخدم (لو مش موجود → إنجليزي)
# ─────────────────────────────────────────────────────────────────────────────
LANGS4 = ("en", "ar", "bn", "ur")

def get_lang4(user_id_or_lang):
    if isinstance(user_id_or_lang, str) and user_id_or_lang in LANGS4:
        return user_id_or_lang
    try:
        lang = USERS.get(str(user_id_or_lang), {}).get("language", "en")
    except Exception:
        lang = "en"
    return lang if lang in LANGS4 else "en"

_TR = {
    # قايمة الأرقام
    "num_title":   {"en": "Number", "ar": "الرقم", "bn": "নম্বর", "ur": "نمبر"},
    "num_cn":      {"en": "Change Number", "ar": "تغيير الرقم", "bn": "নম্বর পরিবর্তন", "ur": "نمبر تبدیل کریں"},
    "num_cc":      {"en": "Change Country", "ar": "تغيير الدولة", "bn": "দেশ পরিবর্তন", "ur": "ملک تبدیل کریں"},
    "num_gl":      {"en": "Group Link", "ar": "رابط الجروب", "bn": "গ্রুপ লিংক", "ur": "گروپ لنک"},
    "num_bm":      {"en": "Back to Main", "ar": "الرجوع للرئيسية", "bn": "মূল মেনুতে ফিরুন", "ur": "مین مینو پر واپس"},
    # قايمة المنصات والدول
    "plt_title":   {"en": "Select Platform", "ar": "اختر المنصة", "bn": "প্ল্যাটফর্ম বেছে নিন", "ur": "پلیٹ فارم منتخب کریں"},
    "cty_for":     {"en": "Choose country for", "ar": "اختر الدولة لـ", "bn": "দেশ বেছে নিন —", "ur": "ملک منتخب کریں —"},
    "cty_all":     {"en": "Choose Country", "ar": "اختر الدولة", "bn": "দেশ বেছে নিন", "ur": "ملک منتخب کریں"},
    "back_srv":    {"en": "← Back to Services", "ar": "الرجوع للخدمات ←", "bn": "← সার্ভিসে ফিরুন", "ur": "← سروسز پر واپس"},
    # رسالة الكود
    "next_reward": {"en": "Next reward", "ar": "المكافأة الجاية", "bn": "পরবর্তী পুরস্কার", "ur": "اگلا انعام"},
    "your_codes":  {"en": "Your codes", "ar": "أكوادك", "bn": "আপনার কোড", "ur": "آپ کے کوڈز"},
    "codes_left":  {"en": "{n} codes left", "ar": "فاضلك {n}", "bn": "আর {n}টি কোড", "ur": "{n} کوڈ باقی"},
    "wd_left":     {"en": "Left to withdraw", "ar": "باقي على السحب", "bn": "উত্তোলনে বাকি", "ur": "نکالنے کے لیے باقی"},
    "wd_ready":    {"en": "Ready to withdraw", "ar": "تقدر تسحب دلوقتي", "bn": "এখন তুলতে পারবেন", "ur": "اب نکال سکتے ہیں"},
    # انتهاء الحجز
    "res_title":   {"en": "Reservation expired", "ar": "انتهت مدة الحجز", "bn": "রিজার্ভেশনের সময় শেষ", "ur": "ریزرویشن کا وقت ختم"},
    "res_body":    {"en": "Your reserved numbers were removed. Don't use any old number, you won't receive its code.",
                    "ar": "تم حذف الأرقام المحجوزة. متستخدمش أي رقم قديم، الكود مش هيوصلك عليه.",
                    "bn": "আপনার রিজার্ভ করা নম্বরগুলো মুছে ফেলা হয়েছে। পুরনো কোনো নম্বর ব্যবহার করবেন না, এর কোড আসবে না।",
                    "ur": "آپ کے محفوظ نمبر ہٹا دیے گئے ہیں۔ کوئی پرانا نمبر استعمال نہ کریں، اس کا کوڈ نہیں آئے گا۔"},
    "get_new_num": {"en": "Get New Number", "ar": "رقم جديد", "bn": "নতুন নম্বর নিন", "ur": "نیا نمبر لیں"},
    # حركة المرور
    "lt_title":    {"en": "Live Traffic — Last hour", "ar": "حركة المرور المباشر — آخر ساعة",
                    "bn": "লাইভ ট্রাফিক — শেষ ১ ঘণ্টা", "ur": "لائیو ٹریفک — آخری گھنٹہ"},
    "lt_codes":    {"en": "{n} Codes", "ar": "{n} كود", "bn": "{n}টি কোড", "ur": "{n} کوڈز"},
    "lt_country":  {"en": "Country", "ar": "الدولة", "bn": "দেশ", "ur": "ملک"},
    "lt_traffic":  {"en": "Traffic", "ar": "الحركة", "bn": "ট্রাফিক", "ur": "ٹریفک"},
    "lt_high":     {"en": "High", "ar": "عالي", "bn": "বেশি", "ur": "زیادہ"},
    "lt_med":      {"en": "Medium", "ar": "متوسط", "bn": "মাঝারি", "ur": "درمیانہ"},
    "lt_low":      {"en": "Low", "ar": "ضعيف", "bn": "কম", "ur": "کم"},
    "lt_tap":      {"en": "Tap a country to take a number", "ar": "دوس على الدولة علشان تاخد رقم",
                    "bn": "নম্বর নিতে একটি দেশে ট্যাপ করুন", "ur": "نمبر لینے کے لیے کسی ملک پر ٹیپ کریں"},
    "lt_none":     {"en": "No codes in the last hour", "ar": "مفيش أكواد في آخر ساعة",
                    "bn": "শেষ ১ ঘণ্টায় কোনো কোড নেই", "ur": "آخری گھنٹے میں کوئی کوڈ نہیں"},
    "refresh":     {"en": "Refresh", "ar": "تحديث", "bn": "রিফ্রেশ", "ur": "ریفریش"},
    # إشعار المخزون
    "st_head":     {"en": "New Stock Updated!", "ar": "مخزون جديد اتضاف!", "bn": "নতুন স্টক যোগ হয়েছে!", "ur": "نیا اسٹاک شامل ہو گیا!"},
    "st_unit":     {"en": "Pcs", "ar": "رقم", "bn": "টি", "ur": "نمبر"},
    "st_foot":     {"en": "Grab them before they are gone!", "ar": "الحق قبل ما يخلصوا!",
                    "bn": "শেষ হওয়ার আগেই নিয়ে নিন!", "ur": "ختم ہونے سے پہلے حاصل کریں!"},
    "st_c":        {"en": "Country", "ar": "الدولة", "bn": "দেশ", "ur": "ملک"},
    "st_p":        {"en": "Platform", "ar": "المنصة", "bn": "প্ল্যাটফর্ম", "ur": "پلیٹ فارم"},
    "st_n":        {"en": "Qty / Price", "ar": "العدد / السعر", "bn": "সংখ্যা / দাম", "ur": "تعداد / قیمت"},
    "st_get":      {"en": "Get Number", "ar": "خد رقم", "bn": "নম্বর নিন", "ur": "نمبر لیں"},
    # 2FA والبادئة
    "tfa_ask":     {"en": "Send your 2FA secret key\nand I'll send you the code.",
                    "ar": "ابعت مفتاح الـ 2FA (Secret Key)\nوهبعتلك الكود على طول.",
                    "bn": "আপনার 2FA সিক্রেট কী পাঠান\nআমি কোড পাঠিয়ে দেব।",
                    "ur": "اپنی 2FA سیکرٹ کی بھیجیں\nمیں آپ کو کوڈ بھیج دوں گا۔"},
    "tfa_code":    {"en": "2FA Code:", "ar": "كود 2FA:", "bn": "2FA কোড:", "ur": "2FA کوڈ:"},
    "tfa_valid":   {"en": "Valid for {n}s", "ar": "صالح لمدة {n} ثانية", "bn": "{n} সেকেন্ড বৈধ", "ur": "{n} سیکنڈ کے لیے درست"},
    "tfa_bad":     {"en": "❌ Invalid key. Send a valid 2FA secret (letters & numbers).",
                    "ar": "❌ المفتاح ده مش صح، ابعت مفتاح 2FA (حروف وأرقام).",
                    "bn": "❌ ভুল কী। সঠিক 2FA সিক্রেট পাঠান (অক্ষর ও সংখ্যা)।",
                    "ur": "❌ غلط کی۔ درست 2FA سیکرٹ بھیجیں (حروف اور نمبر)۔"},
    "pfx_ask":     {"en": "Send the number prefix\ne.g. 2010", "ar": "ابعت أول أرقام الرقم (البادئة)\nمثلاً: 2010",
                    "bn": "নম্বরের প্রিফিক্স পাঠান\nযেমন: 2010", "ur": "نمبر کا پری فکس بھیجیں\nمثلاً: 2010"},
    "pfx_found":   {"en": "Countries with numbers starting with {d}:", "ar": "الدول اللي فيها أرقام بتبدأ بـ {d}:",
                    "bn": "{d} দিয়ে শুরু হওয়া নম্বর আছে এমন দেশ:", "ur": "{d} سے شروع ہونے والے نمبروں والے ممالک:"},
    "pfx_none":    {"en": "No numbers starting with {d}", "ar": "مفيش أرقام بتبدأ بـ {d}",
                    "bn": "{d} দিয়ে শুরু কোনো নম্বর নেই", "ur": "{d} سے شروع ہونے والا کوئی نمبر نہیں"},
    "pfx_bad":     {"en": "❌ Send digits only (e.g. 2010)", "ar": "❌ ابعت أرقام بس (مثلاً 2010)",
                    "bn": "❌ শুধু সংখ্যা পাঠান (যেমন 2010)", "ur": "❌ صرف نمبر بھیجیں (مثلاً 2010)"},
    "stock_gone":  {"en": "These numbers are no longer available.", "ar": "الأرقام دي خلصت أو اتشالت.",
                    "bn": "এই নম্বরগুলো আর পাওয়া যাচ্ছে না।", "ur": "یہ نمبر اب دستیاب نہیں ہیں۔"},
}

def tr(user_id_or_lang, key, **kw):
    lang = get_lang4(user_id_or_lang)
    d = _TR.get(key, {})
    s = d.get(lang) or d.get("en") or key
    return s.format(**kw) if kw else s

# ─────────────────────────────────────────────────────────────────────────────

def create_backup(source_files, backup_dir="backups"):
    if not os.path.exists(backup_dir):
        os.makedirs(backup_dir, exist_ok=True)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    current_backup_dir = os.path.join(backup_dir, f"backup_{timestamp}")
    os.makedirs(current_backup_dir, exist_ok=True)
    
    for file in source_files:
        if file and os.path.exists(file):
            try:
                dest_path = os.path.join(current_backup_dir, os.path.basename(file))
                if os.path.isdir(file):
                    if os.path.exists(dest_path):
                        shutil.rmtree(dest_path)
                    shutil.copytree(file, dest_path)
                else:
                    shutil.copy2(file, current_backup_dir)
            except Exception as e:
                print(f"Error backing up {file}: {e}")
    
    
    zip_name = f"{current_backup_dir}.zip"
    try:
        shutil.make_archive(current_backup_dir, 'zip', current_backup_dir)
       
        shutil.rmtree(current_backup_dir)
        return zip_name
    except Exception as e:
        print(f"Error zipping backup: {e}")
        return current_backup_dir

class BackupManager:
    def create_backup(self):
        # قائمة الملفات التي سيتم حفظها في النسخة الاحتياطية
        target_files = [
            # الإعدادات الأساسية
            "ii287.json", "bendary.json", "bot_settings.json", ".env",
            # الدول
            "countriesi.json",
            # الاشتراك الإجباري
            "channelsi.json", "sub_image.json", "sub_settings.json",
            # الحسابات والمستخدمون
            "usersiy.json", "admins.ijson", "bannedi.json", "numbers_admins.json",
            # المجموعات والإحصائيات
            "groupsi.json", "otp_groupi.json", "statisticsi.json",
            # الإحالات والسحب
            "referralsi.json", "referral_settings.json",
            "withdrawal_requests.json", "withdrawal_methods.json",
            # الأرقام المحروقة والمنصات
            "burned_numbers.json", "platforms.json",
            # رسائل الترحيب والأزرار
            "welcome_messages.json", "button_links.json", "otp_buttons.json",
            "platform_welcome.json", "back_btn_settings.json",
            # الألوان
            "keyboard_colors.json",
        ]
        
        files_to_backup = []
        for f in target_files:
            if os.path.exists(f):
                files_to_backup.append(f)
        
        if os.path.exists("database"):
            files_to_backup.append("database")
            
        # تضمين كافة ملفات الأرقام الخاصة بالدول
        import glob
        number_files = glob.glob("numbers_*.txt")
        files_to_backup.extend(number_files)
            
        return create_backup(files_to_backup)
    
    def restore_backup(self, zip_path):
        try:
            import zipfile
            restore_dir = "restore_temp_dir"
            if os.path.exists(restore_dir):
                shutil.rmtree(restore_dir)
            os.makedirs(restore_dir, exist_ok=True)
            with zipfile.ZipFile(zip_path, 'r') as zf:
                zf.extractall(restore_dir)
            # انسخ كل الملفات للمجلد الحالي
            for root, dirs, files in os.walk(restore_dir):
                for fname in files:
                    src = os.path.join(root, fname)
                    rel = os.path.relpath(src, restore_dir)
                    dst = rel
                    dst_dir = os.path.dirname(dst)
                    if dst_dir:
                        os.makedirs(dst_dir, exist_ok=True)
                    try:
                        shutil.copy2(src, dst)
                    except Exception as e:
                        print(f"⚠️ خطأ في نسخ {rel}: {e}")
            shutil.rmtree(restore_dir)
            return True
        except Exception as e:
            print(f"❌ خطأ في استعادة النسخة: {e}")
            return False

backup_manager = BackupManager()

# ── Live Traffic Log ─────────────────────────────────────────────────────────
# قائمة عالمية لتخزين سجل الـ OTPs مع الدولة والوقت (آخر 500 مدخل)
LIVE_TRAFFIC_LOG = []
LIVE_TRAFFIC_LOCK = threading.Lock()

def log_live_traffic(number, country_name=None, platform=None):
    """تسجيل OTP جديد في سجل الـ Live Traffic"""
    global LIVE_TRAFFIC_LOG
    try:
        if not country_name:
            try:
                import phonenumbers
                parsed = phonenumbers.parse("+" + str(number).lstrip("+"))
                from phonenumbers import geocoder as pgeo
                country_name = pgeo.description_for_number(parsed, "en") or "Unknown"
            except Exception:
                country_name = "Unknown"
        entry = {
            "country": country_name,
            "platform": platform or "Unknown",
            "time": datetime.now()
        }
        with LIVE_TRAFFIC_LOCK:
            LIVE_TRAFFIC_LOG.append(entry)
            # نشيل اللي أقدم من ساعتين + حد أقصى 20000 علشان الذاكرة
            _cut = datetime.now() - timedelta(hours=2)
            if LIVE_TRAFFIC_LOG and LIVE_TRAFFIC_LOG[0]["time"] < _cut:
                LIVE_TRAFFIC_LOG = [e for e in LIVE_TRAFFIC_LOG if e["time"] >= _cut]
            if len(LIVE_TRAFFIC_LOG) > 20000:
                LIVE_TRAFFIC_LOG = LIVE_TRAFFIC_LOG[-20000:]
    except Exception as e:
        print(f"⚠️ log_live_traffic error: {e}")

def get_live_traffic_stats(minutes=60):
    """حساب إحصائيات الـ Live Traffic لآخر X دقائق"""
    now = datetime.now()
    cutoff = now - timedelta(minutes=minutes)
    with LIVE_TRAFFIC_LOCK:
        recent = [e for e in LIVE_TRAFFIC_LOG if e["time"] >= cutoff]
    total = len(recent)
    if total == 0:
        return total, 0, [], None, None
    country_platform = {}
    for e in recent:
        c = e.get("country") or "Unknown"
        p = e.get("platform") or "Unknown"
        if c not in country_platform:
            country_platform[c] = {}
        country_platform[c][p] = country_platform[c].get(p, 0) + 1
    country_totals = {c: sum(v.values()) for c, v in country_platform.items()}
    sorted_countries = sorted(country_totals.items(), key=lambda x: x[1], reverse=True)
    country_pcts = []
    for c, cnt in sorted_countries:
        pct = round(cnt / total * 100, 1)
        top_plt = max(country_platform[c], key=country_platform[c].get)
        country_pcts.append((c, pct, top_plt))
    top_country = sorted_countries[0][0] if sorted_countries else None
    top_platform = max(country_platform[top_country], key=country_platform[top_country].get) if top_country else "Unknown"
    return total, 100, country_pcts, top_country, top_platform

# ─────────────────────────────────────────────────────────────────────────────


import telebot
from telebot.types import (
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    ReplyKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardRemove
)

SETTINGS_FILE = "ii287.json"
SESSIONS_FILE = "bendary.json"
def get_country_flags(country_name):
    
    country_name_lower = country_name.lower()
    flags = {
        "egypt": "<tg-emoji emoji-id='5293992082212409502'>🇪🇬</tg-emoji>", "libya": "<tg-emoji emoji-id='5291858711826946840'>🇱🇾</tg-emoji>", "syria": "<tg-emoji emoji-id='5294013428199869487'>🇸🇾</tg-emoji>", "iraq": "<tg-emoji emoji-id='5294325010897327367'>🇮🇶</tg-emoji>", "saudi": "<tg-emoji emoji-id='5294163983983463099'>🇸🇦</tg-emoji>",
        "yemen": "<tg-emoji emoji-id='5294058972033076492'>🇾🇪</tg-emoji>", "jordan": "<tg-emoji emoji-id='5291988613112814801'>🇯🇴</tg-emoji>", "uae": "<tg-emoji emoji-id='5294314831824835370'>🇦🇪</tg-emoji>", "kuwait": "<tg-emoji emoji-id='5292066437920218075'>🇰🇼</tg-emoji>", "qatar": "<tg-emoji emoji-id='5292166360334357676'>🇶🇦</tg-emoji>",
        "oman": "<tg-emoji emoji-id='5291813666209946812'>🇴🇲</tg-emoji>", "bahrain": "<tg-emoji emoji-id='5294108398516720753'>🇧🇭</tg-emoji>", "lebanon": "<tg-emoji emoji-id='5294193108156699621'>🇱🇧</tg-emoji>", "palestine": "<tg-emoji emoji-id='5294289826525238172'>🇵🇸</tg-emoji>", "algeria": "<tg-emoji emoji-id='5294048127240655242'>🇩🇿</tg-emoji>",
        "morocco": "<tg-emoji emoji-id='5292108962391414885'>🇲🇦</tg-emoji>", "tunisia": "<tg-emoji emoji-id='5294484680601521871'>🇹🇳</tg-emoji>", "sudan": "<tg-emoji emoji-id='5294177148058228060'>🇸🇩</tg-emoji>", "somalia": "<tg-emoji emoji-id='5294058817414255960'>🇸🇴</tg-emoji>", "djibouti": "<tg-emoji emoji-id='5294127214768468283'>🇩🇯</tg-emoji>",
        "mauritania": "<tg-emoji emoji-id='5294429743674840973'>🇲🇷</tg-emoji>", "liber": "<tg-emoji emoji-id='5291858711826946840'>🇱🇾</tg-emoji>",
    }
    for name, flag in flags.items():
        if name in country_name_lower or name == country_name:
            return flag
    # Fallback: use pycountry to convert any country name to its flag emoji
    try:
        import pycountry
        c = pycountry.countries.get(name=country_name)
        if not c:
            results = pycountry.countries.search_fuzzy(country_name)
            c = results[0] if results else None
        if c:
            code = c.alpha_2.upper()
            if code in SPECIAL_FLAGS:
                return SPECIAL_FLAGS[code]
            return "".join(chr(0x1F1E6 + ord(ch) - ord('A')) for ch in code)
    except Exception:
        pass
    return "🌍"

DEFAULT_SETTINGS = {
    "IVASMS": {
        "name": "IVASMS",
        "accounts": [
            {
                "id": str(uuid.uuid4()),
                "username": "API",
                "password": "toji22321099@",
                "api_token": "result[0].message.chat.id"
            }
        ],
        "base_url": "https://www.ivasms.com",
        "api_url": "https://www.ivasms.com/api/v1/messages",
        "api_mode": True,
        "api_auth_mode": "bearer",
        "api_params": {"per_page": 200},
        "api_since_yesterday": True,   # امبارح + النهارده (UTC) عشان مفيش رسالة تضيع بعد نص الليل
        "api_record_format": "generic",
        "check_interval": 20,          # حد IVASMS: 10 طلبات في الدقيقة للحساب
        "_api_v2": True,
        "timeout": 20,
        "skip_initial_backlog": True,
        "enabled": True
    },
}

# 🧹 البوت شغال على لوحة IVASMS بس — أي لوحة تانية في ملف الإعدادات بتتشال أوتوماتيك
ONLY_PANELS = ("IVASMS",)

def migrate_old_settings(settings):
    migrated = False
    for _k in [k for k in list(settings.keys()) if k not in ONLY_PANELS]:
        del settings[_k]
        migrated = True
        print(f"🧹 اتشالت لوحة: {_k}")
    for _k in ONLY_PANELS:
        if _k not in settings or not isinstance(settings.get(_k), dict):
            settings[_k] = json.loads(json.dumps(DEFAULT_SETTINGS[_k]))
            migrated = True
    # 🔧 IVASMS (API v1): تحديث مرة واحدة للمفتاح الجديد والإعدادات الصح حسب توثيق IVASMS.
    #   بعد كده لو غيّرت المفتاح من لوحة الأدمن مش هيتغير تاني.
    _iv = settings.get("IVASMS")
    if isinstance(_iv, dict) and not _iv.get("_api_v2"):
        _ivd = DEFAULT_SETTINGS["IVASMS"]
        _new_tok = _ivd["accounts"][0].get("api_token", "")
        _accs = _iv.get("accounts") or []
        if _accs:
            _accs[0]["api_token"] = _new_tok
            _accs[0].pop("api_key", None)
        else:
            _iv["accounts"] = json.loads(json.dumps(_ivd["accounts"]))
        for _f in ("api_url", "api_mode", "api_auth_mode", "api_params", "api_since_yesterday", "api_record_format"):
            _iv[_f] = json.loads(json.dumps(_ivd[_f]))
        _iv.pop("api_full_url", None)
        try:
            _iv["check_interval"] = max(10, min(int(_iv.get("check_interval") or 20), 20))
        except Exception:
            _iv["check_interval"] = 20
        _iv["_api_v2"] = True
        migrated = True
        print("✅ IVASMS: اتحدث المفتاح وإعدادات الـ API")
    return settings, migrated

def load_settings():
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, 'r', encoding='utf-8') as f:
                settings = json.load(f)
            settings, migrated = migrate_old_settings(settings)
            if migrated:
                save_settings(settings)
            return settings
        except Exception as e:
            print(f"⚠️ خطأ في قراءة الإعدادات: {e}")
    return json.loads(json.dumps(DEFAULT_SETTINGS))
def save_settings(settings):
    with open(SETTINGS_FILE, 'w', encoding='utf-8') as f:
        json.dump(settings, f, indent=2, ensure_ascii=False)

def get_site_accounts(site_key):
    return SETTINGS.get(site_key, {}).get("accounts", [])

def add_account(site_key, username, password):
    if site_key not in SETTINGS:
        return False
    account = {
        "id": str(uuid.uuid4()),
        "username": username,
        "password": password
    }
    if "accounts" not in SETTINGS[site_key]:
        SETTINGS[site_key]["accounts"] = []
    SETTINGS[site_key]["accounts"].append(account)
    save_settings(SETTINGS)
    return account


# لوحات يضيفها الأدمن من داخل البوت. نستخدم مفتاحاً داخلياً قصيراً في
# callback_data بدلاً من اسم اللوحة، لأن اسم اللوحة قد يحتوي على مسافات ورموز.


def delete_account(site_key, account_id):
    global account_stop_events
    if site_key not in SETTINGS or "accounts" not in SETTINGS[site_key]:
        return False
    accounts = SETTINGS[site_key]["accounts"]
    initial_count = len(accounts)
    SETTINGS[site_key]["accounts"] = [acc for acc in accounts if acc["id"] != account_id]
    if len(SETTINGS[site_key]["accounts"]) < initial_count:
        stop_key = f"{site_key}_{account_id}"
        if stop_key in account_stop_events:
            account_stop_events[stop_key].set()
            print(f"🛑 تم إيقاف مراقبة الحساب: {stop_key}")
            del account_stop_events[stop_key]
        
        cookies_file = f"cookies_{site_key}_{account_id}.pkl"
        last_message_file = f"last_message_{site_key}_{account_id}.txt"
        sent_messages_file = f"sent_messages_{site_key}_{account_id}.json"
        
        for file_path in [cookies_file, last_message_file, sent_messages_file]:
            if os.path.exists(file_path):
                try:
                    os.remove(file_path)
                    print(f"🗑️ تم حذف ملف: {file_path}")
                except Exception as e:
                    print(f"⚠️ خطأ في حذف {file_path}: {e}")
        
        if stop_key in account_sessions:
            del account_sessions[stop_key]
        if stop_key in account_last_seen:
            del account_last_seen[stop_key]
        
        save_settings(SETTINGS)
        return True
    return False

def get_account_by_id(site_key, account_id):
    accounts = get_site_accounts(site_key)
    for acc in accounts:
        if acc["id"] == account_id or acc["id"].startswith(account_id):
            return acc
    return None

def load_sessions():
    if os.path.exists(SESSIONS_FILE):
        try:
            with open(SESSIONS_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            pass
    return {}


SETTINGS = load_settings()
SESSIONS = load_sessions()
account_sessions = {}
account_last_seen = {}
account_stop_events = {}
bot = telebot.TeleBot(BOT_TOKEN)

# ═══════════ 🔧 حل "Country not found!" وأي زرار بيانات طويلة ═══════════
# تليجرام بيقبل callback_data لحد 64 بايت بس. أسماء دول زي
# "Lao People's Democratic Republic_ab12cd" (أو أي اسم عربي) بتعدّي الحد → الزرار يبوظ.
# الحل: أي بيانات أطول من 64 بايت بتتحفظ ويتبعت بدالها كود قصير "cbx|xxxxxxxxxxxx"،
# ولما المستخدم يدوس، البيانات الأصلية بترجع وتروح لنفس الهاندلر العادي.
import hashlib as _cbx_hashlib
_CBX_FILE = "long_callbacks.json"
_CBX_LOCK = threading.Lock() if "threading" in globals() else None
try:
    with open(_CBX_FILE, "r", encoding="utf-8") as _f:
        _CBX_MAP = json.load(_f) or {}
except Exception:
    _CBX_MAP = {}

def shorten_cb(data):
    """لو البيانات أطول من 64 بايت → كود قصير محفوظ"""
    if data is None:
        return data
    s = str(data)
    if len(s.encode("utf-8")) <= 64:
        return s
    h = _cbx_hashlib.md5(s.encode("utf-8")).hexdigest()[:16]
    if _CBX_MAP.get(h) != s:
        _CBX_MAP[h] = s
        if len(_CBX_MAP) > 20000:   # منحفظش للأبد
            for _k in list(_CBX_MAP)[:5000]:
                _CBX_MAP.pop(_k, None)
        try:
            with open(_CBX_FILE, "w", encoding="utf-8") as _f:
                json.dump(_CBX_MAP, _f, ensure_ascii=False)
        except Exception as _e:
            print(f"⚠️ long callback save: {_e}")
    return f"cbx|{h}"

try:
    import telebot.types as _tbt
    _orig_ikb_to_dict = _tbt.InlineKeyboardButton.to_dict
    def _ikb_to_dict_short(self):
        d = _orig_ikb_to_dict(self)
        if isinstance(d, dict) and d.get("callback_data"):
            d["callback_data"] = shorten_cb(d["callback_data"])
        return d
    _tbt.InlineKeyboardButton.to_dict = _ikb_to_dict_short
except Exception as _e:
    print(f"⚠️ long callback patch: {_e}")

@bot.callback_query_handler(func=lambda call: str(call.data or "").startswith("cbx|"))
def _long_callback_router(call):
    orig = _CBX_MAP.get(call.data[4:])
    if not orig:
        try:
            bot.answer_callback_query(call.id, "⚠️ الزرار ده قديم، افتح القايمة تاني.", show_alert=True)
        except Exception:
            pass
        return
    call.data = orig
    bot.process_new_callback_query([call])   # يروح للهاندلر الأصلي

account_sessions = {}

COUNTRIES_FILE = "countriesi.json"
CHANNELS_FILE = "channelsi.json"
SUBSCRIPTION_IMAGE_FILE = "sub_image.json"
SUBSCRIPTION_SETTINGS_FILE = "sub_settings.json"
USERS_FILE = "usersiy.json"
ADMINS_FILE = "admins.ijson"
BANNED_FILE = "bannedi.json"
OTP_GROUP_FILE = "otp_groupi.json"
GROUPS_FILE = "groupsi.json"
STATISTICS_FILE = "statisticsi.json"
REFERRALS_FILE = "referralsi.json"
REFERRAL_SETTINGS_FILE = "referral_settings.json"
WITHDRAWAL_REQUESTS_FILE = "withdrawal_requests.json"
WITHDRAWAL_METHODS_FILE = "withdrawal_methods.json"
WELCOME_MESSAGES_FILE = "welcome_messages.json"
NUMBERS_ADMINS_FILE = "numbers_admins.json"
BURNED_NUMBERS_FILE = "burned_numbers.json"
COUNTRIES = {}
CHANNELS = []
USERS = {}
BURNED_NUMBERS = set()  # أرقام محروقة (تم طلب كود تفعيل لها من قبل)
_subscription_cache = {}
_subscription_cache_lock = threading.Lock()
SUBSCRIPTION_CACHE_TTL = 20
ADMINS = []
BANNED = []
OTP_GROUP = None
GROUPS = []
REFERRALS = {}
NUMBERS_ADMINS = []

def load_numbers_admins():
    global NUMBERS_ADMINS
    if os.path.exists(NUMBERS_ADMINS_FILE):
        try:
            with open(NUMBERS_ADMINS_FILE, "r", encoding="utf-8") as f:
                NUMBERS_ADMINS = json.load(f)
        except:
            NUMBERS_ADMINS = []
    return NUMBERS_ADMINS

def save_numbers_admins():
    with open(NUMBERS_ADMINS_FILE, "w", encoding="utf-8") as f:
        json.dump(NUMBERS_ADMINS, f, indent=2, ensure_ascii=False)

def is_numbers_admin(user_id):
    return user_id in NUMBERS_ADMINS or is_admin(user_id)

# ─── Burned Numbers (أرقام محروقة) ───────────────────────────────────────────
def load_burned_numbers():
    global BURNED_NUMBERS
    if os.path.exists(BURNED_NUMBERS_FILE):
        try:
            with open(BURNED_NUMBERS_FILE, "r", encoding="utf-8") as f:
                BURNED_NUMBERS = set(json.load(f))
        except:
            BURNED_NUMBERS = set()
    return BURNED_NUMBERS

def save_burned_numbers():
    try:
        with open(BURNED_NUMBERS_FILE, "w", encoding="utf-8") as f:
            json.dump(list(BURNED_NUMBERS), f, ensure_ascii=False)
    except Exception as e:
        print(f"⚠️ خطأ في حفظ الأرقام المحروقة: {e}")

def mark_number_burned(number: str):
    """تسجيل رقم كمحروق (تم طلب كود له من قبل)"""
    global BURNED_NUMBERS
    cleaned = number.strip().lstrip("+")
    BURNED_NUMBERS.add(cleaned)
    save_burned_numbers()

def is_number_burned(number: str) -> bool:
    """هل الرقم محروق؟"""
    cleaned = str(number).strip().lstrip("+")
    return cleaned in BURNED_NUMBERS
# ─────────────────────────────────────────────────────────────────────────────

DEFAULT_REFERRAL_SETTINGS = {
    "codes_required_for_referral": 5,
    "referral_bonus": 0.005,
    "referral_tiers": [
        {"min_referrals": 1, "bonus": 0.005},
        {"min_referrals": 11, "bonus": 0.007},
        {"min_referrals": 51, "bonus": 0.010},
        {"min_referrals": 101, "bonus": 0.015},
    ],
    "code_bonus": 0.003,
    "min_withdrawal": 0.5,
    "enabled": True
}

DEFAULT_WELCOME_MESSAGES = {
    "ar": (
        "<b><tg-emoji emoji-id='5112033864277033811'>✅</tg-emoji></b><b> ~ بوت الأرقام المؤقتة </b><b><tg-emoji emoji-id='5116309444090661129'>🏴‍☠️</tg-emoji></b>\n\n"
        "<tg-emoji emoji-id='5219711713749788252'>🏴‍☠️</tg-emoji> <b>مرحباً بك في أفضل بوت للأرقام المؤقتة! </b><b><tg-emoji emoji-id='5931344368282636710'>🔥</tg-emoji></b>\n\n"
        "• <tg-emoji emoji-id='5366201992970518798'>🛟</tg-emoji> <b>المميزات :~</b>\n"
        "  <tg-emoji emoji-id='5116093437300442328'>⚡️</tg-emoji> <b>استلام الأكواد بسرعة</b>\n"
        "  <tg-emoji emoji-id='5116599934203724812'>🧠</tg-emoji> <b>عدة دول</b>\n"
        "  <tg-emoji emoji-id='5116517977637782262'>🫣</tg-emoji> <b>أرقام خاصة</b>\n"
        "  <tg-emoji emoji-id='5123344136665039833'>♻️</tg-emoji> <b>خدمات مصنفة</b>\n"
        "  <tg-emoji emoji-id='5123248930124989216'>✅</tg-emoji> <b>سهل الاستخدام</b>\n\n"
        "• <tg-emoji emoji-id='5472111548572900003'>⌨️</tg-emoji> <b>المطور ~ </b><b>@f_o_u3</b>\n\n"
        "<b><tg-emoji emoji-id='5298877105000439431'>🥢</tg-emoji></b><b> ~ اختر الخدمة ~</b>"
    ),
    "en": (
        "<b><tg-emoji emoji-id='5112033864277033811'>✅</tg-emoji></b><b> ~ ELFAR_3ON_SMS_BOT </b><b><tg-emoji emoji-id='5116309444090661129'>🏴‍☠️</tg-emoji></b>\n\n"
        "• <tg-emoji emoji-id='5219711713749788252'>🏴‍☠️</tg-emoji> <b>Welcome To The Best OTP Bot! </b><b><tg-emoji emoji-id='5931344368282636710'>🔥</tg-emoji></b>\n\n"
        "• <tg-emoji emoji-id='5366201992970518798'>🛟</tg-emoji> <b>Features :~</b>\n"
        "  <tg-emoji emoji-id='5116093437300442328'>⚡️</tg-emoji> <b>Fast OTP Receiving</b>\n"
        "  <tg-emoji emoji-id='5116599934203724812'>🧠</tg-emoji> <b>Multiple Countries</b>\n"
        "  <tg-emoji emoji-id='5116517977637782262'>🫣</tg-emoji> <b>Private Numbers</b>\n"
        "  <tg-emoji emoji-id='5123344136665039833'>♻️</tg-emoji> <b>Categorized Services</b>\n"
        "  <tg-emoji emoji-id='5123248930124989216'>✅</tg-emoji> <b>Easy To Use</b>\n\n"
        "• <tg-emoji emoji-id='5472111548572900003'>⌨️</tg-emoji> <b>Developer ~ </b><b>@YS_9N</b>\n\n"
        "• <tg-emoji emoji-id='5298877105000439431'>🥢</tg-emoji> <b>Choose Service Category ~</b>"
    )
}

DEFAULT_BUTTON_LINKS = {
    "group_link": "https://t.me/+amGUHQ2ABNZmYjlk",
    "channel_link": "https://t.me/+MxWoKtLEuFRiMjdk",
    "developer_link": "https://t.me/f_o_u3"
}

BUTTON_LINKS_FILE = "button_links.json"
OTP_BUTTONS_FILE = "otp_buttons.json"

DEFAULT_OTP_BUTTONS = [
    {"name": "CHANNEL", "url": "https://t.me/+MxWoKtLEuFRiMjdk"},
    {"name": "PANEL", "url": "https://t.me/ELFAR_3ON_SMS_BOT"}
]

def load_otp_buttons():
    if os.path.exists(OTP_BUTTONS_FILE):
        try:
            with open(OTP_BUTTONS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            pass
    return DEFAULT_OTP_BUTTONS.copy()

def save_otp_buttons(buttons):
    with open(OTP_BUTTONS_FILE, "w", encoding="utf-8") as f:
        json.dump(buttons, f, indent=2, ensure_ascii=False)

OTP_BUTTONS = load_otp_buttons()

def format_decimal(value):
    
    if value == 0:
        return "0"
    
    formatted = f"{value:.10f}".rstrip('0').rstrip('.')
    
    if '.' in formatted:
        integer_part, decimal_part = formatted.split('.')
        if len(decimal_part) > 5:
            decimal_part = decimal_part[:5]
        return f"{integer_part}.{decimal_part}"
    return formatted

def load_button_links():
    if os.path.exists(BUTTON_LINKS_FILE):
        try:
            with open(BUTTON_LINKS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            pass
    return DEFAULT_BUTTON_LINKS.copy()

def save_button_links(links):
    with open(BUTTON_LINKS_FILE, "w", encoding="utf-8") as f:
        json.dump(links, f, indent=2, ensure_ascii=False)

BUTTON_LINKS = load_button_links()
STATISTICS = {
    "total_codes": 0,
    "codes_today": 0,
    "codes_this_week": 0,
    "codes_this_month": 0,
    "last_reset_day": None,
    "last_reset_week": None,
    "last_reset_month": None,
    "daily_history": {}
}

user_states = {}
broadcast_state = {}

TEXTS = {
    "ar": {
        "welcome": "🌐 <b>مرحباً بك في بوت الأرقام!</b>",
        "instructions": "📖 <b>دليل البوت</b>\n\n<b>📱 استلام الأكواد:</b>\n1️⃣ اضغط Take a number\n2️⃣ اختر الدولة والرقم\n3️⃣ استخدم الرقم للتسجيل\n4️⃣ الكود يصلك تلقائياً\n\n<b>💰 الأرباح:</b>\n• بونص عن كل كود\n• بونص إحالة الأصدقاء\n\n<b>💵 السحب:</b>\nفودافون كاش - USDT - Binance",
        "subscription_locked": "🔒 <b>الوصول مقفل. انضم للقنوات ثم تحقق.</b>",
        "subscription_verified": "✅ <b>تم التحقق من الاشتراك!</b>\n\n🌐 <b>مرحباً بك في بوت الأرقام!</b>",
        "subscription_not_verified": "❌ لم تنضم لجميع القنوات بعد!",
        "choose_country": "📲 𝗧𝗮𝗸𝗲 𝗮 𝗻𝘂𝗺𝗯𝗲𝗿",
        "my_account": "👤 𝗠𝘆 𝗔𝗰𝗰𝗼𝘂𝗻𝘁",
        "admin_panel": "🎛 لوحة الإدارة",
        "help": "❓ مساعدة",
        "verify_subscription": "✅ تحقق من الاشتراك",
        "banned": "🚫 أنت محظور من استخدام هذا البوت.",
        "unauthorized": "❌ غير مصرح لك!",
        "select_country": "📱 <b>اختر المنصة:</b>",
        "back": "🔙 رجوع",
        "select_number": "📞 <b>اختر رقم لـ {country}:</b>",
        "number_locked": "⚠️ هذا الرقم مستخدم حالياً من شخص آخر. اختر رقم آخر.",
        "your_number": "📞 <b>رقمك لـ {country}:</b>\n<code>+{number}</code>\n\n⏳ <b>في انتظار الكود...</b> 📱\n\n💬 سيتم إرسال الكود هنا مباشرة!",
        "change_number": "🔄 تغيير الرقم",
        "change_country": "🌍 تغيير الدولة",
        "account_info": "👤 <b>معلومات حسابك:</b>\n\n🆔 <b>معرفك:</b> <code>{user_id_value}</code>\n📅 <b>تاريخ الانضمام:</b> {join_date}\n📊 <b>الأكواد المستلمة:</b> {activations}\n🌐 <b>اللغة:</b> {language}\n\n💡 <b>حالة رقمك:</b>\n{number_status}",
        "no_number": "❌ لا يوجد رقم حالياً",
        "has_number": "✅ رقم نشط لـ {country}",
        "change_language": "🌐 تغيير اللغة",
        "language_changed": "✅ تم تغيير اللغة إلى العربية",
        "add_channel": "➕ إضافة قناة اشتراك",
        "remove_channel": "🗑 حذف قناة",
        "statistics": "📊 الإحصائيات",
        "broadcast": "📣 إذاعة",
        "add_admin": "🔧 إضافة مشرف",
        "remove_admin": "🗑 حذف مشرف",
        "ban_user": "🚫 حظر مستخدم",
        "unban_user": "✅ إلغاء حظر",
        "set_otp_group": "📱 تعيين مجموعة OTP",
        "close": "❌ إغلاق",
        "new_code": "🔔 <b>كود جديد!</b>\n\n📞 <b>الرقم:</b> <code>+{number}</code>\n💬 <b>الكود:</b> <code>{code}</code>\n\n⏰ <b>الوقت:</b> {time}",
        "no_countries_available": "❌ لا توجد دول متاحة حالياً!",
        "country_not_available": "❌ دولة غير متاحة!",
        "no_numbers_available": "❌ لا توجد أرقام متاحة!",
        "number_reserved": "❌ هذا الرقم محجوز حالياً!",
        "select_country_first": "❌ اختر المنصة أولاً!",
        "number_changed": "✅ تم تغيير الرقم!",
        "admin_panel_title": "🎛 <b>لوحة الإدارة</b>",
        "statistics_title": "📊 <b>إحصائيات البوت</b>\n\n👥 <b>إجمالي المستخدمين:</b> {users_count}\n🔢 <b>إجمالي الأكواد:</b> {total_codes}\n\n📅 <b>أكواد اليوم:</b> {codes_today}\n📆 <b>أكواد هذا الأسبوع:</b> {codes_this_week}\n📊 <b>أكواد هذا الشهر:</b> {codes_this_month}",
        "broadcast_prompt": "📣 <b>إذاعة رسالة</b>\n\nأرسل الرسالة التي تريد إذاعتها لجميع المستخدمين:",
        "broadcast_sent": "✅ <b>تم الإرسال!</b>\n\n📤 نجح: {success}\n❌ فشل: {failed}",
        "set_otp_group_prompt": "📱 <b>تعيين مجموعة OTP</b>\n\nأرسل معرف المجموعة (Group ID) التي تريد إرسال الأكواد إليها:",
        "otp_group_set": "✅ <b>تم تعيين مجموعة OTP!</b>\n\n🆔 Group ID: <code>{group_id}</code>",
        "invalid_id": "❌ معرف غير صحيح! أرسل رقم ID صحيح",
        "add_channel_id_prompt": "➕ <b>إضافة قناة اشتراك إجباري</b>\n\n⚠️ يقبل فقط القنوات (لا مجموعات)\n\nأرسل معرف أو رابط القناة:\n• @channel_name\n• https://t.me/channel_name",
        "add_channel_name_prompt": "",
        "add_channel_url_prompt": "",
        "channel_added": "✅ <b>تم إضافة القناة!</b>\n\n📢 القناة: {channel_name}\n🔗 الرابط: {channel_url}",
        "user_banned": "✅ <b>تم حظر المستخدم!</b>\n\n🆔 User ID: <code>{target_user_id}</code>",
        "user_unbanned": "✅ <b>تم إلغاء حظر المستخدم!</b>\n\n🆔 User ID: <code>{target_user_id}</code>",
        "admin_added": "✅ <b>تم إضافة المشرف!</b>\n\n🆔 User ID: <code>{target_user_id}</code>",
        "admin_removed": "✅ <b>تم حذف المشرف!</b>\n\n🆔 User ID: <code>{target_user_id}</code>",
        "channel_removed": "✅ <b>تم حذف القناة!</b>\n\n📢 القناة: {channel_name}",
        "no_channels": "⚠️ لا توجد قنوات!",
        "no_banned_users": "⚠️ لا يوجد مستخدمون محظورون!",
        "no_admins": "⚠️ لا يوجد مشرفون!",
        "owner_only": "❌ هذه الميزة للمالك فقط!",
        "ban_user_prompt": "🚫 <b>حظر مستخدم</b>\n\nأرسل معرف المستخدم (User ID) الذي تريد حظره:",
        "unban_user_prompt": "✅ <b>إلغاء حظر مستخدم</b>\n\n📋 <b>المستخدمون المحظورون:</b>\n{banned_list}\n\nأرسل معرف المستخدم لإلغاء حظره:",
        "add_moderator_prompt": "🔧 <b>إضافة مشرف</b>\n\nأرسل معرف المستخدم (User ID) الذي تريد جعله مشرفاً:",
        "remove_moderator_prompt": "🗑 <b>حذف مشرف</b>\n\n📋 <b>المشرفون الحاليون:</b>\n{admins_list}\n\nأرسل معرف المشرف لحذفه:",
        "remove_channel_prompt": "🗑 <b>حذف قناة</b>\n\n📋 <b>القنوات الحالية:</b>\n{channels_list}\n\nأرسل رقم القناة أو معرفها لحذفها:",
        "channel_not_found": "❌ قناة غير موجودة!",
        "otp_group_status": "📱 <b>مجموعة الأكواد:</b>\n{status}",
        "otp_group_set_status": "✅ مجموعة محددة: <code>{group_id}</code>",
        "otp_group_not_set": "❌ لم يتم تحديد مجموعة",
        "delete_otp_group": "🗑 حذف المجموعة",
        "otp_group_deleted": "✅ تم حذف مجموعة الأكواد!",
        "top_users": "👥 أفضل 10 مستخدمين",
        "top_users_title": "👥 <b>أفضل 10 مستخدمين</b>\n<i>حسب عدد الأكواد المستلمة</i>\n\n",
        "no_users_yet": "⚠️ لا يوجد مستخدمون بعد!",
        "user_joined": "🎉 <b>انضم مستخدم جديد!</b>\n\n👤 الاسم: {name}\n🆔 ID: <code>{user_id}</code>\n📅 الوقت: {time}",
        "edit_button_labels_ar": "<tg-emoji emoji-id='5294163983983463099'>🇸🇦</tg-emoji> تعديل الأزرار بالعربية",
        "edit_button_labels_en": "<tg-emoji emoji-id='5293993521026453119'>🇬🇧</tg-emoji> تعديل الأزرار بالإنجليزية",
        "edit_button_labels_lang": "🏷️ <b>تعديل أسماء الأزرار</b>\n\nاختر اللغة:",
        "edit_labels_ar_menu": "<tg-emoji emoji-id='5294163983983463099'>🇸🇦</tg-emoji> <b>تعديل الأزرار بالعربية</b>\n\nاختر الزر الذي تريد تعديله:",
        "edit_labels_en_menu": "<tg-emoji emoji-id='5293993521026453119'>🇬🇧</tg-emoji> <b>Edit Button Labels (English)</b>\n\nChoose the button you want to edit:",
        "edit_choose_country_ar": "تعديل \"اختر دولة\"",
        "edit_my_account_ar": "تعديل \"حسابي\"",
        "edit_help_ar": "تعديل \"𝗛𝗲𝗹𝗽❓\"",
        "edit_choose_country_en": "Edit \"Choose Country\"",
        "edit_my_account_en": "Edit \"My Account\"",
        "edit_help_en": "Edit \"Help\"",
        "send_new_label": "📝 أرسل الاسم الجديد للزر:",
        "label_updated": "✅ تم تحديث اسم الزر بنجاح!",
        "manage_otp_group": "📱 إدارة مجموعة الأكواد",
        "welcome_admin": "🌐 <b>مرحباً بك في بوت OTP!</b>\n\nاختر دولة لاستقبال رقم وانتظر الأكواد.\n\nكمشرف، يمكنك أيضاً الوصول للوحة الأدمن.",
        "choose_language": "🌍 <b>اختر اللغة / Choose Language</b>",
        "group_hello_admin": "👋 مرحباً! أنا بوت OTP.\n\n⚠️ <b>ملاحظة:</b> لا يمكن إضافة الجروبات تلقائياً.\nيجب على المشرف إضافة هذا الجروب من لوحة الأدمن.",
        "group_hello": "👋 مرحباً! أنا بوت OTP.\n\nللاستخدام، تواصل معي بشكل خاص.",
        "total_users": "👥 <b>إجمالي المستخدمين:</b>",
        "total_codes": "🔢 <b>إجمالي الأكواد:</b>",
        "codes_today": "📅 <b>أكواد اليوم:</b>",
        "codes_week": "📆 <b>أكواد هذا الأسبوع:</b>",
        "codes_month": "📊 <b>أكواد هذا الشهر:</b>",
        "users_text": "users / مستخدم",
        "developer_btn": "🆘 المطور",
        "verify_btn": "✅ تحقق",
        "select_server_title": "🖥️ <b>اختر السيرفر</b>",
        "select_server_desc": "📌 كل سيرفر يحتوي على مجموعة مختلفة من الدول والأرقام:",
        "select_server_hint": "🔻 <i>اختر السيرفر لعرض الدول المتاحة</i>",
        "select_platform_title": "📱 <b>اختر المنصة في {server}</b>",
        "select_platform_hint": "🔻 <i>اختر المنصة التي تريد استقبال أكوادها</i>",
        "no_numbers_here": "❌ <b>لا يوجد أرقام هنا</b>",
        "no_countries_title": "❌ <b>لا توجد دول متاحة</b>",
        "server_label": "🖥️ <b>السيرفر:</b>",
        "platform_label": "📱 <b>المنصة:</b>",
        "no_countries_hint": "🔻 <i>لا توجد دول متاحة لهذه المنصة في هذا السيرفر حالياً</i>",
        "available_countries_title": "🌍 <b>الدول المتاحة</b>",
        "select_country_hint": "🔻 <i>اختر الدولة التي تريد استقبال أكوادها</i>",
        "number_selected_success": "✅ <b>تم اختيار الرقم بنجاح!</b>",
        "waiting_for_code": "⏳ 𝓦𝓪𝓲𝓽𝓲𝓷𝓰 𝓯𝓸𝓻 𝓽𝓱𝓮 𝓬𝓸𝓭𝓮... 📱",
        "code_will_be_sent": "سيتم إرسال الكود لك مباشرة عند وصوله!",
        "change_number_btn": "🔄 تغيير الرقم",
        "change_country_btn": "🌍 تغيير الدولة",
        "back_to_servers": "𝗕𝗮𝗰𝗸 𝘁𝗼 𝘀𝗲𝗿𝘃𝗲𝗿𝘀",
        "error_msg": "❌ خطأ: {error}",
        "referral_success": "🎉 <b>تم تسجيلك بنجاح عبر رابط الإحالة!</b>\n\nاستمتع باستخدام البوت!"
    },
    "en": {
        "welcome": "╔════✦  𝓑𝓞𝓣𝓟  ✦════╗\n\n❖  𝗚𝗿𝗮𝗯 𝗮 𝘁𝗲𝗺𝗽𝗼𝗿𝗮𝗿𝘆 𝗻𝘂𝗺𝗯𝗲𝗿 𝗶𝗻𝘀𝘁𝗮𝗻𝘁𝗹𝘆\n❖  𝗟𝗶𝗴𝗵𝘁𝗻𝗶𝗻𝗴-𝗳𝗮𝘀𝘁 & 𝗳𝘂𝗹𝗹𝘆 𝘀𝗲𝗰𝘂𝗿𝗲\n❖  𝗪𝗼𝗿𝗸𝘀 𝗳𝗼𝗿 𝗮𝗹𝗹 𝗰𝗼𝘂𝗻𝘁𝗿𝗶𝗲𝘀\n\n•  𝗦𝗲𝗹𝗲𝗰𝘁 𝘆𝗼𝘂𝗿 𝗰𝗼𝘂𝗻𝘁𝗿𝘆\n•  𝗚𝗲𝘁 𝘆𝗼𝘂𝗿 𝗻𝘂𝗺𝗯𝗲𝗿 𝗶𝗺𝗺𝗲𝗱𝗶𝗮𝘁𝗲𝗹𝘆\n\n╚════✦  𝓑𝓞𝓣𝓟  ✦════╝",
        "instructions": "📖 <b>Bot Guide</b>\n\n<b>📱 Receiving Codes:</b>\n1️⃣ Click Take a number\n2️⃣ Choose country and number\n3️⃣ Use number to register\n4️⃣ Code arrives automatically\n\n<b>💰 Earnings:</b>\n• Bonus for each code\n• Referral bonus for friends\n\n<b>💵 Withdrawal:</b>\nVodafone Cash - USDT - Binance",
        "subscription_locked": "🔒 <b>Access locked. Join channels then verify.</b>",
        "subscription_verified": "✅ <b>Subscription verified!</b>\n\n🌐 <b>Welcome to Numbers Bot!</b>",
        "subscription_not_verified": "❌ You haven't joined all channels yet!",
        "choose_country": "📲 𝗧𝗮𝗸𝗲 𝗮 𝗻𝘂𝗺𝗯𝗲𝗿",
        "my_account": "👤 𝗠𝘆 𝗔𝗰𝗰𝗼𝘂𝗻𝘁",
        "admin_panel": "🎛 Admin Panel",
        "help": "❓ Help",
        "verify_subscription": "✅ Verify Subscription",
        "banned": "🚫 You are banned from using this bot.",
        "unauthorized": "❌ Unauthorized!",
        "select_country": "🌍 <b>Select Country:</b>",
        "back": "🔙 Back",
        "select_number": "📞 <b>Select a number for {country}:</b>",
        "number_locked": "⚠️ This number is currently used by someone else. Choose another number.",
        "your_number": "📞 <b>Your number for {country}:</b>\n<code>+{number}</code>\n\n⏳ <b>Waiting for code...</b> 📱\n\n💬 Code will be sent here directly!",
        "change_number": " Change Number",
        "change_country": " Change Country",
        "account_info": "👤 <b>Your Account Info:</b>\n\n🆔 <b>ID:</b> <code>{user_id_value}</code>\n📅 <b>Join Date:</b> {join_date}\n📊 <b>Codes Received:</b> {activations}\n🌐 <b>Language:</b> {language}\n\n💡 <b>Number Status:</b>\n{number_status}",
        "no_number": "❌ No number currently",
        "has_number": "✅ Active number for {country}",
        "change_language": "🌐 Change Language",
        "language_changed": "✅ Language changed to English",
        "add_channel": "➕ Add Channel",
        "remove_channel": "🗑 Remove Channel",
        "statistics": "📊 Statistics",
        "broadcast": "📣 Broadcast",
        "add_admin": "🔧 Add Admin",
        "remove_admin": "🗑 Remove Admin",
        "ban_user": "🚫 Ban User",
        "unban_user": "✅ Unban User",
        "set_otp_group": "📱 Set OTP Group",
        "close": "❌ Close",
        "new_code": "🔔 <b>New Code!</b>\n\n📞 <b>Number:</b> <code>+{number}</code>\n💬 <b>Code:</b> <code>{code}</code>\n\n⏰ <b>Time:</b> {time}",
        "no_countries_available": "❌ No countries available!",
        "country_not_available": "❌ Country not available!",
        "no_numbers_available": "❌ No numbers available!",
        "number_reserved": "❌ This number is reserved!",
        "select_country_first": "❌ Select a country first!",
        "number_changed": "✅ Number changed!",
        "admin_panel_title": "🎛 <b>Admin Panel</b>",
        "statistics_title": "📊 <b>Bot Statistics</b>\n\n👥 <b>Total Users:</b> {users_count}\n🔢 <b>Total Codes:</b> {total_codes}\n\n📅 <b>Today's Codes:</b> {codes_today}\n📆 <b>This Week's Codes:</b> {codes_this_week}\n📊 <b>This Month's Codes:</b> {codes_this_month}",
        "broadcast_prompt": "📣 <b>Broadcast Message</b>\n\nSend the message you want to broadcast to all users:",
        "broadcast_sent": "✅ <b>Sent!</b>\n\n📤 Success: {success}\n❌ Failed: {failed}",
        "set_otp_group_prompt": "📱 <b>Set OTP Group</b>\n\nSend the Group ID where you want to receive OTP codes:",
        "otp_group_set": "✅ <b>OTP Group set!</b>\n\n🆔 Group ID: <code>{group_id}</code>",
        "invalid_id": "❌ Invalid ID! Send a valid ID number",
        "add_channel_id_prompt": "➕ <b>Add Subscription Channel</b>\n\nSend the channel ID (example: @channelname or -100...):",
        "add_channel_name_prompt": "✅ <b>Channel ID saved!</b>\n\nNow send the channel name:",
        "add_channel_url_prompt": "✅ <b>Channel name saved!</b>\n\nNow send the channel link (https://t.me/...):",
        "channel_added": "✅ <b>Channel added!</b>\n\n📢 Channel: {channel_name}\n🔗 Link: {channel_url}",
        "user_banned": "✅ <b>User banned!</b>\n\n🆔 User ID: <code>{target_user_id}</code>",
        "user_unbanned": "✅ <b>User unbanned!</b>\n\n🆔 User ID: <code>{target_user_id}</code>",
        "admin_added": "✅ <b>Admin added!</b>\n\n🆔 User ID: <code>{target_user_id}</code>",
        "admin_removed": "✅ <b>Admin removed!</b>\n\n🆔 User ID: <code>{target_user_id}</code>",
        "channel_removed": "✅ <b>Channel removed!</b>\n\n📢 Channel: {channel_name}",
        "no_channels": "⚠️ No channels!",
        "no_banned_users": "⚠️ No banned users!",
        "no_admins": "⚠️ No admins!",
        "owner_only": "❌ This feature is for owner only!",
        "ban_user_prompt": "🚫 <b>Ban User</b>\n\nSend the User ID you want to ban:",
        "unban_user_prompt": "✅ <b>Unban User</b>\n\n📋 <b>Banned Users:</b>\n{banned_list}\n\nSend the User ID to unban:",
        "add_moderator_prompt": "🔧 <b>Add Admin</b>\n\nSend the User ID you want to make admin:",
        "remove_moderator_prompt": "🗑 <b>Remove Admin</b>\n\n📋 <b>Current Admins:</b>\n{admins_list}\n\nSend the admin ID to remove:",
        "remove_channel_prompt": "🗑 <b>Remove Channel</b>\n\n📋 <b>Current Channels:</b>\n{channels_list}\n\nSend the channel number or ID to remove it:",
        "channel_not_found": "❌ Channel not found!",
        "otp_group_status": "📱 <b>OTP Group:</b>\n{status}",
        "otp_group_set_status": "✅ Group set: <code>{group_id}</code>",
        "otp_group_not_set": "❌ No group set",
        "delete_otp_group": "🗑 Delete Group",
        "otp_group_deleted": "✅ OTP group deleted!",
        "top_users": "👥 Top 10 Users",
        "top_users_title": "👥 <b>Top 10 Users</b>\n<i>By codes received</i>\n\n",
        "no_users_yet": "⚠️ No users yet!",
        "user_joined": "🎉 <b>New User Joined!</b>\n\n👤 Name: {name}\n🆔 ID: <code>{user_id}</code>\n📅 Time: {time}",
        "edit_button_labels_ar": "<tg-emoji emoji-id='5294163983983463099'>🇸🇦</tg-emoji> Edit Arabic Buttons",
        "edit_button_labels_en": "<tg-emoji emoji-id='5293993521026453119'>🇬🇧</tg-emoji> Edit English Buttons",
        "edit_button_labels_lang": "🏷️ <b>Edit Button Labels</b>\n\nChoose language:",
        "edit_labels_ar_menu": "<tg-emoji emoji-id='5294163983983463099'>🇸🇦</tg-emoji> <b>تعديل الأزرار بالعربية</b>\n\nاختر الزر الذي تريد تعديله:",
        "edit_labels_en_menu": "<tg-emoji emoji-id='5293993521026453119'>🇬🇧</tg-emoji> <b>Edit Button Labels (English)</b>\n\nChoose the button you want to edit:",
        "edit_choose_country_ar": "تعديل \"اختر دولة\"",
        "edit_my_account_ar": "تعديل \"حسابي\"",
        "edit_help_ar": "تعديل \"𝗛𝗲𝗹𝗽❓\"",
        "edit_choose_country_en": "Edit \"Choose Country\"",
        "edit_my_account_en": "Edit \"My Account\"",
        "edit_help_en": "Edit \"Help\"",
        "send_new_label": "📝 Send the new button name:",
        "label_updated": "✅ Button label updated successfully!",
        "manage_otp_group": "📱 Manage OTP Group",
        "welcome_admin": "🌐 <b>Welcome to OTP Bot!</b>\n\nChoose a country to receive a number and wait for OTP.\n\nAs an admin, you can also access the Admin Panel.",
        "choose_language": "🌍 <b>اختر اللغة / Choose Language</b>",
        "group_hello_admin": "👋 Hello! I'm the OTP Bot.\n\n⚠️ <b>Note:</b> Groups cannot be added automatically.\nThe admin must add this group from the admin panel.",
        "group_hello": "👋 Hello! I'm the OTP Bot.\n\nTo use me, contact me privately.",
        "total_users": "👥 <b>Total Users:</b>",
        "total_codes": "🔢 <b>Total Codes:</b>",
        "codes_today": "📅 <b>Codes Today:</b>",
        "codes_week": "📆 <b>Codes This Week:</b>",
        "codes_month": "📊 <b>Codes This Month:</b>",
        "users_text": "users",
        "developer_btn": "🆘 Developer",
        "verify_btn": "✅ Verify",
        "select_server_title": "🖥️ <b>Select Server</b>",
        "select_server_desc": "📌 Each server contains a different set of countries and numbers:",
        "select_server_hint": "🔻 <i>Select a server to view available countries</i>",
        "select_platform_title": "📱 <b>Select Platform in {server}</b>",
        "select_platform_hint": "🔻 <i>Select the platform you want to receive codes for</i>",
        "no_numbers_here": "❌ <b>No numbers available here</b>",
        "no_countries_title": "❌ <b>No countries available</b>",
        "server_label": "🖥️ <b>Server:</b>",
        "platform_label": "📱 <b>Platform:</b>",
        "no_countries_hint": "🔻 <i>No countries available for this platform in this server currently</i>",
        "available_countries_title": "🌍 <b>Available Countries</b>",
        "select_country_hint": "🔻 <i>Select the country you want to receive codes for</i>",
        "number_selected_success": "✅ <b>Number selected successfully!</b>",
        "waiting_for_code": "⏳ 𝓦𝓪𝓲𝓽𝓲𝓷𝓰 𝓯𝓸𝓻 𝓽𝓱𝓮 𝓬𝓸𝓭𝓮... 📱",
        "code_will_be_sent": "The code will be sent to you directly when it arrives!",
        "change_number_btn": " Change Number",
        "change_country_btn": " Change Country",
        "back_to_servers": "𝗕𝗮𝗰𝗸 𝘁𝗼 𝘀𝗲𝗿𝘃𝗲𝗿𝘀",
        "sticker_duration_error": "❌ Duration must be between 0.1 and 30 seconds!",
        "sticker_duration_set": "✅ <b>Sticker display duration set!</b>\n\n⏱ New duration: {duration} seconds",
        "invalid_number": "❌ Please send a valid number!\n\nExample: 0.5 or 1 or 2.5",
        "error_msg": "❌ Error: {error}",
        "referral_success": "🎉 <b>You've registered successfully via referral link!</b>\n\nEnjoy using the bot!"
    }
}

def get_user_language(user_id):
    lang = USERS.get(str(user_id), {}).get("language", "en")
    if not lang or lang not in ("en", "ar"):
        return "en"
    return lang


def t(user_id, key):
    lang = get_user_language(user_id)
    # For ru/bn/es/hi/ur/id use en as base since we don't have full translations
    if lang in ("ru", "bn", "es", "hi", "ur", "id"):
        return TEXTS.get("en", TEXTS["ar"]).get(key, key)
    return TEXTS.get(lang, TEXTS["en"]).get(key, key)


def test_site_login(chat_id, site_key, account_id=None):
    """اختبار لوحة IVASMS: API مش محتاج تسجيل دخول، بنتأكد إن الـ Token موجود"""
    if site_key not in SETTINGS:
        bot.send_message(chat_id, "❌ اللوحة غير موجودة!", parse_mode="HTML")
        return
    site_name = SETTINGS[site_key]["name"]
    accounts = get_site_accounts(site_key)
    account = get_account_by_id(site_key, account_id) if account_id else (accounts[0] if accounts else None)
    if not account:
        bot.send_message(chat_id, "❌ الحساب غير موجود!", parse_mode="HTML")
        return
    site_config = SETTINGS[site_key]
    token_env = site_config.get("api_token_env")
    token = (
        os.environ.get(token_env, "").strip() if token_env else ""
    ) or (account.get("api_token") or site_config.get("api_token") or "").strip()
    if token or (site_config.get("api_full_url") and site_config.get("api_url")):
        bot.send_message(
            chat_id,
            f"✅ <b>API جاهز - {site_name}</b>\n\n"
            f"👤 الحساب: <code>{account.get('username', 'API')}</code>\n"
            f"🌐 لا يحتاج تسجيل دخول أو Captcha",
            parse_mode="HTML",
        )
    else:
        bot.send_message(chat_id, f"❌ <b>Token غير موجود - {site_name}</b>", parse_mode="HTML")


def test_site_fetch(chat_id, site_key, account_id=None):
    """اختبار جلب آخر رسالة من IVASMS API"""
    if site_key not in SETTINGS:
        bot.send_message(chat_id, "❌ اللوحة غير موجودة!", parse_mode="HTML")
        return
    site_name = SETTINGS[site_key]["name"]
    accounts = get_site_accounts(site_key)
    account = get_account_by_id(site_key, account_id) if account_id else (accounts[0] if accounts else None)
    if not account:
        bot.send_message(chat_id, "❌ الحساب غير موجود!", parse_mode="HTML")
        return
    try:
        records = fetch_api_records(site_key, account)
        if not records:
            bot.send_message(
                chat_id,
                f"⚠️ <b>لا توجد رسائل - {site_name}</b>\n\n"
                f"👤 الحساب: <code>{account.get('username', 'API')}</code>",
                parse_mode="HTML",
            )
            return
        date_text, number, sms = _api_record_to_message(records[0], site_key)
        if not sms:
            bot.send_message(chat_id, f"⚠️ <b>تم الاتصال بـAPI لكن السجل بلا رسالة - {site_name}</b>",
                             parse_mode="HTML")
            return
        otp_value, decoded_text = extract_from_message(sms)
        bot.send_message(
            chat_id,
            f"✅ <b>نجح جلب الكود - {site_name} (API)</b>\n\n"
            f"👤 الحساب: <code>{account.get('username', 'API')}</code>\n"
            f"📱 الرقم: <code>{number or 'N/A'}</code>\n"
            f"📝 الرسالة: {html.escape((decoded_text or sms)[:100])}...\n"
            f"⏰ الوقت: {date_text or 'N/A'}",
            parse_mode="HTML",
        )
    except Exception as exc:
        bot.send_message(chat_id, f"❌ <b>خطأ في اختبار API - {site_name}</b>\n\n⚠️ {html.escape(str(exc)[:160])}",
                         parse_mode="HTML")


def normalize_otp_from_text(text):
    if not text: 
        return None
    
    candidates = []
    
    telegram_pattern = r'(?:telegram|تيليجرام|تلجرام)\s*(?:code|كود)?\s*[:\s]*(\d{4,6})'
    match = re.search(telegram_pattern, text, re.IGNORECASE)
    if match:
        digits = match.group(1)
        candidates.append({
            'otp': digits,
            'position': match.start(),
            'confidence': 100
        })
    
    instagram_pattern = r'(\d{3})\s+(\d{3})\s+is\s+your\s+Instagram\s+code'
    match = re.search(instagram_pattern, text, re.IGNORECASE)
    if match:
        digits = match.group(1) + match.group(2)
        candidates.append({
            'otp': f"{digits[:3]} {digits[3:]}",
            'position': match.start(),
            'confidence': 99
        })
    
    code_keyword_pattern = r'(?:code|كود|رمز|verification|تحقق)[:\s]*(\d{4,8})'
    for match in re.finditer(code_keyword_pattern, text, re.IGNORECASE):
        digits = match.group(1)
        if 4 <= len(digits) <= 8:
            candidates.append({
                'otp': digits,
                'position': match.start(),
                'confidence': 95
            })
    
    spaced_triple_pattern = r'(\d{3})\s+(\d{3})'
    for match in re.finditer(spaced_triple_pattern, text):
        digits = match.group(1) + match.group(2)
        if len(digits) == 6:
            candidates.append({
                'otp': f"{digits[:3]} {digits[3:]}",
                'position': match.start(),
                'confidence': 90
            })
    
    high_confidence_pattern = r'(\d)\s+(\d)\s+(\d)\s*-\s*(\d)\s+(\d)\s+(\d)'
    for match in re.finditer(high_confidence_pattern, text):
        digits = re.sub(r'\D', '', match.group(0))
        if len(digits) == 6:
            candidates.append({
                'otp': f"{digits[:3]} {digits[3:]}",
                'position': match.start(),
                'confidence': 85
            })
    
    spaced_digits_pattern = r'(\d)\s+(\d)\s+(\d)\s+(\d)\s+(\d)\s+(\d)'
    for match in re.finditer(spaced_digits_pattern, text):
        digits = re.sub(r'\D', '', match.group(0))
        if len(digits) == 6:
            candidates.append({
                'otp': f"{digits[:3]} {digits[3:]}",
                'position': match.start(),
                'confidence': 80
            })
    
    hyphen_pattern = r'(\d{3})\s*-\s*(\d{3})'
    for match in re.finditer(hyphen_pattern, text):
        digits = re.sub(r'\D', '', match.group(0))
        if len(digits) == 6:
            candidates.append({
                'otp': f"{digits[:3]}-{digits[3:]}",
                'position': match.start(),
                'confidence': 98
            })
    
    
    rtl_whatsapp_pattern = r'[\u200e\u200f\u202a-\u202e]?(\d{3})\s*-\s*(\d{3})'
    for match in re.finditer(rtl_whatsapp_pattern, text):
        digits = match.group(1) + match.group(2)
        if len(digits) == 6:
            candidates.append({
                'otp': f"{match.group(1)}-{match.group(2)}",
                'position': match.start(),
                'confidence': 110
            })

    six_digits_pattern = r'\b\d{6}\b'
    for match in re.finditer(six_digits_pattern, text):
        digits = match.group(0)
        candidates.append({
            'otp': f"{digits[:3]} {digits[3:]}",
            'position': match.start(),
            'confidence': 70
        })
    
    five_digits_pattern = r'\b\d{5}\b'
    for match in re.finditer(five_digits_pattern, text):
        digits = match.group(0)
        candidates.append({
            'otp': digits,
            'position': match.start(),
            'confidence': 65
        })
    
    four_digits_pattern = r'\b\d{4}\b'
    for match in re.finditer(four_digits_pattern, text):
        digits = match.group(0)
        candidates.append({
            'otp': digits,
            'position': match.start(),
            'confidence': 60
        })
    
    if candidates:
        candidates.sort(key=lambda x: (-x['confidence'], x['position']))
        return candidates[0]['otp']
    
    all_digits = re.findall(r'\d+', text)
    for digit_group in reversed(all_digits):
        if len(digit_group) >= 4:
            return digit_group
    
    return None

def extract_from_message(raw_text):
    if not raw_text: 
        return None, None
    
    decoded_text = try_decode(raw_text)
    text = html.unescape(decoded_text)
    otp = normalize_otp_from_text(text)
    
    return otp, text

API_SITE_KEYS = {"IVASMS"}

def _api_records_from_response(payload):
    """Extract message records from the API response shapes used by the panels."""
    if isinstance(payload, list):
        return payload
    if not isinstance(payload, dict):
        return []
    for key in ("records", "items", "data", "messages", "inbox", "codes", "rows", "aaData"):
        value = payload.get(key)
        if isinstance(value, list):
            return value
    # Some endpoints return one record directly instead of a list.
    if any(key in payload for key in (
        "message", "content", "sms", "sms_text", "smsContent", "text",
        "number", "num", "phone_number", "phoneNumber",
    )):
        return [payload]
    return []

def _repair_api_text_encoding(value):
    """Repair the UTF-16-as-UTF-8 text returned by some SMS APIs when possible."""
    text = "" if value is None else str(value)
    if not text:
        return text
    suspicious = text.count("�") or sum(ord(char) > 0x3000 for char in text) >= max(2, len(text) // 8)
    if suspicious:
        try:
            repaired = text.encode("utf-16-be", errors="ignore").decode("utf-8", errors="ignore")
            if sum(char.isdigit() for char in repaired) >= sum(char.isdigit() for char in text):
                return repaired
        except (UnicodeError, ValueError):
            pass
    return text

def _api_record_to_message(record, site_key=None):
    """Normalize dict/list records from the IVASMS API."""
    if isinstance(record, dict):
        date_value = next(
            (record.get(key) for key in (
                "time", "dt", "date", "datetime", "created_at", "createdAt",
                "received_at", "receivedAt",
            ) if record.get(key) is not None),
            ""
        )
        number_value = next(
            (record.get(key) for key in (
                "number", "num", "phone", "phone_number", "phoneNumber",
                "mobile", "msisdn", "cli", "from",
            ) if record.get(key) is not None),
            ""
        )
        sms_value = next(
            (record.get(key) for key in (
                "content", "message", "sms", "sms_text", "sms_content",
                "smsContent", "messageText", "msg", "body", "text",
            ) if record.get(key) is not None),
            ""
        )
    elif isinstance(record, (list, tuple)):
        date_value = record[0] if len(record) > 0 else ""
        number_value = record[2] if len(record) > 2 else (record[1] if len(record) > 1 else "")
        sms_value = record[5] if len(record) > 5 else (record[-1] if record else "")
    else:
        return "", "", ""

    date_text = clean_html_site2(str(date_value) if date_value is not None else "")
    number_text = clean_number(str(number_value) if number_value is not None else "")
    sms_text = clean_html_site2(_repair_api_text_encoding(try_decode_site2(sms_value))) if sms_value is not None else ""
    return date_text, number_text, sms_text

def fetch_api_records(site_key, account):
    """Fetch one page of records using the provider token without logging it."""
    config = SETTINGS.get(site_key, {})
    api_url = config.get("api_url", "").strip()
    full_url_mode = bool(config.get("api_full_url"))
    token = (account or {}).get("api_token", "").strip() or config.get("api_token", "").strip()
    token_env = config.get("api_token_env")
    if token_env:
        token = os.environ.get(token_env, "").strip() or token
    if not api_url or (not token and not full_url_mode):
        print(f"[{config.get('name', site_key)}] ❌ API URL أو Token غير موجود")
        return []

    try:
        query_params = dict(config.get("api_params") or {})
        if not full_url_mode and config.get("api_auth_mode") != "x-api-key":
            # Providers may require api_key, api_token, or token; respect the site setting.
            token_param = str(config.get("api_token_param") or "token").strip() or "token"
            query_params[token_param] = token
        api_headers = {
            "Accept": "application/json",
            "User-Agent": "BOTFOX/1.0",
            "Authorization": f"Bearer {token}",
            "X-API-Key": token,
        }
        if full_url_mode:
            response = requests.get(
                api_url,
                headers={"Accept": "application/json", "User-Agent": "BOTFOX/1.0"},
                timeout=config.get("timeout", 30),
                verify=config.get("verify_ssl", True),
            )
        elif config.get("api_auth_mode") == "bearer":
            # لا نضع مفاتيح Bearer في query string أو في سجلات URL.
            _cool = getattr(fetch_api_records, "_cooldown", {})
            _wait = _cool.get(site_key, 0) - time.time()
            if _wait > 0:   # لسه في فترة انتظار بعد 429
                return []
            _bp = {k: v for k, v in (config.get("api_params") or {}).items()}
            if config.get("api_since_yesterday"):
                _bp["start_date"] = (datetime.utcnow() - timedelta(days=1)).strftime("%Y-%m-%d")
            response = requests.get(
                api_url,
                params=_bp or None,
                headers={
                    "Accept": "application/json",
                    "User-Agent": "BOTFOX/1.0",
                    "Authorization": f"Bearer {token}",
                },
                timeout=config.get("timeout", 30),
                verify=config.get("verify_ssl", True),
            )
            if response.status_code == 429:   # حد الطلبات: استنى المدة اللي اللوحة قالتها
                try:
                    _ra = int(response.headers.get("Retry-After") or
                              ((response.json().get("error") or {}).get("retry_after")) or 60)
                except Exception:
                    _ra = 60
                _cool[site_key] = time.time() + max(5, _ra)
                fetch_api_records._cooldown = _cool
                print(f"[{config.get('name', site_key)}] ⏳ حد الطلبات (429) — هستنى {_ra} ثانية")
                return []
        elif config.get("api_auth_mode") == "x-api-key":
            response = requests.get(
                api_url,
                params=query_params or None,
                headers={
                    "Accept": "application/json",
                    "User-Agent": "BOTFOX/1.0",
                    "X-API-Key": token,
                },
                timeout=config.get("timeout", 30),
                verify=config.get("verify_ssl", True),
            )
        else:
            response = requests.get(
                api_url,
                params=query_params,
                headers=api_headers,
                timeout=config.get("timeout", 30),
                verify=config.get("verify_ssl", True),
            )
        # بعض اللوحات تقبل الـ token في Authorization فقط، وبعضها في query.
        # نجرب الشكل الثاني فقط عند رفض المصادقة حتى لا نضاعف الطلبات العادية.
        if response.status_code in (401, 403) and config.get("api_auth_mode") != "bearer":
            response = requests.get(
                api_url,
                params=config.get("api_params") or None,
                headers={k: v for k, v in api_headers.items() if k != "Authorization"},
                timeout=config.get("timeout", 30),
                verify=config.get("verify_ssl", True),
            )
        if response.status_code != 200:
            _code = ""
            try:   # IVASMS بترجع {"error": {"code": "...", "message": "..."}}
                _err = (response.json() or {}).get("error") or {}
                _code = f" {_err.get('code', '')}: {_err.get('message', '')}" if isinstance(_err, dict) else ""
            except Exception:
                pass
            _hint = {401: " (المفتاح غلط أو اتمسح أو اتعمل له Regenerate)",
                     403: " (الـ API مش متفعل للحساب)"}.get(response.status_code, "")
            print(f"[{config.get('name', site_key)}] ⚠️ API HTTP {response.status_code}{_code[:160]}{_hint}")
            return []
        try:
            payload = response.json()
        except ValueError:
            print(f"[{config.get('name', site_key)}] ⚠️ استجابة API ليست JSON")
            return []
        records = _api_records_from_response(payload)
        if isinstance(payload, dict) and payload.get("status") == "error" and not records:
            print(f"[{config.get('name', site_key)}] 📭 لا توجد سجلات")
        return records
    except requests.RequestException as exc:
        print(f"[{config.get('name', site_key)}] ❌ خطأ اتصال API: {type(exc).__name__}")
        return []

def sms_loop_for_api_account(site_key, account):
    """Common polling loop for token-based providers."""
    site_name = SETTINGS[site_key]["name"]
    username = account.get("username", "API")
    account_id = account.get("id", str(uuid.uuid4()))
    stop_key = f"{site_key}_{account_id}"
    account_stop_events[stop_key] = Event()
    stop_event = account_stop_events[stop_key]
    check_interval = SETTINGS[site_key].get("check_interval", 5)
    sent_file = f"sent_messages_{site_key}_{account_id}.json"
    sent_messages = set()

    try:
        if os.path.exists(sent_file):
            with open(sent_file, "r", encoding="utf-8") as file:
                sent_messages = set(json.load(file))
    except Exception:
        sent_messages = set()

    initial_sync_done = bool(sent_messages) or not SETTINGS[site_key].get("skip_initial_backlog", False)

    def save_sent_messages():
        try:
            with open(sent_file, "w", encoding="utf-8") as file:
                json.dump(list(sent_messages)[-5000:], file, ensure_ascii=False)
        except Exception as exc:
            print(f"[{site_name}] ⚠️ تعذر حفظ حالة الرسائل: {type(exc).__name__}")

    print_monitoring_box(site_name, username, "🌐", "بدء المراقبة عبر API...")
    while not stop_event.is_set():
        try:
            records = fetch_api_records(site_key, account)
            new_count = 0
            if not initial_sync_done:
                # لا نرسل سجل الرسائل الموجود قبل إضافة اللوحة؛ نبدأ من الرسائل القادمة.
                for record in records:
                    date_text, number, sms = _api_record_to_message(record, site_key)
                    if sms:
                        sent_messages.add(f"{date_text}|{number}|{sms}")
                save_sent_messages()
                initial_sync_done = True
                print(f"[{site_name}] ✅ تمت مزامنة السجل الحالي بدون إرساله")
                records = []
            # بعض اللوحات تعيد الأحدث أولاً؛ نعالج الأقدم أولاً لتفادي فقدان رسالة
            # عند وصول عدة رسائل بين دورتين.
            for record in reversed(records):
                date_text, number, sms = _api_record_to_message(record, site_key)
                if not sms:
                    continue
                message_key = f"{date_text}|{number}|{sms}"
                if message_key in sent_messages:
                    continue
                try:
                    otp_value, sms_text = extract_from_message(sms)
                    # IVASMS بتبعت اسم الخدمة في «source» (WhatsApp / Google ...) → نستخدمه في التعرف
                    _src = str(record.get("source") or "").strip() if isinstance(record, dict) else ""
                    service_name = f"[{detect_service(f'{_src} {sms_text or sms}'.strip())}]"
                    formatted = format_otp_message_v2(number, sms_text or sms, service_name, otp_value)
                    send_otp_to_user(
                        clean_number(number), formatted, number, None,
                        otp_value, sms_text or sms, service_name,
                    )
                    # لا نضع الرسالة في سجل المرسل إلا بعد انتهاء محاولة الإرسال.
                    sent_messages.add(message_key)
                    new_count += 1
                except Exception as record_error:
                    print(f"[{site_name}] ⚠️ تعذر إرسال رسالة واحدة وسيتم إعادة المحاولة: {type(record_error).__name__}")
                    continue

            if new_count:
                save_sent_messages()
                print(f"[{site_name}] ({username}) 📨 تم إرسال {new_count} رسالة جديدة")
            else:
                print_monitoring_box(site_name, username, "📭", "لا توجد أكواد جديدة")
        except Exception as exc:
            if not stop_event.is_set():
                print_monitoring_box(site_name, username, "❌", f"خطأ: {str(exc)[:60]}")
        if stop_event.wait(check_interval):
            break

    print(f"[{site_name}] ({username}) 🛑 تم إيقاف المراقبة")


def clean_number(num_str: str) -> str:
    if num_str is None:
        return ""
    if isinstance(num_str, (int, float)):
        return str(int(num_str))
    return re.sub(r'\D', '', str(num_str))


def try_decode_site2(raw):
    if raw is None:
        return ""
    
    if isinstance(raw, str):
        cleaned = raw.replace('\x00', '').strip()
        if cleaned:
            return cleaned
        return ""
    
    if isinstance(raw, bytes):
        b = raw
    else:
        text_str = str(raw)
        cleaned = text_str.replace('\x00', '').strip()
        if cleaned:
            return cleaned
        return ""
    
    for enc in ("utf-8", "cp1256", "windows-1256", "iso-8859-6", "utf-16-be", "utf-16-le", "latin-1"):
        try:
            s = b.decode(enc, errors='ignore')
            cleaned = s.replace('\x00', '').strip()
            if cleaned:
                return cleaned
        except:
            continue
    
    return b.decode('utf-8', errors='replace').replace('\x00', '').strip()

def clean_html_site2(text):
    if text is None or text == "":
        return ""
    try:
        text = str(text) if not isinstance(text, str) else text
        text = re.sub(r'<[^>]+>', '', text)
        text = html.unescape(text)
        text = text.replace('\x00', '').strip()
        return text
    except Exception as e:
        print(f"[Site2] ⚠️ خطأ في clean_html: {e} - القيمة: {repr(text)}")
        try:
            return str(text) if text else ""
        except:
            return ""


def load_data():
    global COUNTRIES, CHANNELS, USERS, ADMINS, BANNED, OTP_GROUP, GROUPS, REFERRALS, NUMBERS_ADMINS, SETTINGS, SESSIONS

    if os.path.exists(COUNTRIES_FILE):
        with open(COUNTRIES_FILE, "r", encoding="utf-8") as f:
            COUNTRIES = json.load(f)

    if os.path.exists(CHANNELS_FILE):
        with open(CHANNELS_FILE, "r", encoding="utf-8") as f:
            CHANNELS = json.load(f)

    if os.path.exists(USERS_FILE):
        with open(USERS_FILE, "r", encoding="utf-8") as f:
            USERS = json.load(f)

    if os.path.exists(ADMINS_FILE):
        with open(ADMINS_FILE, "r", encoding="utf-8") as f:
            ADMINS = json.load(f)

    # تحديث الإعدادات والحسابات من الملفات المستعادة
    SETTINGS = load_settings()
    SESSIONS = load_sessions()

    if MAIN_ADMIN_ID != 0 and MAIN_ADMIN_ID not in ADMINS:
        ADMINS.append(MAIN_ADMIN_ID)
        save_admins()

    if os.path.exists(BANNED_FILE):
        with open(BANNED_FILE, "r", encoding="utf-8") as f:
            BANNED = json.load(f)

    if os.path.exists(OTP_GROUP_FILE):
        with open(OTP_GROUP_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            OTP_GROUP = data.get("group_id")

    if os.path.exists(GROUPS_FILE):
        with open(GROUPS_FILE, "r", encoding="utf-8") as f:
            GROUPS = json.load(f)
    
    if os.path.exists(REFERRALS_FILE):
        with open(REFERRALS_FILE, "r", encoding="utf-8") as f:
            REFERRALS = json.load(f)
    
    load_numbers_admins()
    load_burned_numbers()
    load_statistics()


def save_countries():
    with open(COUNTRIES_FILE, "w", encoding="utf-8") as f:
        json.dump(COUNTRIES, f, indent=2, ensure_ascii=False)

def save_channels():
    with open(CHANNELS_FILE, "w", encoding="utf-8") as f:
        json.dump(CHANNELS, f, indent=2, ensure_ascii=False)

def save_users():
    with open(USERS_FILE, "w", encoding="utf-8") as f:
        json.dump(USERS, f, indent=2, ensure_ascii=False)

def save_admins():
    with open(ADMINS_FILE, "w", encoding="utf-8") as f:
        json.dump(ADMINS, f, indent=2, ensure_ascii=False)

def save_banned():
    with open(BANNED_FILE, "w", encoding="utf-8") as f:
        json.dump(BANNED, f, indent=2, ensure_ascii=False)

def save_otp_group():
    with open(OTP_GROUP_FILE, "w", encoding="utf-8") as f:
        json.dump({"group_id": OTP_GROUP}, f, indent=2)

def save_groups():
    with open(GROUPS_FILE, "w", encoding="utf-8") as f:
        json.dump(GROUPS, f, indent=2)

def cleanup_old_numbers_files(country_code):
   
    pass

def get_country_file_label(country_name, country_code):
    """Give separate uploads for the same country a clear sequential label."""
    base_name = str(country_name or "Unknown").strip()
    normalized_code = re.sub(r"\D", "", str(country_code or ""))
    existing_count = 0

    for info in COUNTRIES.values():
        existing_code = re.sub(r"\D", "", str(info.get("code", "")))
        if normalized_code and existing_code == normalized_code:
            existing_count += 1
        elif not normalized_code:
            existing_name = str(info.get("display_name", "")).strip().casefold()
            if existing_name == base_name.casefold():
                existing_count += 1

    file_index = existing_count + 1
    display_name = f"{base_name} {file_index}" if file_index > 1 else base_name
    return display_name, file_index

def get_country_file_label_from_state(state):
    """Cache the generated label so revisiting a selection doesn't increment it."""
    if state.get("country_display_name"):
        return state["country_display_name"]

    display_name, file_index = get_country_file_label(
        state.get("country_name"), state.get("country_code")
    )
    state["country_display_name"] = display_name
    state["country_file_index"] = file_index
    return display_name

def load_referrals():
    global REFERRALS
    if os.path.exists(REFERRALS_FILE):
        try:
            with open(REFERRALS_FILE, "r", encoding="utf-8") as f:
                REFERRALS = json.load(f)
        except:
            REFERRALS = {}
    return REFERRALS

def save_referrals(data=None):
    global REFERRALS
    if data:
        REFERRALS = data
    with open(REFERRALS_FILE, "w", encoding="utf-8") as f:
        json.dump(REFERRALS, f, indent=2, ensure_ascii=False)

def load_referral_settings():
    if os.path.exists(REFERRAL_SETTINGS_FILE):
        try:
            with open(REFERRAL_SETTINGS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            if not isinstance(data, dict):
                raise ValueError("Referral settings must be a JSON object")
            changed = False
            if "referral_bonus" not in data:
                data["referral_bonus"] = 0.005
                changed = True
            if "code_bonus" not in data:
                data["code_bonus"] = 0.003
                changed = True
            if "referral_tiers" not in data:
                data["referral_tiers"] = [
                    {"min_referrals": 1, "bonus": 0.005},
                    {"min_referrals": 11, "bonus": 0.007},
                    {"min_referrals": 51, "bonus": 0.010},
                    {"min_referrals": 101, "bonus": 0.015},
                ]
                changed = True
            # الحد الأدنى للسحب = 0.50$ (ترحيل مرة واحدة، وبعدها الأدمن يقدر يغيّره من لوحته)
            if not data.get("min_withdrawal_050usd_applied"):
                data["min_withdrawal"] = 0.5
                data["min_withdrawal_050usd_applied"] = True
                data["min_withdrawal_1usd_applied"] = True
                data["min_withdrawal_2usd_applied"] = True
                changed = True
            else:
                try:
                    float(data["min_withdrawal"])
                except (KeyError, TypeError, ValueError):
                    data["min_withdrawal"] = 0.5
                    changed = True
            if changed:
                save_referral_settings(data)
            return data
        except:
            pass
    return DEFAULT_REFERRAL_SETTINGS.copy()

def save_referral_settings(settings):
    with open(REFERRAL_SETTINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(settings, f, indent=2, ensure_ascii=False)

def get_referral_tiers(settings=None):
    """إرجاع مستويات الإحالة مرتبة مع تجاهل القيم غير الصالحة."""
    settings = settings or load_referral_settings()
    default_tiers = DEFAULT_REFERRAL_SETTINGS.get("referral_tiers", [
        {"min_referrals": 1, "bonus": 0.005},
        {"min_referrals": 11, "bonus": 0.007},
        {"min_referrals": 51, "bonus": 0.010},
        {"min_referrals": 101, "bonus": 0.015},
    ])
    raw_tiers = settings.get("referral_tiers", default_tiers)
    tiers = []
    if isinstance(raw_tiers, list):
        for item in raw_tiers:
            try:
                minimum = int(item.get("min_referrals"))
                bonus = float(item.get("bonus"))
                if minimum >= 1 and math.isfinite(bonus) and bonus >= 0:
                    tiers.append({"min_referrals": minimum, "bonus": bonus})
            except (AttributeError, TypeError, ValueError):
                continue
    if not tiers:
        tiers = [dict(tier) for tier in default_tiers]
    tiers.sort(key=lambda tier: tier["min_referrals"])
    return tiers

def get_referral_bonus_for_count(referral_count, settings=None):
    """اختيار ربح الإحالة حسب عدد إحالات صاحب الرابط بعد الإضافة."""
    settings = settings or load_referral_settings()
    selected_bonus = float(settings.get("referral_bonus", 0.005))
    for tier in get_referral_tiers(settings):
        if referral_count >= tier["min_referrals"]:
            selected_bonus = tier["bonus"]
        else:
            break
    return selected_bonus

def load_withdrawal_requests():
    if os.path.exists(WITHDRAWAL_REQUESTS_FILE):
        try:
            with open(WITHDRAWAL_REQUESTS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            pass
    return []

def save_withdrawal_requests(requests):
    with open(WITHDRAWAL_REQUESTS_FILE, "w", encoding="utf-8") as f:
        json.dump(requests, f, indent=2, ensure_ascii=False)

DEFAULT_WITHDRAWAL_METHODS = {
    "binance_id": {"name_ar": "Binance ID", "name_en": "Binance ID", "enabled": True, "details_ar": "Binance Pay ID", "details_en": "Binance Pay ID"},
    "usdt_trc20": {"name_ar": "USDT (TRC20)", "name_en": "USDT (TRC20)", "enabled": True, "details_ar": "عنوان محفظة TRC20", "details_en": "TRC20 wallet address"},
    "usdt_bep20": {"name_ar": "USDT (BEP20)", "name_en": "USDT (BEP20)", "enabled": True, "v2_reenabled": True, "details_ar": "عنوان محفظة BEP20", "details_en": "BEP20 wallet address"},
    "vodafone": {"name_ar": "فودافون كاش", "name_en": "Vodafone Cash", "enabled": True, "details_ar": "رقم المحفظة", "details_en": "Wallet number"},
    "paypal": {"name_ar": "PayPal", "name_en": "PayPal", "enabled": True, "details_ar": "إيميل PayPal", "details_en": "PayPal email"},
    "instapay": {"name_ar": "إنستا باي", "name_en": "InstaPay", "enabled": True, "details_ar": "عنوان إنستا باي أو رقم الهاتف", "details_en": "InstaPay address or phone number"},
    "etisalat": {"name_ar": "اتصالات كاش", "name_en": "Etisalat Cash", "enabled": True, "details_ar": "رقم المحفظة", "details_en": "Wallet number"},
    "orange": {"name_ar": "أورنج كاش", "name_en": "Orange Cash", "enabled": True, "details_ar": "رقم المحفظة", "details_en": "Wallet number"},
}
WITHDRAWAL_METHOD_ORDER = ["binance_id", "usdt_trc20", "usdt_bep20", "vodafone", "paypal", "instapay", "etisalat", "orange"]

def load_withdrawal_methods():
    methods = None
    if os.path.exists(WITHDRAWAL_METHODS_FILE):
        try:
            with open(WITHDRAWAL_METHODS_FILE, "r", encoding="utf-8") as f:
                methods = json.load(f)
        except Exception:
            methods = None
    if not isinstance(methods, dict):
        return {k: dict(v) for k, v in DEFAULT_WITHDRAWAL_METHODS.items()}
    # ترحيل الملف القديم: إضافة الوسائل الجديدة
    changed = False
    for k, v in DEFAULT_WITHDRAWAL_METHODS.items():
        if k not in methods:
            methods[k] = dict(v)
            changed = True
    # رجوع USDT BEP20 (مرة واحدة فقط، وبعدها الأدمن يتحكم من «طرق السحب»)
    _b = methods.get("usdt_bep20")
    if isinstance(_b, dict) and not _b.get("v2_reenabled"):
        _b["enabled"] = True
        _b["v2_reenabled"] = True
        changed = True
    if changed:
        try:
            save_withdrawal_methods(methods)
        except Exception:
            pass
    return methods

def ordered_withdrawal_method_keys(methods):
    keys = [k for k in WITHDRAWAL_METHOD_ORDER if k in methods]
    keys += [k for k in methods if k not in keys]
    return keys

def save_withdrawal_methods(methods):
    with open(WITHDRAWAL_METHODS_FILE, "w", encoding="utf-8") as f:
        json.dump(methods, f, indent=2, ensure_ascii=False)

def load_welcome_messages():
    if os.path.exists(WELCOME_MESSAGES_FILE):
        try:
            with open(WELCOME_MESSAGES_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            pass
    return DEFAULT_WELCOME_MESSAGES.copy()

def save_welcome_messages(messages):
    with open(WELCOME_MESSAGES_FILE, "w", encoding="utf-8") as f:
        json.dump(messages, f, indent=2, ensure_ascii=False)

def load_subscription_image():
    """Load subscription image URL"""
    if os.path.exists(SUBSCRIPTION_IMAGE_FILE):
        try:
            with open(SUBSCRIPTION_IMAGE_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            pass
    return {"image_url": None}

def save_subscription_image(data):
    with open(SUBSCRIPTION_IMAGE_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)

def load_subscription_settings():
    """Load subscription message and button settings"""
    if os.path.exists(SUBSCRIPTION_SETTINGS_FILE):
        try:
            with open(SUBSCRIPTION_SETTINGS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            pass
    return {
        "message": None,  # None = use default
        "button_text": "Subscribed",
        "button_color": "danger"
    }

def save_subscription_settings(data):
    with open(SUBSCRIPTION_SETTINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)


def generate_referral_code(user_id):
    
    import hashlib
    hash_input = f"{user_id}_{datetime.now().timestamp()}"
    return hashlib.md5(hash_input.encode()).hexdigest()[:8].upper()

def get_user_referral_data(user_id):
    
    global REFERRALS
    REFERRALS = load_referrals()
    user_key = str(user_id)
    if user_key not in REFERRALS:
        REFERRALS[user_key] = {
            "referral_code": generate_referral_code(user_id),
            "referred_by": None,
            "referrals": [],
            "referred_users_codes": {},
            "active_referrals": 0,
            "active_referrals_list": [],
            "codes_received": 0,
            "balance": 0.0,
            "total_earned": 0.0,
            "referral_used": False
        }
        save_referrals(REFERRALS)
    else:
        if "referral_code" not in REFERRALS[user_key]:
            REFERRALS[user_key]["referral_code"] = generate_referral_code(user_id)
            save_referrals(REFERRALS)
        if "referred_users_codes" not in REFERRALS[user_key]:
            REFERRALS[user_key]["referred_users_codes"] = {}
            save_referrals(REFERRALS)
        if "active_referrals_list" not in REFERRALS[user_key]:
            REFERRALS[user_key]["active_referrals_list"] = []
            save_referrals(REFERRALS)
    return REFERRALS[user_key]

def get_country_activation_reward(country_info=None):
    """Return the per-activation reward configured for a country."""
    settings = load_referral_settings()
    configured = (country_info or {}).get("activation_reward")
    if configured is None:
        configured = settings.get("code_bonus", 0.003)
    try:
        reward = float(configured)
        return reward if math.isfinite(reward) and reward >= 0 else 0.0
    except (TypeError, ValueError):
        return 0.0

def format_activation_price(amount):
    """Format a country reward without hiding small decimal amounts."""
    try:
        value = f"{float(amount):.8f}".rstrip("0").rstrip(".")
        return f"${value or '0'}"
    except (TypeError, ValueError):
        return "$0"

def process_referral(user_id, referrer_id):
    
    global REFERRALS
    REFERRALS = load_referrals()
    settings = load_referral_settings()
    
    user_key = str(user_id)
    referrer_key = str(referrer_id)
    
    if user_key not in REFERRALS:
        REFERRALS[user_key] = {
            "referred_by": referrer_key,
            "referrals": [],
            "active_referrals": 0,
            "codes_received": 0,
            "balance": 0.0,
            "total_earned": 0.0
        }
    else:
        if REFERRALS[user_key].get("referred_by"):
            return False
        REFERRALS[user_key]["referred_by"] = referrer_key
    
    if referrer_key not in REFERRALS:
        REFERRALS[referrer_key] = {
            "referred_by": None,
            "referrals": [],
            "active_referrals": 0,
            "codes_received": 0,
            "balance": 0.0,
            "total_earned": 0.0
        }
    
    is_new_referral = user_key not in REFERRALS[referrer_key]["referrals"]
    if is_new_referral:
        REFERRALS[referrer_key]["referrals"].append(user_key)
    else:
        save_referrals(REFERRALS)
        return False

    # دفع مكافأة الإحالة فور تسجيل المستخدم، حسب مستوى صاحب الرابط.
    # يتم حساب المستوى بعد إضافة الإحالة الجديدة؛ لذلك الإحالة رقم 11
    # تستخدم مستوى يبدأ من 11، وهكذا.
    referral_count = len(REFERRALS[referrer_key]["referrals"])
    referral_bonus = get_referral_bonus_for_count(referral_count, settings)
    REFERRALS[referrer_key]["active_referrals"] = (
        REFERRALS[referrer_key].get("active_referrals", 0) + 1
    )
    REFERRALS[referrer_key].setdefault("active_referrals_list", []).append(user_key)
    REFERRALS[referrer_key]["balance"] = (
        REFERRALS[referrer_key].get("balance", 0.0) + referral_bonus
    )
    REFERRALS[referrer_key]["total_earned"] = (
        REFERRALS[referrer_key].get("total_earned", 0.0) + referral_bonus
    )

    save_referrals(REFERRALS)

    try:
        referrer_lang = get_user_language(int(referrer_key))
        if referrer_lang == "ar":
            notify_msg = (
                f"🎉 <b>إحالة جديدة!</b>\n\n"
                f"👤 المستخدم <code>{user_id}</code> دخل من رابطك.\n"
                f"💰 تمت إضافة <b>${referral_bonus:.3f}</b> إلى رصيدك فوراً!\n\n"
                f"💵 رصيدك الحالي: <b>${REFERRALS[referrer_key]['balance']:.3f}</b>"
            )
        else:
            notify_msg = (
                f"🎉 <b>New Referral!</b>\n\n"
                f"👤 User <code>{user_id}</code> joined through your link.\n"
                f"💰 <b>${referral_bonus:.3f}</b> was added to your balance instantly!\n\n"
                f"💵 Current balance: <b>${REFERRALS[referrer_key]['balance']:.3f}</b>"
            )
        bot.send_message(int(referrer_key), notify_msg, parse_mode="HTML")
    except Exception as notify_err:
        print(f"⚠️ خطأ في إرسال إشعار الإحالة: {notify_err}")

    return True

def add_code_bonus(user_id, activation_reward=None):
    
    global REFERRALS
    REFERRALS = load_referrals()
    settings = load_referral_settings()
    
    user_key = str(user_id)
    if user_key not in REFERRALS:
        REFERRALS[user_key] = {
            "referred_by": None,
            "referrals": [],
            "active_referrals": 0,
            "codes_received": 0,
            "balance": 0.0,
            "total_earned": 0.0
        }
    
    REFERRALS[user_key]["codes_received"] += 1
    code_bonus = settings.get("code_bonus", 0.01) if activation_reward is None else float(activation_reward)
    REFERRALS[user_key]["balance"] += code_bonus
    REFERRALS[user_key]["total_earned"] += code_bonus
    # 🎁 المكافأة الجاية: كل milestone_every كود ياخد milestone_bonus (0 = مقفولة)
    try:
        _m_every = int(settings.get("milestone_every", 10) or 0)
        _m_bonus = float(settings.get("milestone_bonus", 0) or 0)
        if _m_every > 0 and _m_bonus > 0 and REFERRALS[user_key]["codes_received"] % _m_every == 0:
            REFERRALS[user_key]["balance"] += _m_bonus
            REFERRALS[user_key]["total_earned"] += _m_bonus
            try:
                bot.send_message(int(user_id), f"<tg-emoji emoji-id='5193085063998224234'>🎁</tg-emoji> <b>مبروك!</b> خدت مكافأة {_m_every} كود: <b>+${_m_bonus:.3f}</b>", parse_mode="HTML")
            except Exception:
                pass
    except Exception as _m_err:
        print(f"⚠️ milestone error: {_m_err}")
    if activation_reward is not None:
        REFERRALS[user_key]["activation_earnings"] = (
            REFERRALS[user_key].get("activation_earnings", 0.0) + code_bonus
        )
    
    save_referrals(REFERRALS)

REFERRAL_SETTINGS = load_referral_settings()
WELCOME_MESSAGES = load_welcome_messages()

def load_statistics():
    global STATISTICS
    if os.path.exists(STATISTICS_FILE):
        try:
            with open(STATISTICS_FILE, 'r', encoding='utf-8') as f:
                STATISTICS = json.load(f)
        except:
            pass

def save_statistics():
    with open(STATISTICS_FILE, 'w', encoding='utf-8') as f:
        json.dump(STATISTICS, f, indent=2, ensure_ascii=False)

def update_statistics():
    global STATISTICS
    today = datetime.now().date().isoformat()
    week_num = datetime.now().isocalendar()[1]
    month = datetime.now().strftime('%Y-%m')
    
    if STATISTICS.get("last_reset_day") != today:
        STATISTICS["codes_today"] = 0
        STATISTICS["last_reset_day"] = today
    
    if STATISTICS.get("last_reset_week") != week_num:
        STATISTICS["codes_this_week"] = 0
        STATISTICS["last_reset_week"] = week_num
    
    if STATISTICS.get("last_reset_month") != month:
        STATISTICS["codes_this_month"] = 0
        STATISTICS["last_reset_month"] = month
    
    STATISTICS["total_codes"] += 1
    STATISTICS["codes_today"] += 1
    STATISTICS["codes_this_week"] += 1
    STATISTICS["codes_this_month"] += 1
    
    if today not in STATISTICS.get("daily_history", {}):
        if "daily_history" not in STATISTICS:
            STATISTICS["daily_history"] = {}
        STATISTICS["daily_history"][today] = 0
    STATISTICS["daily_history"][today] += 1
    
    save_statistics()

def get_statistics_text():
    total_users = len(USERS)
    total_codes = STATISTICS.get("total_codes", 0)
    codes_today = STATISTICS.get("codes_today", 0)
    codes_week = STATISTICS.get("codes_this_week", 0)
    codes_month = STATISTICS.get("codes_this_month", 0)
    referral_data = load_referrals()
    activation_earnings = sum(
        float(data.get("activation_earnings", 0.0) or 0.0)
        for data in referral_data.values()
        if isinstance(data, dict)
    )
    
    text = f"📊 <b>إحصائيات البوت</b>\n\n"
    text += f"👥 <b>إجمالي المستخدمين:</b> {total_users}\n"
    text += f"🔢 <b>إجمالي الأكواد:</b> {total_codes}\n\n"
    text += f"📅 <b>أكواد اليوم:</b> {codes_today}\n"
    text += f"📆 <b>أكواد هذا الأسبوع:</b> {codes_week}\n"
    text += f"📊 <b>أكواد هذا الشهر:</b> {codes_month}\n"
    text += f"💵 <b>إجمالي أرباح تفعيل الأرقام:</b> ${activation_earnings:.4f}\n"
    
    return text

def is_admin(user_id):
    return user_id in ADMINS

def is_banned(user_id):
    return user_id in BANNED

def check_subscription(user_id, force_refresh=False):

    if not CHANNELS:
        return []

    cache_key = str(user_id)
    now = time.monotonic()
    if not force_refresh:
        with _subscription_cache_lock:
            cached = _subscription_cache.get(cache_key)
        if cached and now - cached[0] < SUBSCRIPTION_CACHE_TTL:
            return list(cached[1])

    not_joined = []

    for channel in CHANNELS:

        try:

            member = bot.get_chat_member(
                channel['id'],
                user_id
            )

            if member.status not in [
                'member',
                'administrator',
                'creator'
            ]:

                not_joined.append(channel)

        except Exception as e:

            err_msg = str(e).lower()

            if (
                "member list is inaccessible" in err_msg
                or "chat not found" in err_msg
            ):

                print(
                    f"⚠️ Warning: Channel {channel['id']} inaccessible: {e}"
                )

                continue

            not_joined.append(channel)

    with _subscription_cache_lock:
        _subscription_cache[cache_key] = (now, list(not_joined))
    return not_joined

# ═══════════════════════════════════════════════════════════════════════
#  🌐 رسالة اختيار اللغة (شكل موحد لكل الأماكن)
#   Choose Language / اختر اللغة 🌐
#   [ 🇪🇬 العربية ] [ 🇺🇸 English ]
# ═══════════════════════════════════════════════════════════════════════
LANG_SELECT_TEXT = "<b>Choose Language / اختر اللغة / ভাষা / زبان</b> <tg-emoji emoji-id='5447410659077661506'>🌐</tg-emoji>"
LANG_FLAG_EMOJI_IDS = {"ar": "5293992082212409502", "en": "5294244076533600593"}   # 🇪🇬 / 🇺🇸

LANG_FLAG_EMOJI_IDS.update({"bn": "", "ur": ""})   # 🇧🇩 / 🇵🇰 — حط ID مميز هنا لو عندك
_LANG_BTNS = [("ar", "العربية", "🇪🇬"), ("en", "English", "🇺🇸"),
              ("bn", "বাংলা", "🇧🇩"), ("ur", "اردو", "🇵🇰")]

def build_language_markup():
    """العربية | English
       বাংলা  | اردو"""
    mk = InlineKeyboardMarkup(row_width=2)
    btns = []
    for code, name, flag in _LANG_BTNS:
        eid = LANG_FLAG_EMOJI_IDS.get(code)
        try:
            kw = dict(callback_data=f"set_lang_{code}", **_xc_style("lang_btn"))
            if eid:
                btns.append(InlineKeyboardButton(name, icon_custom_emoji_id=eid, **kw))
            else:
                btns.append(InlineKeyboardButton(f"{flag} {name}", **kw))
        except Exception:
            btns.append(InlineKeyboardButton(f"{flag} {name}", callback_data=f"set_lang_{code}"))
    mk.row(btns[0], btns[1])
    mk.row(btns[2], btns[3])
    return mk

def send_language_picker(chat_id, old_msg=None):
    """اختيار اللغة: الأزرار جوه مربع الرسالة. لو فشل → الشكل العادي. بترجع message_id"""
    mid = send_rich_menu(chat_id, LANG_SELECT_TEXT, build_language_markup(), old_msg)
    if not mid and _is_bot_msg(old_msg):
        try:
            bot.edit_message_text(LANG_SELECT_TEXT, chat_id, old_msg.message_id,
                                  parse_mode="HTML", reply_markup=build_language_markup())
            mid = old_msg.message_id
        except Exception:
            pass
    if not mid:
        mid = bot.send_message(chat_id, LANG_SELECT_TEXT, parse_mode="HTML",
                               reply_markup=build_language_markup()).message_id
    if isinstance(mid, int):
        try:
            _add_globe_reaction(chat_id, mid)
        except Exception:
            pass
    return mid


# ═══════════════════════════════════════════════════════════════════════
#  📢 رسالة الاشتراك الإجباري (الشكل الجديد - دايماً إنجليزي)
#   [ الصورة المحطوطة ]
#   ┌──────────────────────────────────┐
#   │ 📣 Subscribe to the following channels │
#   │ 1. Channel                        │
#   └──────────────────────────────────┘
#   [ Channel ↗ ]
#   [ 💡 Check Now ]
# ═══════════════════════════════════════════════════════════════════════
SUB_EMOJI_IDS = {
    "header":  "5197304993920616826",   # 📣 جنب العنوان
    "channel": "5330237710655306682",   # أيقونة زرار القناة
    "check":   "5237828920891427376",   # 💡 زرار تحقق الآن
}
_SUB_PHOTO_MSGS = {}   # chat_id -> message_id بتاع الصورة اللي فوق رسالة الاشتراك

def _sub_channels_list():
    """[(name, url)] لكل القنوات الإجبارية"""
    out = []
    for ch in CHANNELS:
        name = ch.get("name_en") or ch.get("name") or "Channel"
        url = None
        try:
            chat = bot.get_chat(ch['id'])
            url = chat.invite_link or (f"https://t.me/{chat.username}" if chat.username else None)
        except Exception as e:
            print(f"Error getting channel link: {e}")
        url = url or ch.get("url", "")
        out.append((str(name), url))
    return out

def _sub_new_keyboard(channels_list):
    mk = InlineKeyboardMarkup(row_width=1)
    for name, url in channels_list:
        if not url:
            continue
        try:
            mk.add(InlineKeyboardButton(name, url=url, icon_custom_emoji_id=SUB_EMOJI_IDS["channel"], **_xc_style("sub_channel")))
        except Exception:
            mk.add(InlineKeyboardButton(name, url=url))
    try:
        mk.add(InlineKeyboardButton("Check Now", callback_data="check_sub",
                                    icon_custom_emoji_id=SUB_EMOJI_IDS["check"], **_xc_style("sub_check")))
    except Exception:
        mk.add(InlineKeyboardButton("💡 Check Now", callback_data="check_sub"))
    return mk

def _sub_rich_html(channels_list, custom=True, quote=True):
    hdr_emo = _ce(SUB_EMOJI_IDS["header"], "📣") if custom else "📣"
    rows = "".join(f"<tr><td align=\"center\">{i}. {html.escape(n)}</td></tr>"
                   for i, (n, _u) in enumerate(channels_list, 1))
    t = (f"<table bordered><tr><th align=\"center\">{hdr_emo} Subscribe to the following channels</th></tr>"
         f"{rows}</table>")
    return f"<blockquote>{t}</blockquote>" if quote else t

def delete_sub_photo(chat_id):
    mid = _SUB_PHOTO_MSGS.pop(chat_id, None)
    if mid:
        try:
            bot.delete_message(chat_id, mid)
        except Exception:
            pass


def get_subscription_message(user_id=None):
    settings = load_subscription_settings()
    custom_msg = settings.get("message")
    if custom_msg:
        return custom_msg
    lang = get_user_language(user_id) if user_id else "en"
    if lang == "ar":
        return (
            "════《 <tg-emoji emoji-id='5197288647275071607'>▪️</tg-emoji> مطلوب الوصول 》════\n\n"
            "يجب عليك الانضمام إلى جميع القنوات أدناه لاستخدام هذا البوت:\n\n"
            "اضغط على الأزرار للانضمام، ثم اضغط تحقق."
        )
    return (
        "════《 <tg-emoji emoji-id='5197288647275071607'>▪️</tg-emoji> ACCESS REQUIRED 》════\n\n"
        "You must join all channels below to use this bot:\n\n"
        "Click the buttons to join, then click Verify."
    )

def get_full_subscription_keyboard(user_id=None):
    markup = InlineKeyboardMarkup(row_width=1)
    for ch in CHANNELS:
        try:
            chat = bot.get_chat(ch['id'])
            url = None
            if chat.invite_link:
                url = chat.invite_link
            elif chat.username:
                url = f"https://t.me/{chat.username}"
            ch_name = ch.get("name", "Channel")
            if url:
                try:
                    markup.add(InlineKeyboardButton(
                        f" {ch_name}",
                        url=url,
                        icon_custom_emoji_id="5330237710655306682",
                        style="primary"
                    ))
                except:
                    markup.add(InlineKeyboardButton(ch_name, url=url))
        except Exception as e:
            print(f"Error getting channel link: {e}")
            ch_name = ch.get("name", "Channel")
            ch_url = ch.get("url", "")
            if ch_url:
                try:
                    markup.add(InlineKeyboardButton(f" {ch_name}", url=ch_url, icon_custom_emoji_id="5330237710655306682", style="primary"))
                except:
                    markup.add(InlineKeyboardButton(ch_name, url=ch_url))
    try:
        markup.add(InlineKeyboardButton(
            " Verify",
            callback_data="check_sub",
            icon_custom_emoji_id="6269163801178804220",
            style="success"
        ))
    except:
        markup.add(InlineKeyboardButton("✅ Verify", callback_data="check_sub"))
    return markup


def send_subscription_message_with_image(chat_id, user_id=None):
    """Send subscription message with ALL channels at once"""
    image_data = load_subscription_image()
    image_url = image_data.get("image_url")

    # 🆕 الشكل الجديد: الصورة فوق + جدول القنوات + الأزرار (إنجليزي دايماً)
    try:
        ch_list = _sub_channels_list()
        mk = _sub_new_keyboard(ch_list)
        delete_sub_photo(chat_id)   # امسح أي صورة قديمة متكررة
        photo_mid = None
        if image_url:
            try:
                photo_mid = bot.send_photo(chat_id, image_url).message_id
            except Exception as e:
                print(f"Error sending subscription image: {e}")
        last_err = None
        for quote, inside, custom in ((True, True, True), (True, True, False), (False, True, True),
                                      (False, False, True), (False, False, False)):
            try:
                _page = _sub_rich_html(ch_list, custom, quote)
                if inside:   # الأزرار جوه الرسالة
                    _page += markup_to_rich_html(mk, custom)
                _send_rich_html(chat_id, _page, None if inside else mk)
                if photo_mid:
                    _SUB_PHOTO_MSGS[chat_id] = photo_mid
                return
            except Exception as e:
                last_err = e
        if photo_mid:
            try: bot.delete_message(chat_id, photo_mid)
            except Exception: pass
        print(f"⚠️ رسالة الاشتراك الجديدة فشلت ({last_err}) → الشكل القديم")
    except Exception as e:
        print(f"⚠️ رسالة الاشتراك الجديدة فشلت ({e}) → الشكل القديم")

    # الشكل القديم (احتياطي) - برضه إنجليزي
    msg_text = get_subscription_message(None)
    markup = get_full_subscription_keyboard(user_id)
    if image_url:
        try:
            bot.send_photo(chat_id, image_url, caption=msg_text, parse_mode="HTML", reply_markup=markup)
            return
        except Exception as e:
            print(f"Error sending subscription image: {e}")
    bot.send_message(chat_id, msg_text, parse_mode="HTML", reply_markup=markup)
@bot.callback_query_handler(func=lambda call: call.data == "check_sub")
def check_sub_callback(call):

    user_id = call.from_user.id

    channels = check_subscription(user_id, force_refresh=True)

    # المستخدم مشترك في كل القنوات
    if not channels:
        # إظهار رسالة نجاح التحقق
        lang_tmp = get_user_language(user_id)
        if lang_tmp == "ar":
            bot.answer_callback_query(call.id, "✅ تم التحقق بنجاح!", show_alert=True)
        else:
            bot.answer_callback_query(call.id, "✅ Verification successful!", show_alert=True)

        try:
            bot.delete_message(call.message.chat.id, call.message.message_id)
        except: pass
        delete_sub_photo(call.message.chat.id)

        user_lang_set = USERS.get(str(user_id), {}).get("lang_chosen", False)
        if not user_lang_set:
            send_language_picker(call.message.chat.id)
            return

        first_name = call.from_user.first_name or "User"
        lang = get_user_language(user_id)
        welcome_msg = get_mody_welcome_msg(first_name, get_lang4(user_id))
        
        markup = get_country_buttons_all(user_id)
        bot.send_message(call.message.chat.id, welcome_msg, parse_mode="HTML", reply_markup=get_main_reply_keyboard(user_id))

        # 🔗 كان جاي من زرار إشعار مخزون → على الأرقام على طول
        if USERS.get(str(user_id), {}).get("pending_stock") and consume_pending_stock(call.message, user_id):
            return

        if markup:
            send_platform_menu(call.message.chat.id, user_id)

    # لسه باقي قنوات → اعرض كلهم دفعة واحدة
    else:
        lang = get_user_language(user_id)
        if lang == "ar":
            alert_msg = "❌ لم تنضم إلى جميع القنوات بعد!"
        else:
            alert_msg = "❌ You haven't joined all channels yet!"
        bot.answer_callback_query(call.id, alert_msg, show_alert=True)
        # الأزرار بقت جوه الرسالة نفسها، فمفيش حاجة تتعدل هنا


def get_main_menu_lang(user_id):
    lang = get_user_language(user_id)
    markup = InlineKeyboardMarkup(row_width=2)
    markup.add(
        InlineKeyboardButton(t(user_id, "choose_country"), callback_data="main_platforms_menu")
    )
    
    withdraw_text = "💰 سحب الرصيد" if lang == "ar" else ("💰 Retirar" if lang == "es" else ("💰 निकालें" if lang == "hi" else ("💰 نکالیں" if lang == "ur" else ("💰 Tarik Dana" if lang == "id" else "💰 Withdraw"))))
    help_text = "❓ مساعدة" if lang == "ar" else ("❓ Ayuda" if lang == "es" else ("❓ सहायता" if lang == "hi" else ("❓ مدد" if lang == "ur" else ("❓ Bantuan" if lang == "id" else "❓ Help"))))
    markup.add(
        InlineKeyboardButton(withdraw_text, callback_data="withdraw_balance"),
        InlineKeyboardButton(help_text, callback_data="show_instructions")
    )
    
    links = load_button_links()
    dev_text = "👨‍💻 المطور" if lang == "ar" else ("👨‍💻 Desarrollador" if lang == "es" else ("👨‍💻 डेवलपर" if lang == "hi" else ("👨‍💻 ڈیولپر" if lang == "ur" else ("👨‍💻 Pengembang" if lang == "id" else "👨‍💻 Developer"))))
    markup.add(
        InlineKeyboardButton(dev_text, url=links.get("developer_link", f"tg://user?id={MAIN_ADMIN_ID}"))
    )
    return markup

# ── زر الرجوع الديناميكي ── سيتم تعريفه كاملاً لاحقاً، هنا stub مبكر
def make_back_button(text, callback_data):
    """Create a back button with the configured color and emoji - dynamic"""
    try:
        import json as _j
        _s = {}
        if os.path.exists("back_btn_settings.json"):
            with open("back_btn_settings.json", "r") as _f:
                _s = _j.load(_f)
        color = _s.get("color")
        eid = "5321334093126842469"
        kw = {"callback_data": callback_data, "icon_custom_emoji_id": eid}
        if color: kw["style"] = color
        return InlineKeyboardButton(f" {text}", **kw)
    except:
        return InlineKeyboardButton(f"◀ {text}", callback_data=callback_data)

def get_admin_menu():
    markup = InlineKeyboardMarkup(row_width=2)
    markup.add(
        InlineKeyboardButton("🏆 أكتر المستخدمين أرباح", callback_data="top_earn|total")
    )
    markup.add(
        InlineKeyboardButton("⚙️ إعدادات المواقع", callback_data="admin_sites_menu"),
        InlineKeyboardButton("👥 إدارة الحسابات", callback_data="admin_accounts_menu")
    )
    markup.add(
        InlineKeyboardButton("➕ إضافة دولة", callback_data="admin_add_country"),
        InlineKeyboardButton("➖ حذف دولة", callback_data="admin_remove_country")
    )
    markup.add(
        InlineKeyboardButton("📋 الدول المتاحة", callback_data="admin_list_countries")
    )
    markup.add(
        InlineKeyboardButton("📢 إضافة قناة", callback_data="admin_add_channel"),
        InlineKeyboardButton("🗑 حذف قناة", callback_data="admin_remove_channel")
    )
    markup.add(
        InlineKeyboardButton("📊 القنوات المضافة", callback_data="admin_list_channels"),
        InlineKeyboardButton("📱 إدارة الجروبات", callback_data="admin_groups_menu")
    )
    markup.add(
        InlineKeyboardButton("🖼 تعيين صور الاشتراك", callback_data="admin_set_sub_image"),
        InlineKeyboardButton("🗑 حذف صور الاشتراك", callback_data="admin_del_sub_image")
    )
    markup.add(
        InlineKeyboardButton("✏️ تغيير رسالة الاشتراك", callback_data="admin_edit_sub_msg"),
        InlineKeyboardButton("🔘 تغيير اسم زر Subscribe", callback_data="admin_edit_sub_btn")
    )
    markup.add(
        InlineKeyboardButton("🧩 إضافة نص لرسالة الكود", callback_data="admin_otp_message_settings")
    )
    markup.add(
        InlineKeyboardButton("🆕 شكل رسالة الجروب", callback_data="admin_group_style"),
        InlineKeyboardButton("🎨 تلوين رسالة الجروب", callback_data="admin_group_colors")
    )
    markup.add(
        InlineKeyboardButton("🖌 تلوين الإضافات الجديدة", callback_data="admin_extra_colors")
    )

    try:   # عدد الطلبات المعلقة جنب الزرار
        _wd_pending = sum(1 for r in load_withdrawal_requests() if r.get("status") == "pending")
    except Exception:
        _wd_pending = 0
    markup.add(
        InlineKeyboardButton("📈 الإحصائيات", callback_data="admin_statistics"),
        InlineKeyboardButton(f"📋 طلبات السحب ({_wd_pending})" if _wd_pending else "📋 طلبات السحب",
                             callback_data="view_withdrawal_requests")
    )
    markup.add(
        InlineKeyboardButton("💰 إعدادات الإحالات", callback_data="admin_referral_settings")
    )
    markup.add(
        InlineKeyboardButton("📣 إذاعة", callback_data="admin_broadcast_menu")
    )
    markup.add(
        InlineKeyboardButton("🔧 إضافة مشرف", callback_data="admin_add_admin"),
        InlineKeyboardButton("🗑 حذف مشرف", callback_data="admin_remove_admin")
    )
    markup.add(
        InlineKeyboardButton("🚫 حظر مستخدم", callback_data="admin_ban_user"),
        InlineKeyboardButton("✅ إلغاء حظر", callback_data="admin_unban_user")
    )
    markup.add(
        InlineKeyboardButton("📝 رسائل الترحيب", callback_data="admin_welcome_messages")
    )

    markup.add(
        InlineKeyboardButton("🔗 روابط الأزرار", callback_data="admin_button_links"),
        InlineKeyboardButton("🔘 أزرار رسالة OTP", callback_data="admin_otp_buttons")
    )
    markup.add(
        InlineKeyboardButton("📱 إضافة منصة", callback_data="admin_add_platform"),
        InlineKeyboardButton("🗑 حذف منصة", callback_data="admin_del_platform")
    )
    markup.add(
        InlineKeyboardButton("⚙️ إعدادات المنصات", callback_data="admin_platform_settings")
    )
    markup.add(
        InlineKeyboardButton("🎨 ألوان الدول / المنصات", callback_data="admin_country_colors"),
        InlineKeyboardButton("📐 أماكن الأزرار", callback_data="admin_btn_layout")
    )
    markup.add(
        InlineKeyboardButton("🔙 زر الرجوع من الدول", callback_data="admin_back_btn_settings")
    )
    markup.add(
        InlineKeyboardButton("🎨 ألوان الكيبورد", callback_data="admin_keyboard_colors")
    )
    markup.add(
        InlineKeyboardButton("📥 إنشاء نسخة احتياطية", callback_data="admin_create_backup"),
        InlineKeyboardButton("📤 استعادة نسخة احتياطية", callback_data="admin_restore_backup")
    )
    markup.add(
        InlineKeyboardButton("⏱ وقت حذف الكود من الجروب", callback_data="admin_group_delete_delay")
    )
    markup.add(make_back_button("رجوع للقائمة الرئيسية", "back_to_main"))
    return markup

def get_sites_menu():
    """إعدادات المواقع: لوحة IVASMS بس"""
    markup = InlineKeyboardMarkup(row_width=1)
    for site_key in ONLY_PANELS:
        if site_key in SETTINGS:
            markup.add(InlineKeyboardButton(f"📡 {SETTINGS[site_key].get('name', site_key)}",
                                            callback_data=f"site_config_{site_key}"))
    markup.add(InlineKeyboardButton(
        "رجوع للوحة الأدمن",
        callback_data="admin",
        icon_custom_emoji_id="5321334093126842469",
        style="primary"
    ))
    return markup

def get_site_config_menu(site_key, account_id=None):
    site_name = SETTINGS[site_key]["name"]
    short_id = account_id[:8] if account_id else ""
    markup = InlineKeyboardMarkup(row_width=2)
    first_action_text = (
        ("🔑 تغيير API Token" if site_key in API_SITE_KEYS or SETTINGS.get(site_key, {}).get("api_mode") else "👤 تغيير اليوزر")
    )
    markup.add(
        InlineKeyboardButton(first_action_text, callback_data=f"site_change_user_{site_key}_{short_id}"),
        InlineKeyboardButton("🔑 تغيير الباسورد", callback_data=f"site_change_pass_{site_key}_{short_id}")
    )
    markup.add(
        InlineKeyboardButton("⏱ فترة البحث", callback_data=f"site_change_interval_{site_key}"),
        InlineKeyboardButton("⏳ وقت الانتظار", callback_data=f"site_change_timeout_{site_key}")
    )
    markup.add(
        InlineKeyboardButton("🔓 اختبار تسجيل الدخول", callback_data=f"site_test_login_{site_key}_{short_id}"),
        InlineKeyboardButton("📥 اختبار جلب كود", callback_data=f"site_test_fetch_{site_key}_{short_id}")
    )
    markup.add(InlineKeyboardButton(
        "رجوع لقائمة المواقع",
        callback_data="admin_sites_menu",
        icon_custom_emoji_id="5321334093126842469",
        style="primary"
    ))
    return markup

def get_site_accounts_selection_menu(site_key):
    site_name = SETTINGS[site_key]["name"]
    accounts = get_site_accounts(site_key)
    
    markup = InlineKeyboardMarkup(row_width=2)
    
    buttons = []
    for idx, account in enumerate(accounts, 1):
        username = account.get("username", "N/A")
        account_id = account.get("id", "")
        short_id = account_id[:8] if account_id else ""
        buttons.append(
            InlineKeyboardButton(
                f"👤 {idx}. {username[:15]}",
                callback_data=f"select_account_config_{site_key}_{short_id}"
            )
        )
    
    for i in range(0, len(buttons), 2):
        if i + 1 < len(buttons):
            markup.add(buttons[i], buttons[i+1])
        else:
            markup.add(buttons[i])
    
    markup.add(InlineKeyboardButton(
        "رجوع لقائمة المواقع",
        callback_data="admin_sites_menu",
        icon_custom_emoji_id="5321334093126842469",
        style="primary"
    ))
    return markup

def get_accounts_menu():
    """إدارة الحسابات: لوحة IVASMS بس"""
    markup = InlineKeyboardMarkup(row_width=1)
    for site_key in ONLY_PANELS:
        if site_key in SETTINGS:
            markup.add(InlineKeyboardButton(f"📡 {SETTINGS[site_key].get('name', site_key)}",
                                            callback_data=f"accounts_site_{site_key}"))
    markup.add(InlineKeyboardButton(
        "رجوع للوحة الأدمن",
        callback_data="admin_panel",
        icon_custom_emoji_id="5321334093126842469",
        style="primary"
    ))
    return markup

def get_site_accounts_menu(site_key):
    site_name = SETTINGS[site_key]["name"]
    accounts = get_site_accounts(site_key)
    
    markup = InlineKeyboardMarkup(row_width=2)
    
    if accounts:
        buttons = []
        for idx, account in enumerate(accounts, 1):
            username = account.get("username", "N/A")
            account_id = account.get("id", "")
            short_id = account_id[:8] if account_id else ""
            buttons.append(
                InlineKeyboardButton(
                    f"👤 {idx}. {username[:15]}",
                    callback_data=f"view_account_{site_key}_{short_id}"
                )
            )
        
        for i in range(0, len(buttons), 2):
            if i + 1 < len(buttons):
                markup.add(buttons[i], buttons[i+1])
            else:
                markup.add(buttons[i])
    
    markup.add(
        InlineKeyboardButton("➕ إضافة حساب جديد", callback_data=f"add_account_{site_key}")
    )
    markup.add(InlineKeyboardButton(
        "رجوع لقائمة المواقع",
        callback_data="admin_accounts_menu",
        icon_custom_emoji_id="5321334093126842469",
        style="primary"
    ))
    return markup

def get_account_details_menu(site_key, account_id):
    short_id = account_id[:8] if account_id else ""
    markup = InlineKeyboardMarkup(row_width=2)
    markup.add(
        InlineKeyboardButton("🗑 حذف الحساب", callback_data=f"delete_account_{site_key}_{short_id}"),
        InlineKeyboardButton(
            "رجوع",
            callback_data=f"accounts_site_{site_key}",
            icon_custom_emoji_id="5321334093126842469",
            style="primary"
        )
    )
    return markup

def try_decode(raw):
    if raw is None:
        return ""
    
    if isinstance(raw, str):
        
        return raw.replace('\x00', '').strip()
    
    if not isinstance(raw, bytes):
        try:
            
            return str(raw).replace('\x00', '').strip()
        except:
            return ""

  
    encodings = (
        "utf-8", 
        "utf-16", "utf-16-be", "utf-16-le",
        "cp1256", "windows-1256", "iso-8859-6", 
        "cp1251", "windows-1251", "koi8-r",    
        "latin-1", "iso-8859-1"
    )
    
    for enc in encodings:
        try:
            s = raw.decode(enc)
            
            return s.replace('\x00', '').strip()
        except:
            continue
    
    return raw.decode('utf-8', errors='replace').replace('\x00', '').strip()

def mask_number(num):
    s = str(num)
    digits = re.sub(r'\D', '', s)
    if len(digits) <= 6:
        return s
    
    if len(digits) >= 11:
        return digits[:2] + "XXXXXX" + digits[-3:]
    return digits[:2] + "•••" + digits[-2:]

import phonenumbers
from phonenumbers.phonenumberutil import region_code_for_number
import pycountry

SPECIAL_FLAGS = {
    "US": "<tg-emoji emoji-id='5294244076533600593'>🇺🇸</tg-emoji>",
    "RU": "<tg-emoji emoji-id='5294335323113807278'>🇷🇺</tg-emoji>",
    "EG": "<tg-emoji emoji-id='5293992082212409502'>🇪🇬</tg-emoji>",
    "ZA": "<tg-emoji emoji-id='5294325281480266304'>🇿🇦</tg-emoji>",
    "GR": "<tg-emoji emoji-id='5291948395039054764'>🇬🇷</tg-emoji>",
    "NL": "<tg-emoji emoji-id='5291917797692042265'>🇳🇱</tg-emoji>",
    "BE": "<tg-emoji emoji-id='5291774466043435275'>🇧🇪</tg-emoji>",
    "FR": "<tg-emoji emoji-id='5291817660529533837'>🇫🇷</tg-emoji>",
    "ES": "<tg-emoji emoji-id='5294513087515216901'>🇪🇸</tg-emoji>",
    "HU": "<tg-emoji emoji-id='5294229581018975260'>🇭🇺</tg-emoji>",
    "IT": "<tg-emoji emoji-id='5291826830284709120'>🇮🇹</tg-emoji>",
    "RO": "<tg-emoji emoji-id='5294107724206856227'>🇷🇴</tg-emoji>",
    "CH": "<tg-emoji emoji-id='5291791748991835084'>🇨🇭</tg-emoji>",
    "AT": "<tg-emoji emoji-id='5291975174160145850'>🇦🇹</tg-emoji>",
    "GB": "<tg-emoji emoji-id='5293993521026453119'>🇬🇧</tg-emoji>",
    "DK": "<tg-emoji emoji-id='5294531860817268837'>🇩🇰</tg-emoji>",
    "SE": "<tg-emoji emoji-id='5291737091238026321'>🇸🇪</tg-emoji>",
    "NO": "<tg-emoji emoji-id='5291761718580502030'>🇳🇴</tg-emoji>",
    "PL": "<tg-emoji emoji-id='5292190970496963836'>🇵🇱</tg-emoji>",
    "DE": "<tg-emoji emoji-id='5292013274815028523'>🇩🇪</tg-emoji>",
    "PE": "<tg-emoji emoji-id='5292099427564018941'>🇵🇪</tg-emoji>",
    "MX": "<tg-emoji emoji-id='5294535073452809778'>🇲🇽</tg-emoji>",
    "CU": "<tg-emoji emoji-id='5291963947115631526'>🇨🇺</tg-emoji>",
    "AR": "<tg-emoji emoji-id='5292208210495689627'>🇦🇷</tg-emoji>",
    "BR": "<tg-emoji emoji-id='5291892229751723900'>🇧🇷</tg-emoji>",
    "CL": "<tg-emoji emoji-id='5294231037012888049'>🇨🇱</tg-emoji>",
    "CO": "<tg-emoji emoji-id='5294010206974397371'>🇨🇴</tg-emoji>",
    "VE": "<tg-emoji emoji-id='5294476442854247878'>🇻🇪</tg-emoji>",
    "MY": "<tg-emoji emoji-id='5291858351049696702'>🇲🇾</tg-emoji>",
    "AU": "<tg-emoji emoji-id='5294444247779399477'>🇦🇺</tg-emoji>",
    "ID": "<tg-emoji emoji-id='5294378161117614233'>🇮🇩</tg-emoji>",
    "PH": "<tg-emoji emoji-id='5291798075478661634'>🇵🇭</tg-emoji>",
    "NZ": "<tg-emoji emoji-id='5294189019347833274'>🇳🇿</tg-emoji>",
    "SG": "<tg-emoji emoji-id='5294451304410663668'>🇸🇬</tg-emoji>",
    "TH": "<tg-emoji emoji-id='5293994384314882755'>🇹🇭</tg-emoji>",
    "JP": "<tg-emoji emoji-id='5291799063321139445'>🇯🇵</tg-emoji>",
    "KR": "<tg-emoji emoji-id='5294408281723262763'>🇰🇷</tg-emoji>",
    "VN": "<tg-emoji emoji-id='5294235963340379688'>🇻🇳</tg-emoji>",
    "CN": "<tg-emoji emoji-id='5294068833277990704'>🇨🇳</tg-emoji>",
    "TR": "<tg-emoji emoji-id='5293993400767367408'>🇹🇷</tg-emoji>",
    "IN": "<tg-emoji emoji-id='5291933173674957761'>🇮🇳</tg-emoji>",
    "PK": "<tg-emoji emoji-id='5291825606219029010'>🇵🇰</tg-emoji>",
    "AF": "<tg-emoji emoji-id='5291937511591925566'>🇦🇫</tg-emoji>",
    "LK": "<tg-emoji emoji-id='5292102670264328257'>🇱🇰</tg-emoji>",
    "MM": "<tg-emoji emoji-id='5294254478944393569'>🇲🇲</tg-emoji>",
    "IR": "<tg-emoji emoji-id='5294220170745630736'>🇮🇷</tg-emoji>",
    "MA": "<tg-emoji emoji-id='5292108962391414885'>🇲🇦</tg-emoji>",
    "DZ": "<tg-emoji emoji-id='5294048127240655242'>🇩🇿</tg-emoji>",
    "TN": "<tg-emoji emoji-id='5294484680601521871'>🇹🇳</tg-emoji>",
    "LY": "<tg-emoji emoji-id='5291858711826946840'>🇱🇾</tg-emoji>",
    "GM": "<tg-emoji emoji-id='5294399820637688352'>🇬🇲</tg-emoji>",
    "SN": "<tg-emoji emoji-id='5292087023698466689'>🇸🇳</tg-emoji>",
    "MR": "<tg-emoji emoji-id='5294429743674840973'>🇲🇷</tg-emoji>",
    "ML": "<tg-emoji emoji-id='5292086972158858331'>🇲🇱</tg-emoji>",
    "GN": "<tg-emoji emoji-id='5291892096607739008'>🇬🇳</tg-emoji>",
    "CI": "<tg-emoji emoji-id='5293991322003200135'>🇨🇮</tg-emoji>",
    "BF": "<tg-emoji emoji-id='5294153164960848949'>🇧🇫</tg-emoji>",
    "NE": "<tg-emoji emoji-id='5291809418487290691'>🇳🇪</tg-emoji>",
    "TG": "<tg-emoji emoji-id='5294097669688415562'>🇹🇬</tg-emoji>",
    "BJ": "<tg-emoji emoji-id='5293984969746566866'>🇧🇯</tg-emoji>",
    "MU": "<tg-emoji emoji-id='5294127824653797277'>🇲🇺</tg-emoji>",
    "LR": "<tg-emoji emoji-id='5291793810576137439'>🇱🇷</tg-emoji>",
    "SL": "<tg-emoji emoji-id='5294494314213167952'>🇸🇱</tg-emoji>",
    "GH": "<tg-emoji emoji-id='5294347396266873249'>🇬🇭</tg-emoji>",
    "NG": "<tg-emoji emoji-id='5294456308047563965'>🇳🇬</tg-emoji>",
    "TD": "<tg-emoji emoji-id='5291780728105753403'>🇹🇩</tg-emoji>",
    "CF": "<tg-emoji emoji-id='5294210571493724819'>🇨🇫</tg-emoji>",
    "CM": "<tg-emoji emoji-id='5291997306126626950'>🇨🇲</tg-emoji>",
    "CV": "<tg-emoji emoji-id='5292203503211535593'>🇨🇻</tg-emoji>",
    "ST": "<tg-emoji emoji-id='5292183188016222701'>🇸🇹</tg-emoji>",
    "GQ": "<tg-emoji emoji-id='5292170045416297012'>🇬🇶</tg-emoji>",
    "GA": "<tg-emoji emoji-id='5294321325815389139'>🇬🇦</tg-emoji>",
    "CG": "<tg-emoji emoji-id='5294035229453865597'>🇨🇬</tg-emoji>",
    "CD": "<tg-emoji emoji-id='5431703839122141424'>🇨🇩</tg-emoji>",
    "AO": "<tg-emoji emoji-id='5294516785482062829'>🇦🇴</tg-emoji>",
    "GW": "<tg-emoji emoji-id='5294409819321550432'>??🇼</tg-emoji>",
    "SC": "<tg-emoji emoji-id='5291891186074672309'>🇸🇨</tg-emoji>",
    "SD": "<tg-emoji emoji-id='5294177148058228060'>🇸🇩</tg-emoji>",
    "RW": "<tg-emoji emoji-id='5294191265615729158'>🇷🇼</tg-emoji>",
    "ET": "<tg-emoji emoji-id='5292245976143124155'>🇪🇹</tg-emoji>",
    "SO": "<tg-emoji emoji-id='5294058817414255960'>🇸🇴</tg-emoji>",
    "DJ": "<tg-emoji emoji-id='5294127214768468283'>🇩🇯</tg-emoji>",
    "KE": "<tg-emoji emoji-id='5292111852904416801'>🇰🇪</tg-emoji>",
    "TZ": "<tg-emoji emoji-id='5292146096678658977'>🇹🇿</tg-emoji>",
    "UG": "<tg-emoji emoji-id='5294192317882716626'>🇺🇬</tg-emoji>",
    "BI": "<tg-emoji emoji-id='5294051631933967760'>🇧🇮</tg-emoji>",
    "MZ": "<tg-emoji emoji-id='5294086708931874940'>🇲🇿</tg-emoji>",
    "ZM": "<tg-emoji emoji-id='5294100109229838880'>🇿🇲</tg-emoji>",
    "MG": "<tg-emoji emoji-id='5291991568050312348'>🇲🇬</tg-emoji>",
    "RE": "<tg-emoji emoji-id='5420322107068267129'>🇷🇪</tg-emoji>",
    "ZW": "<tg-emoji emoji-id='5294422158762592930'>🇿🇼</tg-emoji>",
    "NA": "<tg-emoji emoji-id='5292021761670404922'>🇳🇦</tg-emoji>",
    "MW": "<tg-emoji emoji-id='5294241881805312589'>🇲🇼</tg-emoji>",
    "LS": "<tg-emoji emoji-id='5292040693886247604'>🇱🇸</tg-emoji>",
    "BW": "<tg-emoji emoji-id='5294026179957772585'>🇧🇼</tg-emoji>",
    "SZ": "<tg-emoji emoji-id='5294312482477724867'>🇸🇿</tg-emoji>",
    "KM": "<tg-emoji emoji-id='5294351381996521508'>🇰🇲</tg-emoji>",
    "SH": "<tg-emoji emoji-id='5454076894997659542'>🇸🇭</tg-emoji>",
    "ER": "<tg-emoji emoji-id='5291922054004625949'>🇪🇷</tg-emoji>",
    "AW": "<tg-emoji emoji-id='5294007002928798927'>🇦🇼</tg-emoji>",
    "FO": "<tg-emoji emoji-id='5280985770188885026'>🇫🇴</tg-emoji>",
    "GL": "<tg-emoji emoji-id='5292014752283774878'>🇬🇱</tg-emoji>",
    "GI": "<tg-emoji emoji-id='5292055799286224027'>🇬🇮</tg-emoji>",
    "PT": "<tg-emoji emoji-id='5294436555492973610'>🇵🇹</tg-emoji>",
    "LU": "<tg-emoji emoji-id='5294423709245787718'>🇱🇺</tg-emoji>",
    "IE": "<tg-emoji emoji-id='5294471971793293647'>🇮🇪</tg-emoji>",
    "IS": "<tg-emoji emoji-id='5294354358408859664'>🇮🇸</tg-emoji>",
    "AL": "<tg-emoji emoji-id='5294202819077756005'>🇦🇱</tg-emoji>",
    "MT": "<tg-emoji emoji-id='5294532213004588353'>🇲🇹</tg-emoji>",
    "CY": "<tg-emoji emoji-id='5294062721539526918'>🇨🇾</tg-emoji>",
    "FI": "<tg-emoji emoji-id='5294049961191690629'>🇫🇮</tg-emoji>",
    "BG": "<tg-emoji emoji-id='5294308947719640437'>🇧🇬</tg-emoji>",
    "LT": "<tg-emoji emoji-id='5294343084119708700'>🇱🇹</tg-emoji>",
    "LV": "<tg-emoji emoji-id='5292236016113966127'>🇱🇻</tg-emoji>",
    "EE": "<tg-emoji emoji-id='5291951143818123103'>🇪🇪</tg-emoji>",
    "MD": "<tg-emoji emoji-id='5294158486425325375'>🇲🇩</tg-emoji>",
    "AM": "<tg-emoji emoji-id='5291978717508164018'>🇦🇲</tg-emoji>",
    "BY": "<tg-emoji emoji-id='5294134426018536120'>🇧🇾</tg-emoji>",
    "AD": "<tg-emoji emoji-id='5294215205763434181'>🇦🇩</tg-emoji>",
    "MC": "<tg-emoji emoji-id='5294378161117614233'>🇲🇨</tg-emoji>",
    "SM": "<tg-emoji emoji-id='5292147350809106831'>🇸🇲</tg-emoji>",
    "UA": "<tg-emoji emoji-id='5294263837678131580'>🇺🇦</tg-emoji>",
    "RS": "<tg-emoji emoji-id='5294458584380230360'>🇷🇸</tg-emoji>",
    "ME": "<tg-emoji emoji-id='5976333948844776590'>🇲🇪</tg-emoji>",
    "XK": "<tg-emoji emoji-id='5433884162090088194'>🇽🇰</tg-emoji>",
    "HR": "<tg-emoji emoji-id='5291999676948569127'>🇭🇷</tg-emoji>",
    "SI": "<tg-emoji emoji-id='5294279359689938006'>🇸🇮</tg-emoji>",
    "BA": "<tg-emoji emoji-id='5433991338703991663'>🇧🇦</tg-emoji>",
    "MK": "<tg-emoji emoji-id='5294023611567332075'>🇲🇰</tg-emoji>",
    "CZ": "<tg-emoji emoji-id='5294242852467923382'>🇨🇿</tg-emoji>",
    "SK": "<tg-emoji emoji-id='5294538440707166931'>🇸🇰</tg-emoji>",
    "LI": "<tg-emoji emoji-id='5292048742654957785'>🇱🇮</tg-emoji>",
    "FK": "<tg-emoji emoji-id='5454214681843481342'>🇫🇰</tg-emoji>",
    "BZ": "<tg-emoji emoji-id='5294171848068584842'>🇧🇿</tg-emoji>",
    "GT": "<tg-emoji emoji-id='5294336633078831209'>🇬🇹</tg-emoji>",
    "SV": "<tg-emoji emoji-id='5294337307388695687'>🇸🇻</tg-emoji>",
    "HN": "<tg-emoji emoji-id='5291901034434682297'>🇭🇳</tg-emoji>",
    "NI": "<tg-emoji emoji-id='5294240825243358100'>🇳🇮</tg-emoji>",
    "CR": "<tg-emoji emoji-id='5292063805105263554'>🇨🇷</tg-emoji>",
    "PA": "<tg-emoji emoji-id='5291959935616178405'>🇵🇦</tg-emoji>",
    "PM": "<tg-emoji emoji-id='5231258308123313128'>🇵🇲</tg-emoji>",
    "HT": "<tg-emoji emoji-id='5292045130587462814'>🇭🇹</tg-emoji>",
    "GP": "<tg-emoji emoji-id='5467664243081886165'>🇬🇵</tg-emoji>",
    "BO": "<tg-emoji emoji-id='5294201479047957700'>🇧🇴</tg-emoji>",
    "GY": "<tg-emoji emoji-id='5292062692708736193'>🇬🇾</tg-emoji>",
    "EC": "<tg-emoji emoji-id='5292083733753517221'>🇪🇨</tg-emoji>",
    "GF": "<tg-emoji emoji-id='5433979415874779870'>🇬🇫</tg-emoji>",
    "PY": "<tg-emoji emoji-id='5294525611639852679'>🇵🇾</tg-emoji>",
    "MQ": "<tg-emoji emoji-id='5976284878843418502'>🇲🇶</tg-emoji>",
    "SR": "<tg-emoji emoji-id='5294396668131692138'>🇸🇷</tg-emoji>",
    "UY": "<tg-emoji emoji-id='5291928449210932974'>🇺🇾</tg-emoji>",
    "CW": "<tg-emoji emoji-id='5233622988267472134'>🇨🇼</tg-emoji>",
    "TL": "<tg-emoji emoji-id='5433629779767081651'>🇹🇱</tg-emoji>",
    "AQ": "<tg-emoji emoji-id='5222477234601732139'>🇦🇶</tg-emoji>",
    "BN": "<tg-emoji emoji-id='5292098293692650297'>🇧🇳</tg-emoji>",
    "NR": "<tg-emoji emoji-id='5294463274484521342'>🇳🇷</tg-emoji>",
    "PG": "<tg-emoji emoji-id='5291917995260533077'>🇵🇬</tg-emoji>",
    "TO": "<tg-emoji emoji-id='5294283689016973348'>🇹🇴</tg-emoji>",
    "SB": "<tg-emoji emoji-id='5294283890880433237'>🇸🇧</tg-emoji>",
    "VU": "<tg-emoji emoji-id='5294448585696368047'>🇻🇺</tg-emoji>",
    "FJ": "<tg-emoji emoji-id='5433640560134994324'>🇫🇯</tg-emoji>",
    "PW": "<tg-emoji emoji-id='5433852121634060293'>🇵🇼</tg-emoji>",
    "WF": "<tg-emoji emoji-id='5231000034559934302'>🇼🇫</tg-emoji>",
    "CK": "<tg-emoji emoji-id='5292098684534675100'>🇨🇰</tg-emoji>",
    "NU": "<tg-emoji emoji-id='5294471336138134209'>🇳🇺</tg-emoji>",
    "WS": "<tg-emoji emoji-id='5433613703704490463'>🇼🇸</tg-emoji>",
    "KI": "<tg-emoji emoji-id='5294538934628405146'>🇰🇮</tg-emoji>",
    "NC": "<tg-emoji emoji-id='5233223766762338378'>🇳🇨</tg-emoji>",
    "TV": "<tg-emoji emoji-id='5433684690923961019'>🇹🇻</tg-emoji>",
    "PF": "<tg-emoji emoji-id='5467450310760874001'>🇵🇫</tg-emoji>",
    "TK": "<tg-emoji emoji-id='5231066898610798438'>🇹🇰</tg-emoji>",
    "FM": "<tg-emoji emoji-id='5291838156113470124'>🇫🇲</tg-emoji>",
    "MH": "<tg-emoji emoji-id='5294180730060954484'>🇲🇭</tg-emoji>",
    "KP": "<tg-emoji emoji-id='5294193812531333564'>🇰🇵</tg-emoji>",
    "HK": "<tg-emoji emoji-id='5292166459118606932'>🇭🇰</tg-emoji>",
    "MO": "<tg-emoji emoji-id='5420505321783179067'>🇲🇴</tg-emoji>",
    "KH": "<tg-emoji emoji-id='5294225191562400452'>🇰🇭</tg-emoji>",
    "LA": "<tg-emoji emoji-id='5291981530711746037'>🇱🇦</tg-emoji>",
    "BD": "<tg-emoji emoji-id='5291824687096027834'>🇧🇩</tg-emoji>",
    "TW": "<tg-emoji emoji-id='5294095745543069603'>🇹🇼</tg-emoji>",
    "MV": "<tg-emoji emoji-id='5292004203844097218'>🇲🇻</tg-emoji>",
    "LB": "<tg-emoji emoji-id='5294193108156699621'>🇱🇧</tg-emoji>",
    "JO": "<tg-emoji emoji-id='5291988613112814801'>🇯🇴</tg-emoji>",
    "SY": "<tg-emoji emoji-id='5294013428199869487'>🇸🇾</tg-emoji>",
    "IQ": "<tg-emoji emoji-id='5294325010897327367'>🇮🇶</tg-emoji>",
    "KW": "<tg-emoji emoji-id='5292066437920218075'>🇰🇼</tg-emoji>",
    "SA": "<tg-emoji emoji-id='5294163983983463099'>🇸🇦</tg-emoji>",
    "YE": "<tg-emoji emoji-id='5294058972033076492'>🇾🇪</tg-emoji>",
    "OM": "<tg-emoji emoji-id='5291813666209946812'>🇴🇲</tg-emoji>",
    "PS": "<tg-emoji emoji-id='5294289826525238172'>🇵🇸</tg-emoji>",
    "AE": "<tg-emoji emoji-id='5294314831824835370'>🇦🇪</tg-emoji>",
    "IL": "<tg-emoji emoji-id='5294069056616289553'>🇮🇱</tg-emoji>",
    "BH": "<tg-emoji emoji-id='5294108398516720753'>🇧??</tg-emoji>",
    "QA": "<tg-emoji emoji-id='5292166360334357676'>🇶🇦</tg-emoji>",
    "BT": "<tg-emoji emoji-id='5294121983498277263'>🇧🇹</tg-emoji>",
    "MN": "<tg-emoji emoji-id='5294316532631883496'>🇲🇳</tg-emoji>",
    "NP": "<tg-emoji emoji-id='5294458756178924088'>🇳🇵</tg-emoji>",
    "TJ": "<tg-emoji emoji-id='5294120269806328883'>🇹🇯</tg-emoji>",
    "TM": "<tg-emoji emoji-id='5294098958178603764'>🇹🇲</tg-emoji>",
    "AZ": "<tg-emoji emoji-id='5294323533428579078'>🇦🇿</tg-emoji>",
    "GE": "<tg-emoji emoji-id='5294349389131697267'>🇬🇪</tg-emoji>",
    "KG": "<tg-emoji emoji-id='5292091954320922577'>🇰🇬</tg-emoji>",
    "UZ": "<tg-emoji emoji-id='5294217645304864345'>🇺🇿</tg-emoji>",
    "KZ": "<tg-emoji emoji-id='5294227175837290463'>🇰🇿</tg-emoji>",
    "CA": "<tg-emoji emoji-id='5292290347450259214'>🇨🇦</tg-emoji>",
}

def get_flag(country_code):
    if not country_code: return "🌍"
    code = country_code.upper()
    if code in SPECIAL_FLAGS:
        return SPECIAL_FLAGS[code]
    return ''.join([chr(0x1F1E6 + ord(c) - ord('A')) for c in code])

def extract_tg_emoji_id(flag_str):
    import re as _re
    m = _re.search(r"emoji-id='(\d+)'", str(flag_str))
    return m.group(1) if m else None

def extract_plain_emoji(flag_str):
    """Extract the plain Unicode emoji from a tg-emoji tag or return as-is"""
    import re as _re
    # Match the emoji character inside the tg-emoji tag
    m = _re.search(r'<tg-emoji[^>]*>(.+?)</tg-emoji>', str(flag_str))
    if m:
        return m.group(1)
    return str(flag_str)


def detect_country_from_number(number, user_id=None):
    try:
        s = str(number).strip()
        if not s.startswith('+'):
            s = '+' + s
        
       
        try:
            parsed = phonenumbers.parse(s)
        except phonenumbers.NumberParseException:
            
            parsed = phonenumbers.parse(s + "00000000")
            
        region = phonenumbers.region_code_for_number(parsed)
        if not region:
            return "Unknown", "🌍", "UN"
        
        lang = get_user_language(user_id) if user_id else "ar"
        
       
        country_name = geocoder.description_for_number(parsed, lang)
        
       
        if not country_name or country_name == "Unknown":
            try:
                py_country = pycountry.countries.get(alpha_2=region)
                if py_country:
                    
                    country_name = py_country.name
            except:
                pass

       
        if not country_name or country_name == "Unknown":
            country_name = geocoder.description_for_number(parsed, "en")
            
        if not country_name or country_name == "Unknown":
            country_name = region

        # بدّل كازاخستان بـ روسيا في الاسم والعلم
        if region == "KZ":
            country_name = "روسيا" if lang == "ar" else "Russia"
            region = "RU"
        flag = get_flag(region)
        return country_name, flag, region
    except Exception as e:
        print(f"Error detecting country: {e}")
        return "Unknown", "🌍", "UN"


def detect_service(text, source_addr=None):
    if not text:
        return "Unknown 🌐"
    t = text.lower()
    source_lower = source_addr.lower() if source_addr else ""
    
   
    if any(k in t for k in ["whatsapp", "واتساب", "واتس"]):
        return "<tg-emoji emoji-id='5233354831984353090'>📞</tg-emoji>"
    if any(k in t for k in ["telegram", "تيليجرام", "تلجرام"]):
        return "<tg-emoji emoji-id='5330237710655306682'>👉</tg-emoji>"
    if any(k in t for k in ["facebook", "فيسبوك", "meta"]):
        return "<tg-emoji emoji-id='5323261730283863478'>📱</tg-emoji>"
    if any(k in t for k in ["instagram", "انستقرام", "انستا"]):
        return "<tg-emoji emoji-id='6055534429978238683'>📱</tg-emoji>"
    if any(k in t for k in ["tiktok", "تيك توك", "تيكتوك"]):
        return "<tg-emoji emoji-id='5327982530702359565'>📱</tg-emoji>"
    if any(k in t for k in ["google", "جوجل", "gmail"]):
        return "<tg-emoji emoji-id='5359758030198031389'>📱</tg-emoji>"
    if any(k in t for k in ["imo", "ايمو"]):
        return "<tg-emoji emoji-id='6300798614725727117'>📱</tg-emoji>"
    if any(k in t for k in ["viber", "فايبر"]):
        return "VB"
    if any(k in t for k in ["snapchat", "سناب"]):
        return "<tg-emoji emoji-id='5330248916224983855'>📱</tg-emoji>"

    services = {
        "whatsapp": "<tg-emoji emoji-id='5233354831984353090'>📞</tg-emoji>",
        "واتساب": "<tg-emoji emoji-id='5233354831984353090'>📞</tg-emoji>",
        "واتس": "<tg-emoji emoji-id='5233354831984353090'>📞</tg-emoji>",
        "facebook": "<tg-emoji emoji-id='5323261730283863478'>📱</tg-emoji>",
        "فيسبوك": "<tg-emoji emoji-id='5323261730283863478'>📱</tg-emoji>",
        "meta": "<tg-emoji emoji-id='5323261730283863478'>📱</tg-emoji>",
        "instagram": "<tg-emoji emoji-id='6055534429978238683'>📱</tg-emoji>",
        "انستقرام": "<tg-emoji emoji-id='6055534429978238683'>📱</tg-emoji>",
        "انستا": "<tg-emoji emoji-id='6055534429978238683'>📱</tg-emoji>",
        "telegram": "<tg-emoji emoji-id='5330237710655306682'>📱</tg-emoji>",
        "تيليجرام": "<tg-emoji emoji-id='5330237710655306682'>📱</tg-emoji>",
        "تلجرام": "<tg-emoji emoji-id='5330237710655306682'>📱</tg-emoji>",
        "twitter": "<tg-emoji emoji-id='5393608179286297620'>📱</tg-emoji>",
        "تويتر": "<tg-emoji emoji-id='5393608179286297620'>📱</tg-emoji>",
        "x.com": "<tg-emoji emoji-id='5393608179286297620'>📱</tg-emoji>",
        "snapchat": "<tg-emoji emoji-id='5330248916224983855'>📱</tg-emoji>",
        "سناب": "<tg-emoji emoji-id='5330248916224983855'>📱</tg-emoji>",
        "tiktok": "<tg-emoji emoji-id='5327982530702359565'>📱</tg-emoji>",
        "تيك توك": "<tg-emoji emoji-id='5327982530702359565'>📱</tg-emoji>",
        "google": "<tg-emoji emoji-id='5359758030198031389'>📱</tg-emoji>",
        "جوجل": "<tg-emoji emoji-id='5359758030198031389'>📱</tg-emoji>",
        "gmail": "<tg-emoji emoji-id='5359758030198031389'>📱</tg-emoji>",
        "linkedin": "LN",
        "لينكد": "LN",
        "discord": "DC",
        "ديسكورد": "DC",
        "uber": "UB",
        "bolt": "BT",
        "careem": "CR",
        "amazon": "<tg-emoji emoji-id='5346056560537779652'>📱</tg-emoji>",
        "netflix": "<tg-emoji emoji-id='5318911503938634641'>📱</tg-emoji>",
        "spotify": "SP",
        "apple": "<tg-emoji emoji-id='6269378983335303174'>📱</tg-emoji>",
        "microsoft": "<tg-emoji emoji-id='5370857634440170316'>📱</tg-emoji>",
        "paypal": "<tg-emoji emoji-id='5364111181415996352'>📱</tg-emoji>",
        "visa": "<tg-emoji emoji-id='5364075889669718872'>📱</tg-emoji>",
        "mastercard": "<tg-emoji emoji-id='5364036341610858181'>📱</tg-emoji>",
        "imo": "<tg-emoji emoji-id='6300798614725727117'>📱</tg-emoji>",
        "ايمو": "<tg-emoji emoji-id='6300798614725727117'>📱</tg-emoji>",
        "youtube": "<tg-emoji emoji-id='5334681713316479679'>📱</tg-emoji>",
        "يوتيوب": "<tg-emoji emoji-id='5334681713316479679'>📱</tg-emoji>",
        "binance": "BN",
        "coinbase": "CB",
    }

    for keyword, service in services.items():
        if keyword in t:
            return service
    
    for keyword, service in services.items():
        if keyword in source_lower:
            return service

    if source_addr and source_addr.strip():
        cleaned_source = source_addr.replace('#', '').strip()
        if cleaned_source:
            return cleaned_source.upper()
    return "Unknown 🌐"

def get_country_flags(country_name):
    # Map Arabic/English country names to ISO2 codes
    name_to_iso = {
        "مصر": "EG", "Egypt": "EG",
        "السعودية": "SA", "Saudi Arabia": "SA",
        "ليبيا": "LY", "Libya": "LY",
        "الجزائر": "DZ", "Algeria": "DZ",
        "المغرب": "MA", "Morocco": "MA",
        "تونس": "TN", "Tunisia": "TN",
        "العراق": "IQ", "Iraq": "IQ",
        "الأردن": "JO", "Jordan": "JO",
        "فلسطين": "PS", "Palestine": "PS",
        "الإمارات": "AE", "UAE": "AE", "United Arab Emirates": "AE",
        "الكويت": "KW", "Kuwait": "KW",
        "قطر": "QA", "Qatar": "QA",
        "لبنان": "LB", "Lebanon": "LB",
        "سوريا": "SY", "Syria": "SY",
        "روسيا": "RU", "Russia": "RU", "Russian Federation": "RU",
        "أمريكا": "US", "USA": "US", "United States": "US", "United States of America": "US",
        "فرنسا": "FR", "France": "FR",
        "ألمانيا": "DE", "Germany": "DE",
        "تركيا": "TR", "Turkey": "TR", "Türkiye": "TR",
        "إندونيسيا": "ID", "Indonesia": "ID",
        "الهند": "IN", "India": "IN",
        "باكستان": "PK", "Pakistan": "PK",
        "بنغلاديش": "BD", "Bangladesh": "BD",
        "نيجيريا": "NG", "Nigeria": "NG",
        "الفلبين": "PH", "Philippines": "PH",
        "فيتنام": "VN", "Vietnam": "VN", "Viet Nam": "VN",
        "إثيوبيا": "ET", "Ethiopia": "ET",
        "المكسيك": "MX", "Mexico": "MX",
        "البرازيل": "BR", "Brazil": "BR",
        "إيران": "IR", "Iran": "IR", "Iran, Islamic Republic of": "IR",
        "تايلاند": "TH", "Thailand": "TH",
        "المملكة المتحدة": "GB", "United Kingdom": "GB", "UK": "GB",
        "إيطاليا": "IT", "Italy": "IT",
        "إسبانيا": "ES", "Spain": "ES",
        "كندا": "CA", "Canada": "CA",
        "أستراليا": "AU", "Australia": "AU",
        "الصين": "CN", "China": "CN",
        "اليابان": "JP", "Japan": "JP",
        "كوريا الجنوبية": "KR", "South Korea": "KR", "Korea, Republic of": "KR",
        "هولندا": "NL", "Netherlands": "NL",
        "بلجيكا": "BE", "Belgium": "BE",
        "السويد": "SE", "Sweden": "SE",
        "النرويج": "NO", "Norway": "NO",
        "الدنمارك": "DK", "Denmark": "DK",
        "بولندا": "PL", "Poland": "PL",
        "أوكرانيا": "UA", "Ukraine": "UA",
        "رومانيا": "RO", "Romania": "RO",
        "اليونان": "GR", "Greece": "GR",
        "البرتغال": "PT", "Portugal": "PT",
        "السودان": "SD", "Sudan": "SD",
        "اليمن": "YE", "Yemen": "YE",
        "عُمان": "OM", "Oman": "OM",
        "البحرين": "BH", "Bahrain": "BH",
        "أفغانستان": "AF", "Afghanistan": "AF",
        "كازاخستان": "KZ", "Kazakhstan": "KZ",
        "أوزبكستان": "UZ", "Uzbekistan": "UZ",
        "أذربيجان": "AZ", "Azerbaijan": "AZ",
        "جورجيا": "GE", "Georgia": "GE",
        "أرمينيا": "AM", "Armenia": "AM",
        "تايوان": "TW", "Taiwan": "TW",
        "هونغ كونغ": "HK", "Hong Kong": "HK",
        "سنغافورة": "SG", "Singapore": "SG",
        "ماليزيا": "MY", "Malaysia": "MY",
        "كينيا": "KE", "Kenya": "KE",
        "غانا": "GH", "Ghana": "GH",
        "تنزانيا": "TZ", "Tanzania": "TZ", "Tanzania, United Republic of": "TZ",
        "جنوب أفريقيا": "ZA", "South Africa": "ZA",
        "كولومبيا": "CO", "Colombia": "CO",
        "الأرجنتين": "AR", "Argentina": "AR",
        "بيرو": "PE", "Peru": "PE",
        "تشيلي": "CL", "Chile": "CL",
        "زامبيا": "ZM", "Zambia": "ZM",
        "قيرغيزستان": "KG", "Kyrgyzstan": "KG", "Kyrgyz Republic": "KG",
        "السنغال": "SN", "Senegal": "SN",
        "الكاميرون": "CM", "Cameroon": "CM", "Cameroun": "CM",
        "أنغولا": "AO", "Angola": "AO",
        "فنزويلا": "VE", "Venezuela": "VE", "Venezuela, Bolivarian Republic of": "VE",
        "الكونغو": "CG", "Congo": "CG",
        "Democratic Republic of the Congo": "CD", "Congo, The Democratic Republic of the": "CD",
        "Ivory Coast": "CI", "Côte d'Ivoire": "CI",
        "مزامبيق": "MZ", "Mozambique": "MZ",
        "أوغندا": "UG", "Uganda": "UG",
        "مدغشقر": "MG", "Madagascar": "MG",
        "ميانمار": "MM", "Myanmar": "MM",
        "نيبال": "NP", "Nepal": "NP",
        "سريلانكا": "LK", "Sri Lanka": "LK",
        "كمبوديا": "KH", "Cambodia": "KH",
        "لاوس": "LA", "Laos": "LA",
        "منغوليا": "MN", "Mongolia": "MN",
        "بيلاروسيا": "BY", "Belarus": "BY",
        "صربيا": "RS", "Serbia": "RS",
        "كرواتيا": "HR", "Croatia": "HR",
        "بلغاريا": "BG", "Bulgaria": "BG",
        "هنغاريا": "HU", "Hungary": "HU",
        "Czech Republic": "CZ", "Czechia": "CZ",
        "سلوفاكيا": "SK", "Slovakia": "SK",
        "النمسا": "AT", "Austria": "AT",
        "سويسرا": "CH", "Switzerland": "CH",
        "فنلندا": "FI", "Finland": "FI",
        "إسرائيل": "IL", "Israel": "IL",
        "بوليفيا": "BO", "Bolivia": "BO", "Bolivia, Plurinational State of": "BO",
        "الإكوادور": "EC", "Ecuador": "EC",
        "باراغواي": "PY", "Paraguay": "PY",
        "أوروغواي": "UY", "Uruguay": "UY",
        "غواتيمالا": "GT", "Guatemala": "GT",
        "هندوراس": "HN", "Honduras": "HN",
        "السلفادور": "SV", "El Salvador": "SV",
        "نيكاراغوا": "NI", "Nicaragua": "NI",
        "كوبا": "CU", "Cuba": "CU",
        "هايتي": "HT", "Haiti": "HT",
        "Dominican Republic": "DO",
        "جامايكا": "JM", "Jamaica": "JM",
        "Trinidad and Tobago": "TT",
        "نيوزيلندا": "NZ", "New Zealand": "NZ",
        "Papua New Guinea": "PG",
        "طاجيكستان": "TJ", "Tajikistan": "TJ",
        "تركمانستان": "TM", "Turkmenistan": "TM",
        "NG": "NG",
    }
    # Try direct name → ISO2 → SPECIAL_FLAGS
    iso = name_to_iso.get(country_name)
    if iso and iso in SPECIAL_FLAGS:
        return SPECIAL_FLAGS[iso]
    # Fallback: try pycountry to get ISO2 code
    try:
        import pycountry
        c = pycountry.countries.get(name=country_name)
        if not c:
            results = pycountry.countries.search_fuzzy(country_name)
            c = results[0] if results else None
        if c:
            code = c.alpha_2.upper()
            if code in SPECIAL_FLAGS:
                return SPECIAL_FLAGS[code]
            # Plain unicode flag as last resort
            flag_emoji = "".join(chr(0x1F1E6 + ord(ch) - ord('A')) for ch in code)
            return flag_emoji
    except Exception:
        pass
    return "🌍"

def detect_country_code_from_file(file_path):
   
    try:
        prefixes = {}
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            lines = f.readlines()
            
        for line in lines:
            line = line.strip()
            if not line: continue
            first_part = line.split()[0] if line.split() else line
            digits = ''.join(c for c in first_part if c.isdigit())
            
            if len(digits) >= 8:
               
                for i in range(1, 4):
                    prefix = digits[:i]
                    prefixes[prefix] = prefixes.get(prefix, 0) + 1
        
        if not prefixes:
            return None
            
        
        sorted_prefixes = sorted(prefixes.items(), key=lambda x: (x[1], len(x[0])), reverse=True)
        return sorted_prefixes[0][0] 
    except Exception as e:
        print(f"Error detecting country code: {e}")
        return None

def clean_and_filter_numbers(file_path, country_code):
    
    cleaned_numbers = []
    total_lines = 0
    rejected_lines = 0

    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()

        for line in lines:
            line = line.strip()
            if not line:
                continue

            total_lines += 1

            parts = re.split(r'\s+', line)
            if not parts:
                rejected_lines += 1
                continue

            first_part = parts[0].strip()
            digits = re.sub(r'\D', '', first_part)

            if not digits:
                rejected_lines += 1
                continue

            if digits.startswith(country_code):
                cleaned_numbers.append(digits)
            else:
                rejected_lines += 1

        with open(file_path, 'w', encoding='utf-8') as f:
            for number in cleaned_numbers:
                f.write(number + '\n')

        return (len(cleaned_numbers), total_lines, rejected_lines)

    except Exception as e:
        print(f"❌ خطأ في تنظيف الملف: {e}")
        return (0, 0, 0)


def load_bot_settings():
    import json as _j
    try:
        with open("bot_settings.json","r") as f: return _j.load(f)
    except: return {}

def save_bot_settings(s):
    import json as _j
    try:
        with open("bot_settings.json","w") as f: _j.dump(s, f, ensure_ascii=False)
    except: pass


# ═══════════════════════════════════════════════════════════════════════
#  ⌨️ أشكال الكيبورد الأرضي (الأدمن بيختار من «⌨️ تغيير شكل الكيبورد»)
#   كل زرار: (المفتاح, الوظيفة, اسمه إنجليزي, اسمه عربي, لونه الافتراضي, الإيموجي المميز)
#   ⚠️ أرقام الإيموجي دي من الموجودة في البوت — لو عايز نفس اللي في الصور بالظبط
#      ابعت الـ ID وحطه مكان الرقم هنا.
# ═══════════════════════════════════════════════════════════════════════
KB_LAYOUTS = {
    "l1": {"name": "الكيبورد (8 أزرار)", "rows": [
        [("get",      "get",      "GET NUMBER",    "احصل على رقم",   "success", "5411604122321302582"),
         ("search",   "search",   "Search Number", "ابحث عن رقم",    "success", "5453965363286925977")],
        [("live",     "live",     "TRAFFIC",       "حركة المرور",    "danger",  "5350757900459470272"),
         ("twofa",    "twofa",    "2FA ONLINE",    "كود 2FA",        "success", "5472308992514464048")],
        [("balance",  "balance",  "MY BALANCE",    "رصيدي",          "success", "5188540541922480562"),
         ("refer",    "refer",    "REFER & EARN",  "الإحالة والربح", "danger",  "5372926953978341366")],
        [("support",  "support",  "SUPPORT",       "الدعم",          "success", "5866245669236249793"),
         ("language", "language", "LANGUAGE",      "اللغة",          "success", "5447410659077661506")],
    ]},
}

# ترجمة أزرار الكيبورد للبنغالي والأردو (لكل زرار: bn, ur, الوظيفة)
KB_SLOT_TR = {
    "get":      ("নম্বর নিন",            "نمبر حاصل کریں",        "get"),
    "search":   ("নম্বর খুঁজুন",          "نمبر تلاش کریں",        "search"),
    "live":     ("লাইভ ট্রাফিক",          "لائیو ٹریفک",           "live"),
    "twofa":    ("2FA কোড",              "2FA کوڈ",               "twofa"),
    "balance":  ("আমার ব্যালেন্স",         "میرا بیلنس",            "balance"),
    "refer":    ("রেফার করে আয়",          "ریفر کریں اور کمائیں",   "refer"),
    "support":  ("সাপোর্ট",               "سپورٹ",                 "support"),
    "language": ("ভাষা",                  "زبان",                  "language"),
}

KB_LAYOUT_ID = "l1"   # ⌨️ الكيبورد الوحيد في البوت (8 أزرار)

def get_kb_layout():
    return KB_LAYOUT_ID

def kb_layout_color_items(layout=None):
    """مفاتيح ألوان أزرار الشكل ده: {kb<شكل>_<زرار>: (الاسم, اللون الافتراضي)}"""
    layout = layout or get_kb_layout()
    rows = KB_LAYOUTS.get(layout, {}).get("rows")
    if not rows:
        return {}
    return {f"kb{layout[1:]}_{b[0]}": (f"⌨️ {b[2]}", b[4]) for row in rows for b in row}

def kb_label_actions():
    """كل أسماء أزرار الأشكال الجديدة (عربي/إنجليزي) → الوظيفة"""
    out = {}
    for lay in KB_LAYOUTS.values():
        for row in (lay.get("rows") or []):
            for b in row:
                out[b[2]] = b[1]
                out[b[3]] = b[1]
    for _bn, _ur, _act in KB_SLOT_TR.values():   # بنغالي / أردو
        out[_bn] = _act
        out[_ur] = _act
    return out

def _build_layout_keyboard(layout, user_id, markup, KeyboardButton):
    lang = get_lang4(user_id)
    for row in KB_LAYOUTS[layout]["rows"]:
        btns = []
        for slot, _act, en, ar, _dc, eid in row:
            if lang == "ar":
                txt = ar
            elif lang in ("bn", "ur") and slot in KB_SLOT_TR:
                txt = KB_SLOT_TR[slot][0 if lang == "bn" else 1]
            else:
                txt = en
            try:
                btns.append(KeyboardButton(txt, icon_custom_emoji_id=eid,
                                           **_xc_style(f"kb{layout[1:]}_{slot}")))
            except Exception:
                btns.append(KeyboardButton(txt))
        markup.row(*btns)
    if user_id and is_admin(user_id):   # زر Admin Panel للأدمن فقط
        markup.row(KeyboardButton("🦅 Admin Panel 🦅"))
    return markup


def get_main_reply_keyboard(user_id=None):

    from telebot.types import ReplyKeyboardMarkup, KeyboardButton

    markup = ReplyKeyboardMarkup(
        resize_keyboard=True,
        row_width=2,
        input_field_placeholder="Tg"
    )

    # ⌨️ الكيبورد الوحيد: 8 أزرار
    try:
        return _build_layout_keyboard(KB_LAYOUT_ID, user_id, markup, KeyboardButton)
    except Exception as _ke:
        print(f"⚠️ keyboard layout error: {_ke}")
    # احتياطي: نفس الأزرار من غير ألوان وإيموجي
    markup = ReplyKeyboardMarkup(resize_keyboard=True, row_width=2, input_field_placeholder="Tg")
    _ar = get_lang4(user_id) == "ar"
    for row in KB_LAYOUTS[KB_LAYOUT_ID]["rows"]:
        markup.row(*[KeyboardButton(b[3] if _ar else b[2]) for b in row])
    if user_id and is_admin(user_id):
        markup.row(KeyboardButton("🦅 Admin Panel 🦅"))
    return markup


def get_mody_welcome_msg(user_obj, lang="en"):
    # استخراج الاسم من user_obj
    if isinstance(user_obj, str):
        raw_name = user_obj if user_obj.strip() not in [".", "", "None"] else "User"
    elif not user_obj:
        raw_name = "User"
    else:
        first_name = getattr(user_obj, 'first_name', None)
        last_name  = getattr(user_obj, 'last_name', None)
        username   = getattr(user_obj, 'username', None)
        if first_name and first_name.strip() not in [".", "", "None"]:
            raw_name = first_name
            if last_name and last_name.strip() not in [".", "", "None"]:
                raw_name = f"{first_name} {last_name}"
        elif username:
            raw_name = username
        else:
            raw_name = "User"

    # تحويل الاسم لـ bold Unicode (A-Z, a-z, spaces فقط)
    _bold_map = {
        'A':'𝐀','B':'𝐁','C':'𝐂','D':'𝐃','E':'𝐄','F':'𝐅','G':'𝐆','H':'𝐇',
        'I':'𝐈','J':'𝐉','K':'𝐊','L':'𝐋','M':'𝐌','N':'𝐍','O':'𝐎','P':'𝐏',
        'Q':'𝐐','R':'𝐑','S':'𝐒','T':'𝐓','U':'𝐔','V':'𝐕','W':'𝐖','X':'𝐗',
        'Y':'𝐘','Z':'𝐙',
        'a':'𝐚','b':'𝐛','c':'𝐜','d':'𝐝','e':'𝐞','f':'𝐟','g':'𝐠','h':'𝐡',
        'i':'𝐢','j':'𝐣','k':'𝐤','l':'𝐥','m':'𝐦','n':'𝐧','o':'𝐨','p':'𝐩',
        'q':'𝐪','r':'𝐫','s':'𝐬','t':'𝐭','u':'𝐮','v':'𝐯','w':'𝐰','x':'𝐱',
        'y':'𝐲','z':'𝐳',
    }
    bold_name = "".join(_bold_map.get(c, c) for c in raw_name)

    # رسالة الترحيب حسب اللغة
    if lang == "ar":
        return (
            f"<tg-emoji emoji-id='4958832114540741368'>👋</tg-emoji> <b>مرحباً بعودتك، {bold_name}!</b>\n\n"
            f"<tg-emoji emoji-id='5785129748652891874'>🚀</tg-emoji> جاهز للحصول على أرقام؟ اختر خياراً:"
        )
    elif lang == "bn":
        return (
            f"<tg-emoji emoji-id='4958832114540741368'>👋</tg-emoji> <b>স্বাগতম, {bold_name}!</b>\n\n"
            f"<tg-emoji emoji-id='5785129748652891874'>🚀</tg-emoji> নম্বর নিতে প্রস্তুত? একটি বিকল্প বেছে নিন:"
        )
    elif lang == "id":
        return (
            f"<tg-emoji emoji-id='4958832114540741368'>👋</tg-emoji> <b>Selamat datang kembali, {bold_name}!</b>\n\n"
            f"<tg-emoji emoji-id='5785129748652891874'>🚀</tg-emoji> Siap mendapatkan nomor? Pilih opsi:"
        )
    elif lang == "hi":
        return (
            f"<tg-emoji emoji-id='4958832114540741368'>👋</tg-emoji> <b>वापस स्वागत है, {bold_name}!</b>\n\n"
            f"<tg-emoji emoji-id='5785129748652891874'>🚀</tg-emoji> नंबर लेने के लिए तैयार? एक विकल्प चुनें:"
        )
    elif lang == "ur":
        return (
            f"<tg-emoji emoji-id='4958832114540741368'>👋</tg-emoji> <b>خوش آمدید، {bold_name}!</b>\n\n"
            f"<tg-emoji emoji-id='5785129748652891874'>🚀</tg-emoji> نمبر لینے کے لیے تیار ہیں؟ ایک آپشن منتخب کریں:"
        )
    elif lang == "es":
        return (
            f"<tg-emoji emoji-id='4958832114540741368'>👋</tg-emoji> <b>Bienvenido de nuevo, {bold_name}!</b>\n\n"
            f"<tg-emoji emoji-id='5785129748652891874'>🚀</tg-emoji> ¿Listo para obtener números? Selecciona una opción:"
        )
    else:
        # EN (default) + ru + any other
        return (
            f"<tg-emoji emoji-id='4958832114540741368'>👋</tg-emoji> <b>Welcome back, {bold_name}!</b>\n\n"
            f"<tg-emoji emoji-id='5785129748652891874'>🚀</tg-emoji> Ready to get numbers? Select an option:"
        )

MODY_WELCOME_MSG = get_mody_welcome_msg("User")

MODY_WELCOME_MSG = get_mody_welcome_msg("User")


def get_country_btn_color(cid=None):
    s = load_bot_settings()
    # 🖌 لون الدولة دي لوحدها من «تلوين الإضافات الجديدة» (أولوية أولى)
    _one = (s.get("extra_country_colors") or {}).get(cid) if cid else None
    if _one in ("success", "primary", "danger", "default"):
        return _one   # "default" = أسود (من غير لون)
    # 🖌 لو متحدد لون لكل الدول من «تلوين الإضافات الجديدة» → هو اللي يمشي
    _all = (s.get("extra_colors") or {}).get("country_btns")
    if _all in ("success", "primary", "danger"):
        return _all
    if _all == "default":
        return None
    if cid and "country_colors" in s and cid in s["country_colors"]:
        c = s["country_colors"][cid]
        return c if c != "none" else None
    c = s.get("country_btn_color","success")
    return c if c != "none" else None

def get_country_btn_layout():
    settings = load_bot_settings()
    # قائمة الدول تكون عمودية دائمًا: زر دولة واحد في كل صف.
    if settings.get("country_btn_layout") != "single":
        settings["country_btn_layout"] = "single"
        save_bot_settings(settings)
    return "single"

def get_country_btn_columns():
    return {"single": 1, "double": 2, "triple": 3}.get(get_country_btn_layout(), 1)

def get_platforms_list(user_id=None):
    return get_country_buttons_all(user_id)

def load_platforms():
    """Load custom platforms from platforms.json"""
    try:
        if os.path.exists("platforms.json"):
            with open("platforms.json", "r", encoding="utf-8") as f:
                return json.load(f)
    except:
        pass
    return {}

PLATFORM_WELCOME_FILE = "platform_welcome.json"
BACK_BTN_SETTINGS_FILE = "back_btn_settings.json"

def load_platform_welcome():
    """Load per-platform welcome messages"""
    try:
        if os.path.exists(PLATFORM_WELCOME_FILE):
            with open(PLATFORM_WELCOME_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
    except:
        pass
    return {}

def save_platform_welcome(data):
    with open(PLATFORM_WELCOME_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def load_back_btn_settings():
    """Load back button color settings"""
    try:
        if os.path.exists(BACK_BTN_SETTINGS_FILE):
            with open(BACK_BTN_SETTINGS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
    except:
        pass
    return {"color": None}

def save_back_btn_settings(data):
    with open(BACK_BTN_SETTINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)

def get_platform_welcome_msg(plt_name):
    """Get welcome message for a specific platform"""
    data = load_platform_welcome()
    entry = data.get(plt_name, {})
    return entry.get("message", ""), entry.get("emoji_id", "")


def get_platform_numbers_count(plt_name):
    """Count total numbers across all countries linked to this platform"""
    total = 0
    for cid, info in COUNTRIES.items():
        if plt_name in info.get("platforms", []):
            fname = info.get("file", "")
            if fname and os.path.exists(fname):
                try:
                    with open(fname, "r", encoding="utf-8") as f:
                        total += sum(1 for l in f if l.strip())
                except: pass
            else:
                total += info.get("numbers_count", 0)
    return total

_PLT_EMOJI_IDS_GLOBAL = {
    "whatsapp": "5138693920284214322", "facebook": "5323261730283863478", "telegram": "5136828508613379215",
    "instagram": "6055534429978238683", "twitter": "5330337435500951363", "tiktok": "5327982530702359565",
    "discord": "5325612636467903082", "gmail": "5303416490295304868", "imo": "6300798614725727117",
    "apple": "5947405256752107961", "snapchat": "5373026167722876724", "viber": "5282843764451195532",
    "youtube": "5348407822146225472", "spotify": "5346074681004801565", "linkedin": "5346024520081751155",
    "reddit": "5330321861949539755", "netflix": "5318911503938634641", "amazon": "5346056560537779652",
    "google": "5303416490295304868",
}

def platform_emoji_id(name):
    """emoji-id المميز للمنصة (من platforms.json أو القاموس المدمج) أو None"""
    nm = str(name or "").strip()
    if not nm:
        return None
    try:
        info = (load_platforms() or {}).get(nm) or {}
        eid = str(info.get("emoji_id") or "").strip()
        if eid.isdigit():
            return eid
    except Exception:
        pass
    low = nm.lower()
    if low in _PLT_EMOJI_IDS_GLOBAL:
        return _PLT_EMOJI_IDS_GLOBAL[low]
    for k, v in _PLT_EMOJI_IDS_GLOBAL.items():
        if k in low or low in k:
            return v
    return None

def platform_label_html(name, bold=True):
    """اسم المنصة + أيقونتها المميزة بجنبها (HTML)"""
    nm = html.escape(str(name or ""))
    eid = platform_emoji_id(name)
    txt = f"<b>{nm}</b>" if bold else nm
    return f"<tg-emoji emoji-id='{eid}'>📱</tg-emoji> {txt}" if eid else f"📱 {txt}"

def get_country_buttons_all(user_id=None):
    """Show platforms if any exist, else show countries directly"""
    platforms = load_platforms()
    
    # Emoji IDs للمنصات الرئيسية (زي الصورة)
    PLATFORM_EMOJI_IDS = {
        "whatsapp":  "5138693920284214322",
        "facebook":  "5323261730283863478",
        "telegram":  "5136828508613379215",
        "instagram": "6055534429978238683",
        "twitter":   "5330337435500951363",
        "tiktok":    "5327982530702359565",
        "discord":   "5325612636467903082",
        "gmail":     "5303416490295304868",
        "imo":       "6300798614725727117",
        "apple":     "5947405256752107961",
        "snapchat":  "5373026167722876724",
        "viber":     "5282843764451195532",
        "youtube":   "5348407822146225472",
        "spotify":   "5346074681004801565",
        "linkedin":  "5346024520081751155",
        "reddit":    "5330321861949539755",
        "netflix":   "5318911503938634641",
        "amazon":    "5346056560537779652",
        "google":    "5303416490295304868",
    }
    # أيقونات fallback نصية مع tg-emoji مميز
    PLATFORM_ICONS = {
        "WhatsApp":  "<tg-emoji emoji-id='5138693920284214322'>📱</tg-emoji> WhatsApp",
        "Facebook":  "<tg-emoji emoji-id='5323261730283863478'>📱</tg-emoji> Facebook",
        "Telegram":  "<tg-emoji emoji-id='5136828508613379215'>📱</tg-emoji> Telegram",
        "Instagram": "<tg-emoji emoji-id='6055534429978238683'>📱</tg-emoji> Instagram",
        "Twitter":   "<tg-emoji emoji-id='5330337435500951363'>📱</tg-emoji> Twitter",
        "TikTok":    "<tg-emoji emoji-id='5327982530702359565'>📱</tg-emoji> TikTok",
        "Discord":   "<tg-emoji emoji-id='5325612636467903082'>📱</tg-emoji> Discord",
        "Gmail":     "<tg-emoji emoji-id='5303416490295304868'>📱</tg-emoji> Gmail",
        "Imo":       "<tg-emoji emoji-id='6300798614725727117'>📱</tg-emoji> Imo",
        "IMO":       "<tg-emoji emoji-id='6300798614725727117'>📱</tg-emoji> IMO",
    }

    if platforms:
        s = load_bot_settings()
        rw = 1  # المنصات دايماً صف واحد زي الصورة
        markup = InlineKeyboardMarkup(row_width=1)
        plt_color = s.get("platform_btn_color") or "success"   # أخضر زي الصورة
        btns = []
        for plt_name, plt_info in platforms.items():
            # Count numbers for this platform
            count = get_platform_numbers_count(plt_name)
            # Hide platform if no numbers
            if count == 0:
                continue
            # استخدم emoji_id من platforms.json أو من القاموس المدمج (case-insensitive)
            eid = plt_info.get("emoji_id")
            if eid is not None:
                eid = str(eid).strip()
                if not eid.isdigit():
                    eid = None
            if not eid:
                eid = PLATFORM_EMOJI_IDS.get(plt_name.lower())
                if not eid:
                    # بحث جزئي
                    for k, v in PLATFORM_EMOJI_IDS.items():
                        if k in plt_name.lower() or plt_name.lower() in k:
                            eid = v
                            break
            platform_colors = s.get("platform_colors", {})
            per_color = platform_colors.get(plt_name)
            color_to_use = per_color if per_color and per_color != "none" else (plt_color if plt_color and plt_color != "none" else "success")
            # 🖌 لو متحدد لون لكل المنصات من «تلوين الإضافات الجديدة» → هو اللي يمشي
            _all_plt = (s.get("extra_colors") or {}).get("platform_btns")
            if _all_plt in ("success", "primary", "danger", "default"):
                color_to_use = _all_plt
            # 🖌 لون المنصة دي لوحدها (أولوية أولى)
            _one_plt = (s.get("extra_platform_colors") or {}).get(plt_name)
            if _one_plt in ("success", "primary", "danger", "default"):
                color_to_use = _one_plt
            btn_label = f"{plt_name} ({count})"   # WhatsApp (139405)
            _st = {"style": color_to_use} if color_to_use in ("success", "primary", "danger") else {}
            try:
                if eid:
                    btn = InlineKeyboardButton(
                        btn_label,
                        callback_data=f"show_plt_countries_{plt_name}",
                        icon_custom_emoji_id=eid,
                        **_st
                    )
                else:
                    btn = InlineKeyboardButton(
                        f"📱 {btn_label}",
                        callback_data=f"show_plt_countries_{plt_name}",
                        **_st
                    )
                btns.append(btn)
            except Exception as e:
                print(f"⚠️ platform btn error: {e}")
                btns.append(InlineKeyboardButton(f"📱 {plt_name}", callback_data=f"show_plt_countries_{plt_name}"))
        if not btns:
            # مفيش منصات بأرقام → عرض الدول مباشرة
            platforms = {}  # force fall-through to countries block below
        else:
            for b in btns:
                markup.add(b)
            return markup
    if not platforms:
        # لو مفيش منصات (أو كلهم فاضيين) → عرض الدول مباشرة
        # اتبع إعداد أماكن أزرار الدول، والافتراضي صف واحد.
        rw = get_country_btn_columns()
        markup = InlineKeyboardMarkup(row_width=rw)
        cbtns = []
        for cid, info in COUNTRIES.items():
            flag = info.get("flag","🌍")
            dname = info.get("display_name", cid)
            flag_eid = extract_tg_emoji_id(flag)
            price_text = f"{dname} - {format_activation_price(get_country_activation_reward(info))}/OTP"
            btn_text = f" {price_text}" if flag_eid else f"{extract_plain_emoji(flag)} {price_text}"
            color = get_country_btn_color(cid)
            try:
                kw = {"callback_data": f"direct_country_{cid}"}
                if flag_eid: kw["icon_custom_emoji_id"] = flag_eid
                if color in ("success", "primary", "danger"): kw["style"] = color
                cbtns.append(InlineKeyboardButton(btn_text, **kw))
            except:
                cbtns.append(InlineKeyboardButton(f"{extract_plain_emoji(flag)} {price_text}", callback_data=f"direct_country_{cid}"))
        for i in range(0, len(cbtns), rw):
            markup.add(*cbtns[i:i+rw])
        return markup if COUNTRIES else None


def get_welcome_text(user_id=None):
    """Get the welcome text shown above country/platform buttons - multilingual"""
    s = load_bot_settings()
    custom = s.get("custom_welcome_msg")
    if custom:
        return custom
    platforms = load_platforms()
    if platforms:
        lang = get_user_language(user_id) if user_id else "en"
        return f"<tg-emoji emoji-id='5447410659077661506'>🌐</tg-emoji> <b>{tr(user_id or 'en', 'plt_title')}</b>"
    return get_select_country_title(user_id)


def get_countries_for_platform(platform, user_id=None):
    
    lang = get_user_language(user_id)
    # استخدم نفس إعداد أماكن أزرار الدول في كل المنصات.
    rw = get_country_btn_columns()
    markup = InlineKeyboardMarkup(row_width=rw)
    buttons = []
    
    display_name_counts = {}
    total_counts = {}
    for info in COUNTRIES.values():
        if platform in info.get("platforms", []):
            dname = info.get("display_name")
            total_counts[dname] = total_counts.get(dname, 0) + 1

    btn_index = 0
    for cid, info in COUNTRIES.items():
        if platform in info.get("platforms", []):
            display_name = info.get("display_name", cid)
            flag = info.get("flag", "🌍")
            code = info.get("code", "")
            
            display_name_counts[display_name] = display_name_counts.get(display_name, 0) + 1
            entry_number = display_name_counts[display_name]
            
            label = f"{display_name}"
            if total_counts.get(display_name, 0) > 1:
                label += f" {entry_number}"
            label += f" - {format_activation_price(get_country_activation_reward(info))}/OTP"

            emoji_id = extract_tg_emoji_id(flag)
            if not emoji_id and code:
                fresh_flag = get_flag_for_country_code(code)
                emoji_id = extract_tg_emoji_id(fresh_flag)
            
            # تبادل بين أخضر وأزرق زي الصورة
            btn_color = "success" if btn_index % 2 == 0 else "primary"
            btn_index += 1
            
            try:
                if emoji_id:
                    btn = InlineKeyboardButton(label, callback_data=f"country_{cid}", icon_custom_emoji_id=emoji_id, style=btn_color)
                else:
                    btn = InlineKeyboardButton(f"{extract_plain_emoji(flag)} {label}", callback_data=f"country_{cid}", style=btn_color)
            except Exception:
                btn = InlineKeyboardButton(f"{extract_plain_emoji(flag)} {label}", callback_data=f"country_{cid}")
            buttons.append(btn)
    
    # إضافة كل دولة في صف مستقل بشكل صريح.
    for button in buttons:
        markup.add(button)
    
    # زر الرجوع للخدمات — أحمر (danger) وعرض كامل
    back_text = tr(user_id, "back_srv") if user_id else ("الرجوع للخدمات ←" if lang == "ar" else "← Back to Services")
    try:
        markup.add(InlineKeyboardButton(back_text, callback_data="choose_country",
                                        icon_custom_emoji_id="5321334093126842469", **_xc_style("back_services")))
    except:
        markup.add(InlineKeyboardButton(back_text, callback_data="choose_country"))
    return markup


def get_select_country_title(user_id=None):
    """رسالة اختر دولتك حسب اللغة"""
    lang = get_user_language(user_id) if user_id else "en"
    titles = {
        "en": "<tg-emoji emoji-id='5408935401442267103'>⚔️</tg-emoji><b>Select a Service:</b>",
        "ar": "<tg-emoji emoji-id='5408935401442267103'>⚔️</tg-emoji><b>اختر خدمة:</b>",
    }
    return titles.get(lang, titles["en"])

def get_country_buttons(user_id=None):
    return get_platforms_list(user_id)

def remove_numbers_from_file(country_id, numbers_to_remove):
    """Remove specific numbers from the country file permanently"""
    if country_id not in COUNTRIES:
        return
    fname = COUNTRIES[country_id].get("file","")
    if not fname or not os.path.exists(fname):
        return
    try:
        with open(fname,"r",encoding="utf-8") as f:
            all_lines = [l.strip() for l in f if l.strip()]
        remove_set = set(str(n).strip() for n in numbers_to_remove)
        remaining = [l for l in all_lines if l not in remove_set]
        with open(fname,"w",encoding="utf-8") as f:
            f.write("\n".join(remaining) + ("\n" if remaining else ""))
        COUNTRIES[country_id]["numbers_count"] = len(remaining)
        print(f"🗑 Removed {len(all_lines)-len(remaining)} numbers from {country_id}, {len(remaining)} left")
    except Exception as e:
        print(f"❌ Error removing numbers: {e}")

def remove_single_number_from_file(country_id, number):
    """Remove one number from country file after OTP received"""
    remove_numbers_from_file(country_id, [number])

def get_random_number(country_name):
    if country_name not in COUNTRIES:
        return None

    filename = COUNTRIES[country_name]["file"]

    if not os.path.exists(filename):
        return None

    with open(filename, "r", encoding="utf-8") as f:
        numbers = [line.strip() for line in f if line.strip()]

    if not numbers:
        return None

    return random.choice(numbers)

def create_message_buttons(user_id=None):
    user_id = user_id or telebot.types.User(0, False, "Dummy").id
    lang = get_user_language(user_id)
    links = load_button_links()
    markup = InlineKeyboardMarkup(row_width=1)
    
    change_number_text = "تغيير رقم" if lang == "ar" else "Change Number"
    change_country_text = "تغيير دولة" if lang == "ar" else "Change Country"
    group_link_text = "جروب" if lang == "ar" else "OTP Group"

    try:
        markup.row(
            InlineKeyboardButton(change_number_text, callback_data="change_number", style="danger"),
            InlineKeyboardButton(change_country_text, callback_data="choose_country", style="success")
        )
    except:
        markup.add(InlineKeyboardButton(change_number_text, callback_data="change_number"))
        markup.add(InlineKeyboardButton(change_country_text, callback_data="choose_country"))
    try:
        markup.add(InlineKeyboardButton(group_link_text, url=links.get("group_link", "https://t.me/+amGUHQ2ABNZmYjlk"), style="primary"))
    except:
        markup.add(InlineKeyboardButton(group_link_text, url=links.get("group_link", "https://t.me/+amGUHQ2ABNZmYjlk")))
    
    return markup

from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton, CopyTextButton

def create_group_otp_keyboard(otp_code=None, mv_number=None):
    markup = InlineKeyboardMarkup(row_width=1)
    otp_buttons = load_otp_buttons()

    btn1_name = otp_buttons[0]["name"] if len(otp_buttons) > 0 else "CHANNEL"
    btn1_url  = otp_buttons[0]["url"]  if len(otp_buttons) > 0 else "https://t.me/+amGUHQ2ABNZmYjlk"
    btn2_name = otp_buttons[1]["name"] if len(otp_buttons) > 1 else "PANEL"
    btn2_url  = otp_buttons[1]["url"]  if len(otp_buttons) > 1 else "https://t.me/ELFAR_3ON_SMS_BOT"

    # صف 1: زر نسخ الكود أزرق (primary)
    if otp_code and str(otp_code).strip() not in ("N/A", "----", "", None):
        otp_str = str(otp_code).replace("-", "").replace(" ", "")
        mid = len(otp_str) // 2
        btn_label = f"{otp_str[:mid]}-{otp_str[mid:]}" if mid > 0 else otp_str
        try:
            markup.add(InlineKeyboardButton(
                btn_label,
                copy_text=CopyTextButton(text=otp_str),
                icon_custom_emoji_id="5330115548900501467",
                style="primary"
            ))
        except:
            markup.add(InlineKeyboardButton(btn_label, callback_data=f"copy_{otp_str}"))

    # صف 2: زر البوت (أخضر) + زر القناة (أحمر)
    try:
        markup.row(
            InlineKeyboardButton(
                btn2_name,
                url=btn2_url,
                icon_custom_emoji_id="5861680977994060034",
                style="success"
            ),
            InlineKeyboardButton(
                btn1_name,
                url=btn1_url,
                icon_custom_emoji_id="5936067938955039275",
                style="danger"
            )
        )
    except:
        markup.add(InlineKeyboardButton(btn2_name, url=btn2_url))
        markup.add(InlineKeyboardButton(btn1_name, url=btn1_url))

    return markup


# ═══════════════════════════════════════════════════════════════════════
#  🆕 الشكل الجديد لرسالة الجروب  (Rich Message - جدول)
#  - بيشتغل من لوحة الأدمن: زر "🆕 شكل رسالة الجروب"
#  - لو فشل لأي سبب بيرجع تلقائي للشكل القديم (مفيش رسالة بتضيع)
# ═══════════════════════════════════════════════════════════════════════
_GROUP_STYLE_KEY = "group_otp_style"      # "classic" | "table"

def get_group_otp_style():
    return load_bot_settings().get(_GROUP_STYLE_KEY, "classic")

def set_group_otp_style(style):
    _s = load_bot_settings()
    _s[_GROUP_STYLE_KEY] = style
    save_bot_settings(_s)

# اسم المنصة الكامل + إيموجي عادي (جوه الجدول)
_TABLE_SERVICES = {
    "whatsapp": ("WHATSAPP", "🟢"), "واتساب": ("WHATSAPP", "🟢"),
    "telegram": ("TELEGRAM", "✈️"), "تيليجرام": ("TELEGRAM", "✈️"),
    "facebook": ("FACEBOOK", "📘"), "فيسبوك": ("FACEBOOK", "📘"),
    "instagram": ("INSTAGRAM", "📸"), "انستقرام": ("INSTAGRAM", "📸"),
    "tiktok": ("TIKTOK", "🎵"), "تيك توك": ("TIKTOK", "🎵"),
    "snapchat": ("SNAPCHAT", "👻"), "سناب شات": ("SNAPCHAT", "👻"),
    "gmail": ("GMAIL", "✉️"), "google": ("GOOGLE", "🔎"),
    "twitter": ("TWITTER", "🐦"), "discord": ("DISCORD", "🎮"),
    "apple": ("APPLE", "🍎"), "netflix": ("NETFLIX", "🎬"),
}

# إيموجي مميز لأيقونات صفوف الجدول: حط الـ emoji-id بين الأقواس (فاضي = إيموجي عادي)
TABLE_ROW_EMOJI_IDS = {"prefix": "5877581067182936364", "number": "5253742260054409879", "otp": "5922258442277359410"}
# إيموجي مميز لأيقونة الخدمة العامة (SMS) لما المنصة مش معروفة
TABLE_GENERIC_SERVICE_EMOJI_ID = "5443038326535759644"
TABLE_BTN_EMOJI_IDS = {"otp": "5330115548900501467", "channel": "5936067938955039275", "bot": "5861680977994060034"}

def _ce(eid, fallback):
    """إيموجي مميز لو فيه ID، وإلا العادي"""
    return f"<tg-emoji emoji-id='{eid}'>{fallback}</tg-emoji>" if eid else fallback

def _table_service_info(sms_text, service_name):
    low = (sms_text or "").lower()
    svc_low = str(service_name or "").lower()
    for kw, (label, emo) in _TABLE_SERVICES.items():
        if kw in svc_low or kw in low:
            return label, emo
    raw = re.sub(r"<[^>]+>", "", str(service_name or "")).strip("[] ").strip()
    raw = re.sub(r"[^\w\s\-\.]", "", raw, flags=re.UNICODE).strip()
    if not raw or raw.lower() in ("service", "sms", "tg", "unknown"):
        raw = "SMS"
    return html.escape(raw.upper()[:20]), "📱"

# ── إعدادات تلوين الشكل (من لوحة الأدمن) ──
_GS_DEFAULTS = {
    "btn_otp": "success",      # لون زرار الكود
    "btn_channel": "primary",  # لون زرار القناة
    "btn_bot": "primary",      # لون زرار البوت
    "mark_code": False,        # تظليل الكود في الجدول
    "striped": False,          # صفوف مخططة
    "bordered": True,          # حدود الجدول
    "compact": False,          # مسافات أصغر
    "quote": True,             # اقتباس (Quote) حوالين الجدول
}

def get_group_style_opts():
    opts = dict(_GS_DEFAULTS)
    try:
        opts.update(load_bot_settings().get("group_style_opts", {}) or {})
    except Exception:
        pass
    return opts

def set_group_style_opt(key, value):
    _s = load_bot_settings()
    _o = _s.get("group_style_opts", {}) or {}
    _o[key] = value
    _s["group_style_opts"] = _o
    save_bot_settings(_s)

def _style_attr(v):
    return f' style="{v}"' if v in ("success", "primary", "danger") else ""

def _otp_clean(otp_code):
    t = str(otp_code or "").strip()
    if t in ("", "N/A", "----", "None"):
        return ""
    return t

def _btn_info():
    btns = load_otp_buttons()
    def _get(i, dn):
        try:
            n = str(btns[i]["name"]); u = str(btns[i]["url"])
        except Exception:
            n, u = dn, "https://t.me/"
        if not re.match(r"^(https?://|tg://)", u):
            u = "https://t.me/"
        return n, u
    return _get(0, "Channel"), _get(1, "BOT")

def _build_buttons_html(otp_raw, custom, opts):
    """الأزرار جوه الرسالة نفسها: صف للكود + صف للقناة والبوت"""
    (ch_name, ch_url), (bt_name, bt_url) = _btn_info()
    q = lambda v: html.escape(str(v), quote=True)
    out = ""
    if otp_raw:
        copy_val = otp_raw.replace("-", "").replace(" ", "")
        icon = _ce(TABLE_BTN_EMOJI_IDS["otp"], "🛡") if custom else "🛡"
        out += (f'<tg-button-row><tg-button type="copy_text" text="{q(copy_val)}"'
                f'{_style_attr(opts["btn_otp"])}>{icon} {html.escape(otp_raw)}</tg-button></tg-button-row>')
    ch_icon = (_ce(TABLE_BTN_EMOJI_IDS["channel"], "📢") + " ") if custom else ""
    bt_icon = (_ce(TABLE_BTN_EMOJI_IDS["bot"], "🤖") + " ") if custom else ""
    out += (f'<tg-button-row>'
            f'<tg-button type="url" url="{q(ch_url)}"{_style_attr(opts["btn_channel"])}>{ch_icon}{html.escape(ch_name)}</tg-button>'
            f'<tg-button type="url" url="{q(bt_url)}"{_style_attr(opts["btn_bot"])}>{bt_icon}{html.escape(bt_name)}</tg-button>'
            f'</tg-button-row>')
    return out

def build_group_table_html(number, sms_text, service_name, otp_code, variant=0, custom=True, inside_buttons=True, quote=None):
    """
        🇲🇱 MALI
        🟢 WHATSAPP
        🔍 PREFIX | 223947XXX
        📨 NUMBER | +2239••612
        💬 OTP    | 796896
      + (اختياري) الأزرار جوه نفس الرسالة
    """
    opts = get_group_style_opts()
    country_name, flag, region_code = detect_country_from_number(number)
    # Group table country names are always English, regardless of user language.
    try:
        _country_raw = str(number).strip()
        if not _country_raw.startswith('+'):
            _country_raw = '+' + _country_raw
        _parsed_country = phonenumbers.parse(_country_raw)
        _english_country = geocoder.description_for_number(_parsed_country, 'en')
        if _english_country:
            country_name = _english_country
    except Exception:
        pass
    flag_txt = extract_plain_emoji(flag)
    if custom:
        _feid = extract_tg_emoji_id(flag)
        if _feid:
            flag_txt = _ce(_feid, flag_txt)
    country = html.escape(str(country_name or region_code or "Unknown").upper())
    # 📁 رقم الملف اللي الرقم ده منه (مثلاً YEMEN 3)
    try:
        _flbl = number_file_label(number)
        if _flbl:
            country = f"{country} {html.escape(str(_flbl))}"
    except Exception:
        pass
    svc_label, svc_emo = _table_service_info(sms_text, service_name)
    if custom:
        _hay = (str(sms_text or "") + " " + str(service_name or "")).lower()
        for _kw, (_l, _eid) in SERVICE_MAP_OTP.items():
            if _kw in _hay:
                svc_emo = _ce(_eid, svc_emo)
                break
        if svc_emo == "📱":
            svc_emo = _ce(TABLE_GENERIC_SERVICE_EMOJI_ID, "💬")

    digits = re.sub(r"\D", "", str(number))
    if len(digits) >= 8:
        prefix = f"{digits[:6]}XXX"
        num_display = f"+{digits[:4]}••{digits[-3:]}"
    else:
        prefix = digits
        num_display = f"+{digits}"

    otp_raw = _otp_clean(otp_code)
    otp_txt = html.escape(otp_raw) if otp_raw else "----"
    if opts.get("mark_code") and otp_raw:
        otp_txt = f"<mark>{otp_txt}</mark>"

    line1 = f"{flag_txt} <b>{country}</b>"
    line2 = f"{svc_emo} <b>{svc_label}</b>"
    header = f'<tr><th colspan="2" align="center">{line1}<br/>{line2}</th></tr>'

    _ids = TABLE_ROW_EMOJI_IDS if custom else {}
    rows = (
        f"<tr><td>{_ce(_ids.get('prefix'), '🔍')} PREFIX</td><td>{prefix}</td></tr>"
        f"<tr><td>{_ce(_ids.get('number'), '📨')} NUMBER</td><td>{num_display}</td></tr>"
        f"<tr><td>{_ce(_ids.get('otp'), '💬')} OTP</td><td>{otp_txt}</td></tr>"
    )
    attrs = "".join(f" {k}" for k in ("bordered", "striped", "compact") if opts.get(k))
    out = f"<table{attrs}>{header}{rows}</table>"
    if (opts.get("quote") if quote is None else quote):
        out = f"<blockquote>{out}</blockquote>"
    if inside_buttons:
        out += _build_buttons_html(otp_raw, custom, opts)
    return out

def create_group_table_keyboard(otp_code=None, custom=True):
    """كيبورد تحت الرسالة (وضع احتياطي لو الأزرار الداخلية ما اشتغلتش)"""
    opts = get_group_style_opts()
    (ch_name, ch_url), (bt_name, bt_url) = _btn_info()
    markup = InlineKeyboardMarkup(row_width=2)
    otp_raw = _otp_clean(otp_code)
    if otp_raw:
        copy_val = otp_raw.replace("-", "").replace(" ", "")
        try:
            kw = dict(copy_text=CopyTextButton(text=copy_val))
            if opts["btn_otp"] != "default": kw["style"] = opts["btn_otp"]
            if custom:
                kw["icon_custom_emoji_id"] = TABLE_BTN_EMOJI_IDS["otp"]
            markup.add(InlineKeyboardButton(otp_raw, **kw))
        except Exception:
            markup.add(InlineKeyboardButton(otp_raw, callback_data=f"copy_{copy_val}"))
    try:
        k1 = dict(url=ch_url); k2 = dict(url=bt_url)
        if opts["btn_channel"] != "default": k1["style"] = opts["btn_channel"]
        if opts["btn_bot"] != "default": k2["style"] = opts["btn_bot"]
        if custom:
            k1["icon_custom_emoji_id"] = TABLE_BTN_EMOJI_IDS["channel"]
            k2["icon_custom_emoji_id"] = TABLE_BTN_EMOJI_IDS["bot"]
        markup.row(InlineKeyboardButton(ch_name, **k1), InlineKeyboardButton(bt_name, **k2))
    except Exception:
        markup.row(InlineKeyboardButton(ch_name, url=ch_url), InlineKeyboardButton(bt_name, url=bt_url))
    return markup

def _send_rich_html(chat_id, html_text, markup=None):
    """sendRichMessage (Bot API 10.1+) مباشرة بـ HTTP عشان مانعتمدش على إصدار المكتبة"""
    payload = {
        "chat_id": chat_id,
        "rich_message": {"html": html_text, "skip_entity_detection": True},
    }
    if markup is not None:
        payload["reply_markup"] = json.loads(markup.to_json())
    r = requests.post(f"https://api.telegram.org/bot{BOT_TOKEN}/sendRichMessage", json=payload, timeout=20)
    data = r.json()
    if not data.get("ok"):
        raise RuntimeError(data.get("description", "sendRichMessage failed"))
    return data["result"]["message_id"]

def _edit_rich_html(chat_id, message_id, html_text, markup=None):
    """تعديل نفس الرسالة (editMessageText + rich_message) بدل ما نبعت واحدة جديدة تحت"""
    payload = {
        "chat_id": chat_id,
        "message_id": message_id,
        "rich_message": {"html": html_text, "skip_entity_detection": True},
    }
    if markup is not None:
        payload["reply_markup"] = json.loads(markup.to_json())
    r = requests.post(f"https://api.telegram.org/bot{BOT_TOKEN}/editMessageText", json=payload, timeout=20)
    data = r.json()
    if not data.get("ok"):
        desc = str(data.get("description", ""))
        if "not modified" in desc.lower():   # نفس المحتوى بالظبط → تمام
            return message_id
        raise RuntimeError(desc or "editMessageText (rich) failed")
    return message_id

def _is_bot_msg(msg_obj):
    try:
        return bool(msg_obj is not None and msg_obj.from_user and msg_obj.from_user.is_bot)
    except Exception:
        return False

def _show_rich_in_place(chat_id, html_text, markup=None, old_msg=None):
    """لو فيه رسالة قديمة للبوت → عدّلها مكانها. لو التعديل فشل → ابعت جديدة وامسح القديمة"""
    if _is_bot_msg(old_msg):
        try:
            return _edit_rich_html(chat_id, old_msg.message_id, html_text, markup)
        except Exception as e:
            print(f"ℹ️ تعديل مكان الرسالة فشل ({e}) → هبعت جديدة")
    mid = _send_rich_html(chat_id, html_text, markup)
    if _is_bot_msg(old_msg):
        try:
            bot.delete_message(chat_id, old_msg.message_id)
        except Exception:
            pass
    return mid

# ═══════════════════════════════════════════════════════════════════════
#  🧩 تحويل أي InlineKeyboardMarkup لأزرار جوه الـ Rich Message
#   (الأزرار تظهر جوه فقاعة الرسالة نفسها زي البوتات التانية)
# ═══════════════════════════════════════════════════════════════════════
def _btn_to_rich(b, custom=True):
    q = lambda v: html.escape(str(v), quote=True)
    text = html.escape(str(getattr(b, "text", "") or "").strip())
    eid = getattr(b, "icon_custom_emoji_id", None)
    if custom and eid:
        text = f'<tg-emoji emoji-id="{q(eid)}">⭐</tg-emoji> {text}'
    style = getattr(b, "style", None)
    st = f' style="{style}"' if style in ("success", "primary", "danger") else ""
    url = getattr(b, "url", None)
    if url:
        return f'<tg-button type="url" url="{q(url)}"{st}>{text}</tg-button>'
    ct = getattr(b, "copy_text", None)
    if ct:
        return f'<tg-button type="copy_text" text="{q(getattr(ct, "text", ct))}"{st}>{text}</tg-button>'
    cb = getattr(b, "callback_data", None)
    if cb:
        return f'<tg-button type="callback_data" data="{q(shorten_cb(cb))}"{st}>{text}</tg-button>'
    return None

def markup_to_rich_html(markup, custom=True):
    if not markup:
        return ""
    out = ""
    for row in getattr(markup, "keyboard", []) or []:
        cells = [x for x in (_btn_to_rich(b, custom) for b in row) if x]
        if cells:
            out += "<tg-button-row>" + "".join(cells) + "</tg-button-row>"
    return out

def _strip_custom_emoji(s):
    return re.sub(r"<tg-emoji[^>]*>(.*?)</tg-emoji>", r"\1", str(s))

def send_rich_menu(chat_id, title_html, markup, old_msg=None, body_html=""):
    """عنوان + (محتوى) + أزرار جوه الرسالة. True لو اتبعتت (والقديمة اتمسحت)"""
    for custom in (True, False):
        try:
            t = title_html if custom else _strip_custom_emoji(title_html)
            b = body_html if custom else _strip_custom_emoji(body_html)
            page = (f"<p>{t}</p>" if t else "") + b + markup_to_rich_html(markup, custom)
            mid = _show_rich_in_place(chat_id, page, None, old_msg)   # تعديل في نفس المكان
            return mid or True
        except Exception as e:
            print(f"⚠️ rich menu ({'مميز' if custom else 'عادي'}) فشل: {e}")
    return False

def get_platform_menu_title(user_id=None):
    g = "<tg-emoji emoji-id='5447410659077661506'>🌐</tg-emoji>"
    return f"{g} <b>{tr(user_id or 'en', 'plt_title')}</b>"

def send_platform_menu(chat_id, user_id, old_msg=None):
    """قايمة المنصات بالشكل الجديد (الأزرار جوه الرسالة). لو فشل → الشكل القديم"""
    markup = get_country_buttons_all(user_id)
    if not markup:
        return False
    # العنوان زي ما هو (رسالة الترحيب اللي محطوطة من لوحة الأدمن)
    title = get_welcome_text(user_id) or get_platform_menu_title(user_id)
    title = str(title).strip().replace("\n", "<br/>")
    if send_rich_menu(chat_id, title, markup, old_msg):
        return True
    txt = get_welcome_text(user_id)
    if old_msg is not None:
        try:
            bot.edit_message_text(txt, chat_id, old_msg.message_id, parse_mode="HTML", reply_markup=markup)
            return True
        except Exception:
            pass
    bot.send_message(chat_id, txt, parse_mode="HTML", reply_markup=markup)
    return True


def send_group_table_message(chat_id, number, sms_text, service_name, otp_code):
    """
    بيجرب بالترتيب:
      1) أزرار جوه الرسالة + إيموجي مميز   2) نفسه بإيموجي عادي
      3) أزرار تحت الرسالة + مميز          4) نفسه بإيموجي عادي
    ولو كله فشل بيرمي Exception (والمتصل بيرجع للشكل القديم).
    """
    errors = []
    _q = bool(get_group_style_opts().get("quote"))
    attempts = []
    if _q:
        attempts.append((True, True, True, "اقتباس + أزرار داخل الرسالة + إيموجي مميز"))
    attempts += [(True, True, False, "أزرار داخل الرسالة + إيموجي مميز"),
                 (True, False, False, "أزرار داخل الرسالة + إيموجي عادي"),
                 (False, True, False, "أزرار تحت الرسالة + إيموجي مميز"),
                 (False, False, False, "أزرار تحت الرسالة + إيموجي عادي")]
    for inside, custom, quote, mode in attempts:
        try:
            mid = _send_rich_html(
                chat_id,
                build_group_table_html(number, sms_text, service_name, otp_code, 0, custom, inside, quote),
                None if inside else create_group_table_keyboard(otp_code, custom),
            )
            send_group_table_message.last_mode = mode
            send_group_table_message.last_errors = errors
            try:
                if int(chat_id) < 0:
                    auto_delete_message(int(chat_id), mid)
            except Exception:
                pass
            return mid
        except Exception as e:
            errors.append(f"{mode}: {e}")
            if any(w in str(e).lower() for w in ("chat not found", "forbidden", "kicked", "blocked", "not enough rights")):
                break
    send_group_table_message.last_errors = errors
    raise RuntimeError(" | ".join(errors))

def _send_group_otp(chat_id, classic_text, classic_keyboard, number=None, sms_text=None, service_name=None, otp_code=None):
    """نقطة الإرسال الموحدة للجروب: الجديد لو متفعل، وإلا (أو لو فشل) القديم."""
    if number and get_group_otp_style() == "table":
        try:
            return send_group_table_message(chat_id, number, sms_text, service_name, otp_code)
        except Exception as _e:
            print(f"⚠️ الشكل الجديد فشل ({_e}) → رجوع للشكل القديم")
    return bot.send_message(chat_id, classic_text, parse_mode="HTML", disable_web_page_preview=True, reply_markup=classic_keyboard)

# ── لوحة الأدمن: شكل رسالة الجروب ──
def _safe_answer(call, text=None, alert=False):
    try:
        bot.answer_callback_query(call.id, text, show_alert=alert)
    except Exception:
        pass

def _group_style_markup():
    cur = get_group_otp_style()
    mk = InlineKeyboardMarkup(row_width=1)
    mk.add(InlineKeyboardButton(("✅ " if cur == "table" else "") + "🆕 الشكل الجديد (جدول)", callback_data="set_group_style_table"))
    mk.add(InlineKeyboardButton(("✅ " if cur == "classic" else "") + "📜 الشكل القديم", callback_data="set_group_style_classic"))
    mk.add(InlineKeyboardButton("🎨 تلوين الشكل", callback_data="admin_group_colors"))
    mk.add(InlineKeyboardButton("🧪 تجربة الشكل الجديد (تتبعت لك هنا)", callback_data="test_group_style"))
    try:
        mk.add(make_back_button("رجوع للوحة", "admin"))
    except Exception:
        mk.add(InlineKeyboardButton("◀ رجوع", callback_data="admin"))
    return mk

def _send_group_style_panel(chat_id):
    cur = get_group_otp_style()
    bot.send_message(
        chat_id,
        "🆕 <b>شكل رسالة الجروب</b>\n\n"
        f"الشكل الحالي: <b>{'الجديد (جدول) ✅' if cur == 'table' else 'القديم 📜'}</b>\n\n"
        "الشكل الجديد بيبعت كل كود في جدول (الدولة + المنصة + Prefix + الرقم + الكود) "
        "وتحته زرار فيه الكود نفسه للنسخ + زرين Channel و BOT جوه نفس الرسالة.\n"
        "أسماء ولينكات الزرين من «🔘 أزرار OTP».",
        parse_mode="HTML",
        reply_markup=_group_style_markup(),
    )

_GS_COLORS = {"success": "🟢", "primary": "🔵", "danger": "🔴", "default": "⚫"}
_GS_BTN_NAMES = {"btn_otp": "زرار الكود", "btn_channel": "زرار القناة", "btn_bot": "زرار البوت"}
_GS_TOGGLES = {"quote": "اقتباس حوالين الجدول", "mark_code": "تظليل الكود", "striped": "صفوف مخططة", "bordered": "حدود الجدول", "compact": "جدول مضغوط"}

def _group_colors_markup():
    o = get_group_style_opts()
    mk = InlineKeyboardMarkup(row_width=4)
    for key, label in _GS_BTN_NAMES.items():
        row = [InlineKeyboardButton(label, callback_data="gs_noop")]
        for col, dot in _GS_COLORS.items():
            row.append(InlineKeyboardButton(("✅" if o.get(key) == col else dot), callback_data=f"gs_col_{key}_{col}"))
        mk.row(*row)
    for key, label in _GS_TOGGLES.items():
        mk.add(InlineKeyboardButton(("✅ " if o.get(key) else "⭕ ") + label, callback_data=f"gs_tog_{key}"))
    mk.add(InlineKeyboardButton("🧪 تجربة", callback_data="test_group_style"))
    mk.add(InlineKeyboardButton("↩️ الألوان الافتراضية", callback_data="gs_reset"))
    try:
        mk.add(make_back_button("رجوع", "admin_group_style"))
    except Exception:
        mk.add(InlineKeyboardButton("◀ رجوع", callback_data="admin_group_style"))
    return mk

def _send_group_colors_panel(chat_id):
    bot.send_message(
        chat_id,
        "🎨 <b>تلوين شكل رسالة الجروب</b>\n\n"
        "🟢 أخضر   🔵 أزرق   🔴 أحمر   ⚫ افتراضي (لون تليجرام العادي، مش أسود حقيقي)\n"
        "اختار لون كل زرار، وفعّل أو عطّل خيارات الجدول.\n\n"
        "ℹ️ لون خلفية الجدول نفسه بيرسمه تليجرام حسب ثيم اللي شايف الرسالة، "
        "ومش بيتحدد من البوت. المتحكم فيه: ألوان الأزرار، تظليل الكود، الصفوف المخططة، الحدود، وحجم المسافات.",
        parse_mode="HTML",
        reply_markup=_group_colors_markup(),
    )

@bot.callback_query_handler(func=lambda call: call.data == "admin_group_style")
def admin_group_style_cb(call):
    if not is_admin(call.from_user.id):
        return
    _safe_answer(call)
    _send_group_style_panel(call.message.chat.id)

@bot.callback_query_handler(func=lambda call: call.data == "admin_group_colors")
def admin_group_colors_cb(call):
    if not is_admin(call.from_user.id):
        return
    _safe_answer(call)
    _send_group_colors_panel(call.message.chat.id)

@bot.callback_query_handler(func=lambda call: call.data == "gs_noop")
def gs_noop_cb(call):
    _safe_answer(call)

def _refresh_colors_panel(call):
    try:
        bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id, reply_markup=_group_colors_markup())
    except Exception:
        pass

@bot.callback_query_handler(func=lambda call: call.data.startswith("gs_col_"))
def gs_col_cb(call):
    if not is_admin(call.from_user.id):
        return
    key, col = call.data[7:].rsplit("_", 1)
    if key in _GS_BTN_NAMES and col in _GS_COLORS:
        set_group_style_opt(key, col)
        _safe_answer(call, "✅ تم")
        _refresh_colors_panel(call)
    else:
        _safe_answer(call)

@bot.callback_query_handler(func=lambda call: call.data.startswith("gs_tog_"))
def gs_tog_cb(call):
    if not is_admin(call.from_user.id):
        return
    key = call.data[7:]
    if key in _GS_TOGGLES:
        set_group_style_opt(key, not get_group_style_opts().get(key))
        _safe_answer(call, "✅ تم")
        _refresh_colors_panel(call)
    else:
        _safe_answer(call)

@bot.callback_query_handler(func=lambda call: call.data == "gs_reset")
def gs_reset_cb(call):
    if not is_admin(call.from_user.id):
        return
    _s = load_bot_settings()
    _s.pop("group_style_opts", None)
    save_bot_settings(_s)
    _safe_answer(call, "✅ رجعت الألوان الافتراضية", True)
    _refresh_colors_panel(call)

@bot.callback_query_handler(func=lambda call: call.data in ("set_group_style_table", "set_group_style_classic"))
def set_group_style_cb(call):
    if not is_admin(call.from_user.id):
        return
    style = "table" if call.data.endswith("table") else "classic"
    set_group_otp_style(style)
    _safe_answer(call, "✅ تم تفعيل الشكل الجديد" if style == "table" else "✅ تم الرجوع للشكل القديم", True)
    try:
        bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id, reply_markup=_group_style_markup())
    except Exception:
        _send_group_style_panel(call.message.chat.id)

@bot.callback_query_handler(func=lambda call: call.data == "test_group_style")
def test_group_style_cb(call):
    if not is_admin(call.from_user.id):
        return
    _safe_answer(call)
    try:
        send_group_table_message(call.message.chat.id, "22394712612", "Your WhatsApp code: 796-896", "[WhatsApp]", "796896")
        mode = getattr(send_group_table_message, "last_mode", "")
        errs = getattr(send_group_table_message, "last_errors", [])
        note = f"✅ اتبعتت بوضع: <b>{html.escape(mode)}</b>"
        if errs:
            note += ("\n\n⚠️ المحاولات اللي فشلت قبلها (ابعتها للمطور):\n<code>"
                     + html.escape("\n".join(e[:300] for e in errs)) + "</code>")
        bot.send_message(call.message.chat.id, note, parse_mode="HTML")
    except Exception as e:
        bot.send_message(
            call.message.chat.id,
            f"❌ الشكل الجديد فشل:\n<code>{html.escape(str(e)[:1500])}</code>\n\n"
            "الرسائل هترجع تلقائي للشكل القديم لحد ما تتحل.",
            parse_mode="HTML",
        )

# ═══════════════════════════════════════════════════════════════════════
#  🖌 ألوان قايمة الأرقام + إشعار المخزون (من لوحة الأدمن)
# ═══════════════════════════════════════════════════════════════════════
EXTRA_COLOR_ITEMS = {          # المفتاح: (الاسم في اللوحة, اللون الافتراضي)
    # ⌨️ الكيبورد الأرضي (كل زرار لوحده)
    "platform_btns":      ("أزرار قايمة المنصات (كلها)", "auto"),
    "country_btns":       ("أزرار قايمة الدول (كلها)", "auto"),
    "num_change_number":  ("Change Number", "success"),
    "num_change_country": ("Change Country", "success"),
    "num_group_link":     ("Group Link", "success"),
    "num_back_main":      ("Back to Main", "danger"),
    "stock_btn":          ("أزرار إشعار المخزون", "primary"),
    "otp_copy":           ("زرار نسخ الكود", "primary"),
    "sub_channel":        ("أزرار قنوات الاشتراك", "success"),
    "sub_check":          ("Check Now", "success"),
    "lang_btn":           ("أزرار اللغة", "success"),
    "traffic_refresh":    ("Refresh حركة المرور", "success"),
    "res_new":            ("Get New Number (انتهاء الحجز)", "success"),
    "res_country":        ("Change Country (انتهاء الحجز)", "success"),
    "back_services":      ("الرجوع للخدمات (قايمة الدول)", "danger"),
}
# primary = لون ثيم تليجرام عند اللي شايف (أزرق في العادي، بنفسجي في ثيمك)
_EXTRA_COLORS = {"success": "🟢", "primary": "🔵", "danger": "🔴", "default": "⚫"}
# المنصات والدول: «تلقائي» = يمشي على ألوانها القديمة (لكل منصة/دولة لوحدها)
_EXTRA_AUTO_KEYS = ("platform_btns", "country_btns")
_EXTRA_COLORS_ALL = {"success": "🟢", "primary": "🔵", "danger": "🔴", "auto": "♻️"}

def get_extra_color(key):
    try:
        v = (load_bot_settings().get("extra_colors") or {}).get(key)
    except Exception:
        v = None
    if v:
        return v
    if key in EXTRA_COLOR_ITEMS:
        return EXTRA_COLOR_ITEMS[key][1]
    for _lay in KB_LAYOUTS:   # ألوان أزرار أشكال الكيبورد الجديدة
        _it = kb_layout_color_items(_lay)
        if key in _it:
            return _it[key][1]
    return "default"

def _xc_style(key):
    v = get_extra_color(key)
    return {"style": v} if v in ("success", "primary", "danger") else {}

def _all_color_items(only_kb=False):
    """العناصر اللي بتظهر في لوحة التلوين (أزرار الكيبورد = أزرار الشكل المختار بس)"""
    kb = kb_layout_color_items(KB_LAYOUT_ID)
    if only_kb:
        return kb
    out = {k: v for k, v in EXTRA_COLOR_ITEMS.items() if not k.startswith("kb_")}
    out.update(kb)
    return out

def _is_color_key(key):
    if key in EXTRA_COLOR_ITEMS:
        return True
    return any(key in kb_layout_color_items(l) for l in KB_LAYOUTS)

def _extra_colors_markup(only_kb=False):
    mk = InlineKeyboardMarkup(row_width=5)
    sfx = "|k" if only_kb else ""
    if not only_kb:
        mk.row(InlineKeyboardButton("🌍 لون كل دولة لوحدها", callback_data="xci|c|0"),
               InlineKeyboardButton("📱 لون كل منصة لوحدها", callback_data="xci|p|0"))
        mk.row(InlineKeyboardButton("🎨 ألوان أزرار الكيبورد", callback_data="kbl_colors"))
    for key, (label, _d) in _all_color_items(only_kb).items():
        cur = get_extra_color(key)
        mk.row(InlineKeyboardButton(f"⬇️ {label}", callback_data="gs_noop"))
        row = []
        _opts = (_EXTRA_COLORS_ALL if key in _EXTRA_AUTO_KEYS else _EXTRA_COLORS)
        for col, dot in _opts.items():
            kw = dict(callback_data=f"xc_col|{key}|{col}{sfx}")
            if col in ("success", "primary", "danger"):
                kw["style"] = col
            try:
                row.append(InlineKeyboardButton("✅" if cur == col else dot, **kw))
            except Exception:
                row.append(InlineKeyboardButton("✅" if cur == col else dot, callback_data=kw["callback_data"]))
        mk.row(*row)
    if only_kb:
        mk.add(InlineKeyboardButton("🔙 رجوع لقسم التلوين", callback_data="xc_back"))
        return mk
    mk.add(InlineKeyboardButton("↩️ الألوان الافتراضية", callback_data="xc_reset"))
    try:
        mk.add(make_back_button("رجوع للوحة", "admin"))
    except Exception:
        mk.add(InlineKeyboardButton("◀ رجوع", callback_data="admin"))
    return mk

@bot.callback_query_handler(func=lambda call: call.data == "admin_extra_colors")
def admin_extra_colors_cb(call):
    if not is_admin(call.from_user.id):
        return
    _safe_answer(call)
    bot.send_message(
        call.message.chat.id,
        "🖌 <b>تلوين قايمة الأرقام وإشعار المخزون</b>\n\n"
        "🟢 أخضر   🔵 أزرق   🔴 أحمر   ⚫ عادي\n"
        "♻️ تلقائي (للمنصات والدول بس) = كل منصة/دولة بلونها القديم\n\n"
        "ℹ️ تليجرام بيسمح بس بالألوان دي للأزرار. الأزرق هو «لون الثيم»: "
        "بيظهر أزرق في الثيم العادي، وبنفسجي عند اللي ثيمه بنفسجي.",
        parse_mode="HTML",
        reply_markup=_extra_colors_markup(),
    )

@bot.callback_query_handler(func=lambda call: call.data.startswith("xc_col|"))
def xc_col_cb(call):
    if not is_admin(call.from_user.id):
        return
    _parts = call.data.split("|")
    if len(_parts) < 3:
        return _safe_answer(call)
    key, col = _parts[1], _parts[2]
    only_kb = len(_parts) > 3 and _parts[3] == "k"
    if _is_color_key(key) and (col in _EXTRA_COLORS or (col == "auto" and key in _EXTRA_AUTO_KEYS)):
        _s = load_bot_settings()
        _c = _s.get("extra_colors") or {}
        _c[key] = col
        _s["extra_colors"] = _c
        save_bot_settings(_s)
        _safe_answer(call, "✅ تم")
        try:
            bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id,
                                          reply_markup=_extra_colors_markup(only_kb))
        except Exception:
            pass
        if key.startswith("kb"):   # ورّي الأدمن الكيبورد الأرضي باللون الجديد على طول
            try:
                bot.send_message(call.message.chat.id, "⌨️ الكيبورد الأرضي اتحدث باللون الجديد 👇",
                                 reply_markup=get_main_reply_keyboard(call.from_user.id))
            except Exception:
                pass
    else:
        _safe_answer(call)

@bot.callback_query_handler(func=lambda call: call.data == "kbl_colors")
def kbl_colors_cb(call):
    if not is_admin(call.from_user.id):
        return
    _safe_answer(call)
    _xci_edit(call,
              f"🎨 <b>ألوان أزرار الكيبورد — {KB_LAYOUTS[get_kb_layout()]['name']}</b>\n\n"
              "🟢 أخضر   🔵 أزرق   🔴 أحمر   ⚫ عادي",
              _extra_colors_markup(only_kb=True))


# ─── ⌨️ وظايف أزرار الأشكال الجديدة ───
_TWOFA_LAST = {}

def _totp_now(secret):
    import base64, hmac, struct
    s = re.sub(r"[\s\-]", "", str(secret)).upper()
    s += "=" * ((8 - len(s) % 8) % 8)
    key = base64.b32decode(s)
    now = time.time()
    h = hmac.new(key, struct.pack(">Q", int(now // 30)), hashlib.sha1).digest()
    o = h[-1] & 15
    code = (struct.unpack(">I", h[o:o + 4])[0] & 0x7FFFFFFF) % 1000000
    return f"{code:06d}", 30 - int(now % 30)

def _send_twofa_code(chat_id, user_id, secret):
    lang = get_user_language(user_id)
    try:
        code, left = _totp_now(secret)
    except Exception:
        return bot.send_message(chat_id, "❌ المفتاح ده مش صح، ابعت مفتاح 2FA (حروف وأرقام)." if lang == "ar"
                                else "❌ Invalid key. Send a valid 2FA secret (letters & numbers).")
    _TWOFA_LAST[str(user_id)] = secret
    mk = InlineKeyboardMarkup(row_width=1)
    try:
        mk.add(InlineKeyboardButton(code, copy_text=CopyTextButton(text=code), style="primary",
                                    icon_custom_emoji_id="5330115548900501467"))
    except Exception:
        pass
    mk.add(InlineKeyboardButton("🔄 تحديث" if lang == "ar" else "🔄 Refresh", callback_data="tfa_refresh"))
    _k = "<tg-emoji emoji-id='5330115548900501467'>🔑</tg-emoji>"
    _t = "<tg-emoji emoji-id='5805205259018048822'>⏰</tg-emoji>"
    txt = (f"{_k} <b>كود 2FA:</b> <code>{code}</code>\n{_t} <b>صالح لمدة {left} ثانية</b>" if lang == "ar"
           else f"{_k} <b>2FA Code:</b> <code>{code}</code>\n{_t} <b>Valid for {left}s</b>")
    try:
        bot.send_message(chat_id, txt, parse_mode="HTML", reply_markup=mk)
    except Exception:
        bot.send_message(chat_id, _strip_custom_emoji(txt), parse_mode="HTML", reply_markup=mk)

@bot.callback_query_handler(func=lambda call: call.data == "tfa_refresh")
def tfa_refresh_cb(call):
    sec = _TWOFA_LAST.get(str(call.from_user.id))
    if not sec:
        return bot.answer_callback_query(call.id, "❌", show_alert=False)
    bot.answer_callback_query(call.id)
    try:
        bot.delete_message(call.message.chat.id, call.message.message_id)
    except Exception:
        pass
    _send_twofa_code(call.message.chat.id, call.from_user.id, sec)

def _twofa_step(msg):
    if not msg.text or msg.text.startswith("/"):
        return
    if msg.text.strip() in kb_label_actions():   # داس زرار تاني من الكيبورد
        return _kb_action_router(msg)
    _send_twofa_code(msg.chat.id, msg.from_user.id, msg.text.strip())

def _prefix_search(chat_id, user_id, digits):
    lang = get_user_language(user_id)
    d = re.sub(r"\D", "", str(digits))
    if not d:
        return bot.send_message(chat_id, "❌ ابعت أرقام بس (مثلاً 2010)" if lang == "ar"
                                else "❌ Send digits only (e.g. 2010)")
    found = []
    for cid, info in COUNTRIES.items():
        code = re.sub(r"\D", "", str(info.get("code", "")))
        if code and not (d.startswith(code) or code.startswith(d)):
            continue
        cnt = 0
        fname = info.get("file", "")
        if fname and os.path.exists(fname):
            try:
                with open(fname, "r", encoding="utf-8") as f:
                    for line in f:
                        if re.sub(r"\D", "", line).startswith(d):
                            cnt += 1
            except Exception:
                pass
        if cnt:
            found.append((cid, info, cnt))
    if not found:
        return bot.send_message(chat_id, f"📭 مفيش أرقام بتبدأ بـ {d}" if lang == "ar"
                                else f"📭 No numbers starting with {d}")
    mk = InlineKeyboardMarkup(row_width=1)
    for cid, info, cnt in sorted(found, key=lambda x: -x[2])[:20]:
        flag = info.get("flag", "🌍")
        eid = extract_tg_emoji_id(flag)
        lbl = f"{info.get('display_name', cid)} ({cnt})"
        kw = dict(callback_data=f"direct_country_{cid}")   # الطويل بيتظبط لوحده (shorten_cb)
        if eid:
            kw["icon_custom_emoji_id"] = eid
        try:
            mk.add(InlineKeyboardButton(lbl if eid else f"{extract_plain_emoji(flag)} {lbl}", style="success", **kw))
        except Exception:
            mk.add(InlineKeyboardButton(f"{extract_plain_emoji(flag)} {lbl}", callback_data=kw["callback_data"]))
    _s = "<tg-emoji emoji-id='5453965363286925977'>📞</tg-emoji>"
    bot.send_message(chat_id, (f"{_s} <b>الدول اللي فيها أرقام بتبدأ بـ {d}:</b>" if lang == "ar"
                               else f"{_s} <b>Countries with numbers starting with {d}:</b>"),
                     parse_mode="HTML", reply_markup=mk)

def _prefix_step(msg):
    if not msg.text or msg.text.startswith("/"):
        return
    if msg.text.strip() in kb_label_actions():
        return _kb_action_router(msg)
    _prefix_search(msg.chat.id, msg.from_user.id, msg.text)

def _kb_action_router(msg, act=None):
    user_id = msg.from_user.id
    if is_banned(user_id):
        return
    if check_subscription(user_id):
        send_subscription_message_with_image(msg.chat.id, user_id)
        return
    act = act or kb_label_actions().get(msg.text.strip())
    lang = get_user_language(user_id)
    cid = msg.chat.id
    if act == "get":
        if not send_platform_menu(cid, user_id):
            bot.send_message(cid, get_welcome_text(user_id), parse_mode="HTML")
    elif act == "live":
        _send_live_traffic(cid, user_id)
    elif act == "balance":
        _send_balance_and_stat(cid, user_id)
    elif act == "refer":
        _send_refer_and_earn(cid, user_id)
    elif act == "withdraw":
        _send_withdraw_new(cid, user_id)
    elif act == "help":
        _send_help_msg(cid, user_id)
    elif act == "support":
        _send_support_msg(cid)
    elif act == "language":
        send_language_picker(cid)
    elif act == "twofa":
        _k = "<tg-emoji emoji-id='5330115548900501467'>🔑</tg-emoji>"
        m = bot.send_message(cid, (f"{_k} <b>ابعت مفتاح الـ 2FA (Secret Key)</b>\nوهبعتلك الكود على طول." if lang == "ar"
                                   else f"{_k} <b>Send your 2FA secret key</b>\nand I'll send you the code."),
                             parse_mode="HTML")
        bot.register_next_step_handler(m, _twofa_step)
    elif act in ("search", "prefix"):
        _s = "<tg-emoji emoji-id='5453965363286925977'>📞</tg-emoji>"
        m = bot.send_message(cid, (f"{_s} <b>ابعت أول أرقام الرقم (البادئة)</b>\nمثلاً: 2010" if lang == "ar"
                                   else f"{_s} <b>Send the number prefix</b>\ne.g. 2010"),
                             parse_mode="HTML")
        bot.register_next_step_handler(m, _prefix_step)

@bot.message_handler(func=lambda m: m.chat.type == "private" and m.text and m.text.strip() in kb_label_actions())
def kb_layout_buttons_handler(msg):
    """أزرار أشكال الكيبورد الجديدة (GET NUMBER / 2FA / Prefix / ...)"""
    _kb_action_router(msg)


# ─── 🌍/📱 لون كل دولة / كل منصة لوحدها ───
#   xci|c|<صفحة>       → قايمة الدول (كل زرار بلونه الحالي)
#   xcs|c|<هاش>        → اختيار لون الدولة دي
#   xcv|c|<هاش>|<لون>  → حفظ
#   (نفس الكلام بـ p للمنصات)
_XCI_PAGE = 12
_XCI_STORE = {"c": "extra_country_colors", "p": "extra_platform_colors"}

def _xci_items(kind):
    """[(المفتاح, الاسم, الأيقونة)]"""
    if kind == "c":
        return [(cid, str(info.get("display_name", cid)), extract_tg_emoji_id(info.get("flag", "")))
                for cid, info in COUNTRIES.items()]
    out = []
    try:
        for p in load_platforms():
            n = p.get("name") if isinstance(p, dict) else str(p)
            if n:
                out.append((n, n, platform_emoji_id(n)))
    except Exception:
        pass
    if not out:   # من الدول لو ملف المنصات فاضي
        seen = []
        for info in COUNTRIES.values():
            for n in info.get("platforms", []):
                if n != "General" and n not in seen:
                    seen.append(n)
        out = [(n, n, platform_emoji_id(n)) for n in seen]
    return out

def _xci_hash(key):
    return hashlib.md5(str(key).encode("utf-8")).hexdigest()[:10]

def _xci_find(kind, h):
    for item in _xci_items(kind):
        if _xci_hash(item[0]) == h:
            return item
    return None

def _xci_current(kind, key):
    return (load_bot_settings().get(_XCI_STORE[kind]) or {}).get(key, "auto")

_XCI_DOTS = {"success": "🟢", "primary": "🔵", "danger": "🔴", "default": "⚫", "auto": "♻️"}

def _xci_list_markup(kind, page):
    items = _xci_items(kind)
    pages = max(1, (len(items) + _XCI_PAGE - 1) // _XCI_PAGE)
    page = max(0, min(page, pages - 1))
    mk = InlineKeyboardMarkup(row_width=1)
    for key, name, eid in items[page * _XCI_PAGE:(page + 1) * _XCI_PAGE]:
        cur = _xci_current(kind, key)
        kw = dict(callback_data=f"xcs|{kind}|{_xci_hash(key)}")
        if cur in ("success", "primary", "danger"):
            kw["style"] = cur
        if eid:
            kw["icon_custom_emoji_id"] = eid
        try:
            mk.add(InlineKeyboardButton(f"{name}  {_XCI_DOTS.get(cur, '♻️')}", **kw))
        except Exception:
            mk.add(InlineKeyboardButton(f"{name}  {_XCI_DOTS.get(cur, '♻️')}", callback_data=kw["callback_data"]))
    nav = []
    if page > 0:
        nav.append(InlineKeyboardButton("◀️", callback_data=f"xci|{kind}|{page - 1}"))
    if pages > 1:
        nav.append(InlineKeyboardButton(f"{page + 1}/{pages}", callback_data="gs_noop"))
    if page < pages - 1:
        nav.append(InlineKeyboardButton("▶️", callback_data=f"xci|{kind}|{page + 1}"))
    if nav:
        mk.row(*nav)
    mk.add(InlineKeyboardButton("🔙 رجوع لقسم التلوين", callback_data="xc_back"))
    return mk, page

def _xci_list_text(kind):
    what = "الدول" if kind == "c" else "المنصات"
    return (f"🎨 <b>لون كل {'دولة' if kind == 'c' else 'منصة'} لوحدها</b>\n\n"
            f"دوس على أي {'دولة' if kind == 'c' else 'منصة'} واختار لونها.\n"
            f"الزرار بيظهر هنا بلون {what} الحالي:\n"
            "🟢 أخضر   🔵 أزرق   🔴 أحمر   ⚫ أسود   ♻️ تلقائي")

def _xci_edit(call, text, mk):
    try:
        bot.edit_message_text(text, call.message.chat.id, call.message.message_id, parse_mode="HTML", reply_markup=mk)
    except Exception as e:
        if "not modified" not in str(e).lower():
            bot.send_message(call.message.chat.id, text, parse_mode="HTML", reply_markup=mk)

@bot.callback_query_handler(func=lambda call: call.data.startswith("xci|"))
def xci_list_cb(call):
    if not is_admin(call.from_user.id):
        return
    _safe_answer(call)
    try:
        _, kind, page = call.data.split("|")
        page = int(page)
    except Exception:
        return
    if kind not in _XCI_STORE:
        return
    if not _xci_items(kind):
        return _safe_answer(call, "مفيش " + ("دول" if kind == "c" else "منصات") + " لسه", True)
    mk, _p = _xci_list_markup(kind, page)
    _xci_edit(call, _xci_list_text(kind), mk)

@bot.callback_query_handler(func=lambda call: call.data.startswith("xcs|"))
def xcs_pick_cb(call):
    if not is_admin(call.from_user.id):
        return
    try:
        _, kind, h = call.data.split("|")
    except Exception:
        return _safe_answer(call)
    item = _xci_find(kind, h) if kind in _XCI_STORE else None
    if not item:
        return _safe_answer(call, "❌ مش لاقيها (ممكن تكون اتشالت)", True)
    _safe_answer(call)
    key, name, eid = item
    cur = _xci_current(kind, key)
    mk = InlineKeyboardMarkup(row_width=2)
    for col, label in (("danger", "🔴 أحمر"), ("primary", "🔵 أزرق"),
                       ("success", "🟢 أخضر"), ("default", "⚫ أسود")):
        kw = dict(callback_data=f"xcv|{kind}|{h}|{col}")
        if col != "default":
            kw["style"] = col
        txt = ("✅ " if cur == col else "") + label
        try:
            mk.add(InlineKeyboardButton(txt, **kw))
        except Exception:
            mk.add(InlineKeyboardButton(txt, callback_data=kw["callback_data"]))
    mk.add(InlineKeyboardButton(("✅ " if cur == "auto" else "") + "♻️ تلقائي (اللون القديم)",
                                callback_data=f"xcv|{kind}|{h}|auto"))
    mk.add(InlineKeyboardButton("🔙 رجوع للقايمة", callback_data=f"xci|{kind}|0"))
    _xci_edit(call, f"🎨 اختار لون <b>{html.escape(name)}</b>:", mk)

@bot.callback_query_handler(func=lambda call: call.data.startswith("xcv|"))
def xcv_set_cb(call):
    if not is_admin(call.from_user.id):
        return
    try:
        _, kind, h, col = call.data.split("|")
    except Exception:
        return _safe_answer(call)
    item = _xci_find(kind, h) if kind in _XCI_STORE else None
    if not item or col not in _XCI_DOTS:
        return _safe_answer(call, "❌ مش لاقيها", True)
    key, name, _e = item
    s = load_bot_settings()
    store = s.get(_XCI_STORE[kind]) or {}
    if col == "auto":
        store.pop(key, None)
    else:
        store[key] = col
    s[_XCI_STORE[kind]] = store
    save_bot_settings(s)
    _safe_answer(call, f"✅ {name}: {_XCI_DOTS[col]}")
    # رجوع للصفحة اللي فيها العنصر
    keys = [k for k, _n, _i in _xci_items(kind)]
    page = (keys.index(key) // _XCI_PAGE) if key in keys else 0
    mk, _p = _xci_list_markup(kind, page)
    _xci_edit(call, _xci_list_text(kind), mk)

@bot.callback_query_handler(func=lambda call: call.data == "xc_back")
def xc_back_cb(call):
    if not is_admin(call.from_user.id):
        return
    _safe_answer(call)
    _xci_edit(call,
              "🖌 <b>تلوين الإضافات الجديدة</b>\n\n"
              "🟢 أخضر   🔵 أزرق   🔴 أحمر   ⚫ عادي\n"
              "♻️ تلقائي (للمنصات والدول بس) = كل منصة/دولة بلونها القديم",
              _extra_colors_markup())


@bot.callback_query_handler(func=lambda call: call.data == "xc_reset")
def xc_reset_cb(call):
    if not is_admin(call.from_user.id):
        return
    _s = load_bot_settings()
    _s.pop("extra_colors", None)
    save_bot_settings(_s)
    _safe_answer(call, "✅ رجعت الألوان الافتراضية", True)
    try:
        bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id, reply_markup=_extra_colors_markup())
    except Exception:
        pass


# ═══════════════════════════════════════════════════════════════════════
#  📱 قايمة الأرقام (الشكل الجديد - Rich)
#   ✅ Number
#   🇪🇬 Egypt 🟢
#   ┌──────────────────────┐
#   │ 🇪🇬 | +201551664463    │  ← دوسة = نسخ
#   │ 🇪🇬 | +201501595736    │
#   └──────────────────────┘
#   [ 🔄 Change Number ] [ 🌍 Change Country ] [ 👥 Group Link ↗ ] [ 🔙 Back to Main ]
# ═══════════════════════════════════════════════════════════════════════
NUM_MENU_EMOJI_IDS = {
    "title":          "5273806972871787310",   # ✅ جنب Number
    "change_number":  "6006071074041632583",
    "change_country": "5447410659077661506",
    "group_link":     "5458603043203327669",
    "back_main":      "5321334093126842469",
}

def _num_menu_labels(lang):
    lang = get_lang4(lang)
    return {"title": tr(lang, "num_title"), "cn": tr(lang, "num_cn"), "cc": tr(lang, "num_cc"),
            "gl": tr(lang, "num_gl"), "bm": tr(lang, "num_bm")}

def build_numbers_rich_html(cid, numbers, user_id, lang, custom=True, quote=True):
    info = COUNTRIES.get(cid, {})
    flag = info.get("flag", "🌍")
    plain_flag = extract_plain_emoji(flag) or "🌍"
    feid = extract_tg_emoji_id(flag)
    flag_html = _ce(feid, plain_flag) if (custom and feid) else plain_flag
    name = html.escape(str(info.get("display_name", cid)))
    L = _num_menu_labels(lang)

    plt = USERS.get(str(user_id), {}).get("platform", "") or ""
    if (not plt or plt == "General") and info.get("platforms"):
        plt = info["platforms"][0]
    plt_icon = ""
    if plt and plt != "General":
        _peid = platform_emoji_id(plt)
        plt_icon = (" " + _ce(_peid, "📱")) if (custom and _peid) else " 📱"

    title_emo = _ce(NUM_MENU_EMOJI_IDS["title"], "✅") if custom else "✅"
    rows = ""
    for n in numbers:
        dn = f"+{str(n).lstrip('+ ').strip()}"
        try:
            burned = is_number_burned(n)
        except Exception:
            burned = False
        _burn = (" " + (_ce("4981190601887188725", "🔴") if custom else "🔴")) if burned else ""
        rows += f"<tr><td>{flag_html} | <code>{html.escape(dn)}</code>{_burn}</td></tr>"
    table = f"<table bordered>{rows}</table>"
    if quote:
        table = f"<blockquote>{table}</blockquote>"
    return (f"{title_emo} <b>{L['title']}</b><br/>"
            f"{flag_html} <b>{name}</b>{plt_icon}"
            f"{table}")

def build_numbers_menu_markup(cid, lang, custom=True, user_id=None):
    L = _num_menu_labels(lang)
    links = load_button_links()
    grp_url = links.get("group_link") or "https://t.me/+amGUHQ2ABNZmYjlk"
    reroll_cb = f"direct_reroll_{cid}"
    if len(reroll_cb.encode()) > 64:
        reroll_cb = "change_number"
    mk = InlineKeyboardMarkup(row_width=1)
    items = [
        (L["cn"], dict(callback_data=reroll_cb), "change_number", "num_change_number"),
        (L["cc"], dict(callback_data="choose_country"), "change_country", "num_change_country"),
        (L["gl"], dict(url=grp_url), "group_link", "num_group_link"),
        (L["bm"], dict(callback_data="main_platforms_menu"), "back_main", "num_back_main"),
    ]
    for text, kw, ekey, ckey in items:
        full = dict(kw, **_xc_style(ckey))
        if custom and NUM_MENU_EMOJI_IDS.get(ekey):
            full["icon_custom_emoji_id"] = NUM_MENU_EMOJI_IDS[ekey]
        try:
            mk.add(InlineKeyboardButton(text, **full))
        except Exception:
            mk.add(InlineKeyboardButton(text, **kw))
    return mk

def send_numbers_menu(msg_obj, user_id, cid, numbers, lang):
    """بيبعت القايمة الجديدة ويمسح القديمة. True لو نجح، False → استخدم الشكل القديم"""
    chat_id = msg_obj.chat.id
    lang = get_lang4(user_id)   # عربي / إنجليزي / بنغالي / أردو
    # بالترتيب: (اقتباس + أزرار جوه + مميز) ... لحد أبسط شكل
    attempts = [(True, True, True), (True, True, False), (False, True, True),
                (False, False, True), (False, False, False)]
    for quote, inside, custom in attempts:
        try:
            _mk = build_numbers_menu_markup(cid, lang, custom, user_id)
            _page = build_numbers_rich_html(cid, numbers, user_id, lang, custom, quote)
            if inside:
                _page += markup_to_rich_html(_mk, custom)
            # تعديل في نفس المكان (تغيير الرقم/الدولة ما يعملش رسالة جديدة تحت)
            _mid = _show_rich_in_place(chat_id, _page, None if inside else _mk, msg_obj)
            try:
                USERS.setdefault(str(user_id), {})["numbers_msg"] = [chat_id, _mid]
            except Exception:
                pass
            return True
        except Exception as e:
            print(f"⚠️ قايمة الأرقام الجديدة ({'مميز' if custom else 'عادي'}) فشلت: {e}")
    return False


# ═══════════════════════════════════════════════════════════════════════
#  ⏰ انتهاء مدة حجز الأرقام
#   المستخدم خد أرقام ومفيش كود وصله خلال المدة (افتراضي 30 دقيقة)
#   → الأرقام بتتشال من عليه + رسالة "انتهت مدة الحجز"
#   المدة من bot_settings: "reservation_minutes" (0 = مقفول)
# ═══════════════════════════════════════════════════════════════════════
RESERVATION_EMOJI_IDS = {"title": "5805205259018048822", "new": "6006071074041632583", "country": "5447410659077661506"}

def get_reservation_minutes():
    try:
        return float(load_bot_settings().get("reservation_minutes", 30))
    except Exception:
        return 30.0

def _send_reservation_expired(uid, cid, lang):
    _L = get_lang4(uid)   # عربي / إنجليزي / بنغالي / أردو
    txt = (f"<b>{tr(_L, 'res_title')}</b> " + _ce(RESERVATION_EMOJI_IDS["title"], "⏰") + "\n"
           + tr(_L, "res_body"))
    new_cb = f"direct_reroll_{cid}" if cid and len(f"direct_reroll_{cid}".encode()) <= 64 else "choose_country"
    mk = InlineKeyboardMarkup(row_width=1)
    _gn = "Get New Number" if _L in ("en", "ar") else tr(_L, "get_new_num")
    _cc = "Change Country" if _L in ("en", "ar") else tr(_L, "num_cc")
    for label, cb, ekey, ckey in ((_gn, new_cb, "new", "res_new"),
                                  (_cc, "choose_country", "country", "res_country")):
        try:
            mk.add(InlineKeyboardButton(label, callback_data=cb,
                                        icon_custom_emoji_id=RESERVATION_EMOJI_IDS[ekey], **_xc_style(ckey)))
        except Exception:
            mk.add(InlineKeyboardButton(label, callback_data=cb))
    try:
        bot.send_message(int(uid), txt, parse_mode="HTML", reply_markup=mk)
    except Exception as e:
        if "emoji" in str(e).lower() or "entit" in str(e).lower():
            try:
                bot.send_message(int(uid), re.sub(r"<tg-emoji[^>]*>(.*?)</tg-emoji>", r"\1", txt),
                                 parse_mode="HTML", reply_markup=mk)
            except Exception:
                pass

def _reservation_expiry_worker():
    while True:
        try:
            mins = get_reservation_minutes()
            if mins > 0:
                now = time.time()
                expired = []
                for uid, u in list(USERS.items()):
                    if not isinstance(u, dict):
                        continue
                    ts = u.get("reserved_at")
                    if not ts or not (u.get("selected_numbers") or u.get("display_numbers") or u.get("selected_number")):
                        continue
                    if now - float(ts) >= mins * 60:
                        expired.append(uid)
                for uid in expired:
                    u = USERS.get(uid, {})
                    cid = u.get("selected_country", "")
                    old_msg = u.get("numbers_msg")
                    u.update({"selected_number": None, "selected_numbers": [], "display_numbers": [],
                              "reserved_at": None, "numbers_msg": None})
                    save_users()
                    if old_msg:   # امسح قايمة الأرقام القديمة
                        try:
                            bot.delete_message(old_msg[0], old_msg[1])
                        except Exception:
                            pass
                    _send_reservation_expired(uid, cid, u.get("language", "en"))
                    time.sleep(0.05)
        except Exception as e:
            print(f"⚠️ reservation expiry error: {e}")
        time.sleep(60)

threading.Thread(target=_reservation_expiry_worker, daemon=True).start()


# ═══════════════════════════════════════════════════════════════════════
#  🔗 لينكات إشعار المخزون (تشتغل حتى لو الرسالة اتحولت لقناة)
#   الزرار = https://t.me/<البوت>?start=stk_<كود>  →  الدولة + المنصة على طول
# ═══════════════════════════════════════════════════════════════════════
STOCK_LINKS_FILE = "stock_links.json"
_stock_links_lock = threading.Lock()

def _load_stock_links():
    try:
        with open(STOCK_LINKS_FILE, "r", encoding="utf-8") as f:
            d = json.load(f)
            return d if isinstance(d, dict) else {}
    except Exception:
        return {}

def make_stock_token(cid, plt=None):
    """كود قصير ثابت لكل (دولة، منصة)"""
    with _stock_links_lock:
        links = _load_stock_links()
        for tok, v in links.items():
            if v.get("cid") == cid and v.get("plt") == plt:
                return tok
        tok = uuid.uuid4().hex[:10]
        links[tok] = {"cid": cid, "plt": plt}
        with open(STOCK_LINKS_FILE, "w", encoding="utf-8") as f:
            json.dump(links, f, ensure_ascii=False, indent=1)
        return tok

_BOT_USERNAME_CACHE = {}
def get_bot_username():
    if "u" not in _BOT_USERNAME_CACHE:
        _BOT_USERNAME_CACHE["u"] = bot.get_me().username
    return _BOT_USERNAME_CACHE["u"]

def stock_deep_link(cid, plt=None):
    return f"https://t.me/{get_bot_username()}?start=stk_{make_stock_token(cid, plt)}"

def consume_pending_stock(msg_obj, user_id):
    """لو المستخدم جاي من لينك إشعار → اديله أرقام الدولة/المنصة. True لو اتنفذ"""
    u = USERS.get(str(user_id), {})
    tok = u.pop("pending_stock", None)
    if not tok:
        return False
    save_users()
    v = _load_stock_links().get(tok)
    lang = get_user_language(user_id)
    if not v or v.get("cid") not in COUNTRIES:
        _x = "<tg-emoji emoji-id='5210952531676504517'>❌</tg-emoji>"
        bot.send_message(msg_obj.chat.id, (f"{_x} الأرقام دي خلصت أو اتشالت." if lang == "ar"
                         else f"{_x} These numbers are no longer available."), parse_mode="HTML")
        return False
    if v.get("plt") and v["plt"] != "General":
        USERS.setdefault(str(user_id), {})["platform"] = v["plt"]
        save_users()
    _assign_number(msg_obj, user_id, v["cid"], lang)
    return True


@bot.callback_query_handler(func=lambda call: call.data.startswith("stkp|"))
def stock_platform_go_cb(call):
    """زرار إشعار المخزون: دولة + منصة معينة → رقم على طول"""
    user_id = call.from_user.id
    if check_subscription(user_id):
        bot.answer_callback_query(call.id, "❌ Subscribe first!", show_alert=True)
        return
    try:
        _, cid_short, idx = call.data.split("|", 2)
        idx = int(idx)
    except Exception:
        return bot.answer_callback_query(call.id)
    full_cid = cid_short if cid_short in COUNTRIES else next((k for k in COUNTRIES if k.startswith(cid_short)), None)
    if not full_cid:
        bot.answer_callback_query(call.id, "❌ No numbers available!", show_alert=True)
        return
    bot.answer_callback_query(call.id)
    plts = COUNTRIES[full_cid].get("platforms", [])
    if 0 <= idx < len(plts) and plts[idx] != "General":
        USERS.setdefault(str(user_id), {})["platform"] = plts[idx]
        save_users()
    _assign_number(call.message, user_id, full_cid, get_user_language(user_id))


@bot.callback_query_handler(func=lambda call: call.data == "add_balance_otp")
def add_balance_otp_callback(call):
    """زر Add $0.003 تحت كود OTP"""
    user_id = call.from_user.id
    lang = get_user_language(user_id)
    try:
        _ref_settings = load_referral_settings()
        bonus = _ref_settings.get("code_bonus", 0.003)
        _ref_data = load_referrals()
        u_key = str(user_id)
        if u_key not in _ref_data:
            _ref_data[u_key] = {"balance": 0.0, "referrals": [], "total_earned": 0.0}
        _ref_data[u_key]["balance"] = round(_ref_data[u_key].get("balance", 0.0) + bonus, 6)
        _ref_data[u_key]["total_earned"] = round(_ref_data[u_key].get("total_earned", 0.0) + bonus, 6)
        save_referrals(_ref_data)
        msg_txt = f"✅ تمت إضافة ${bonus:.3f} لرصيدك!" if lang == "ar" else f"✅ ${bonus:.3f} added to your balance!"
        bot.answer_callback_query(call.id, msg_txt, show_alert=True)
    except Exception as e:
        bot.answer_callback_query(call.id, "✅ Done!", show_alert=False)


@bot.callback_query_handler(func=lambda call: call.data.startswith("copy_"))
def handle_copy_callback(call):
    otp = call.data.split("_", 1)[1]
    if otp.startswith("otp_"):   # زرار copy_otp_ كان بيظهر "otp_123456" بدل الكود
        otp = otp[4:]

    bot.answer_callback_query(call.id, f"{otp}", show_alert=True)


DEFAULT_OTP_EXTRA_TEMPLATE = (
    "\n\n📝 <b>الرسالة الأصلية:</b>\n"
    "<code>{message}</code>"
)


def add_optional_otp_extra(base_message, number, otp_code, sms_text, service_name):
    """Append an admin-controlled optional section to the user OTP message."""
    settings = load_bot_settings()
    if not settings.get("otp_extra_enabled", False):
        return base_message
    template = settings.get("otp_extra_template") or DEFAULT_OTP_EXTRA_TEMPLATE
    values = {
        "{code}": html.escape(str(otp_code or "")),
        "{number}": html.escape(str(number or "")),
        "{message}": html.escape(str(sms_text or "")),
        "{service}": html.escape(str(service_name or "")),
    }
    for placeholder, value in values.items():
        template = template.replace(placeholder, value)
    return f"{base_message}{template}"


@bot.callback_query_handler(func=lambda call: call.data.startswith("copy_otp_"))
def copy_otp_callback(call):
    otp_code = call.data.replace("copy_otp_", "")
    bot.answer_callback_query(call.id, f"✅ Code: {otp_code}", show_alert=True)

def get_group_delete_delay():
    """جيب وقت حذف الكود من الجروب بالثواني"""
    return load_bot_settings().get("group_delete_delay", 300)

def auto_delete_message(chat_id, message_id, delay=None):
    if delay is None:
        delay = get_group_delete_delay()
    def delete():
        time.sleep(delay)
        try: bot.delete_message(chat_id, message_id)
        except: pass
    threading.Thread(target=delete, daemon=True).start()


original_send = bot.send_message
def hooked_send(chat_id, *args, **kwargs):
    msg = original_send(chat_id, *args, **kwargs)
    if isinstance(chat_id, (int, str)) and (int(chat_id) < 0 or str(chat_id).startswith("-100")):
        auto_delete_message(int(chat_id), msg.message_id)
    return msg
bot.send_message = hooked_send


def detect_text_language(text):
    if not text: return "English"
    import re as _r
    t = text.strip()
    if _r.search(r'[\u0600-\u06FF]', t): return "Arabic"
    if _r.search(r'[\u4e00-\u9fff]', t): return "Chinese"
    if _r.search(r'[\u0900-\u097F]', t): return "Hindi"
    if _r.search(r'[\u0400-\u04FF]', t): return "Russian"
    if _r.search(r'[\u3040-\u30FF]', t): return "Japanese"
    if _r.search(r'[\uAC00-\uD7AF]', t): return "Korean"
    if _r.search(r'[\u0E00-\u0E7F]', t): return "Thai"
    if _r.search(r'[\u1000-\u109F]', t): return "Burmese"
    tl = t.lower()
    if any(c in tl for c in ['ñ','á','é','í','ó','ú','¿']): return "Spanish"
    if any(c in tl for c in ['à','â','ç','è','ê','ë']): return "French"
    if any(c in tl for c in ['ä','ö','ü','ß']): return "German"
    return "English"

SERVICE_MAP_OTP = {
    "whatsapp":   ("WS",  "5233354831984353090"),
    "واتساب":     ("WS",  "5233354831984353090"),
    "telegram":   ("TG",  "5330237710655306682"),
    "تيليجرام":   ("TG",  "5330237710655306682"),
    "facebook":   ("FB",  "5323261730283863478"),
    "فيسبوك":     ("FB",  "5323261730283863478"),
    "instagram":  ("IG",  "6055534429978238683"),
    "انستقرام":   ("IG",  "6055534429978238683"),
    "tiktok":     ("TT",  "5327982530702359565"),
    "تيك توك":    ("TT",  "5327982530702359565"),
    "snapchat":   ("SC",  "5330248916224983855"),
    "سناب شات":   ("SC",  "5330248916224983855"),
    "google":     ("GG",  "5359758030198031389"),
    "gmail":      ("GG",  "5359758030198031389"),
    "twitter":    ("TW",  "5393608179286297620"),
    "discord":    ("DC",  "5325612636467903082"),
    "apple":      ("AP",  "6269378983335303174"),
    "netflix":    ("NF",  "5318911503938634641"),
    "paypal":     ("PP",  "5364111181415996352"),
    "microsoft":  ("MS",  "5370857634440170316"),
    "amazon":     ("AZ",  "5346056560537779652"),
    "imo":        ("IM",  "6300798614725727117"),
    "ايمو":       ("IM",  "6300798614725727117"),
    "youtube":    ("YT",  "5334681713316479679"),
    "visa":       ("VISA","5364075889669718872"),
    "mastercard": ("MC",  "5364036341610858181"),
    "viber":      ("VB",  "5332449498553663205"),
    "line":       ("LN",  "5323608076446613036"),
    "kakaotalk":  ("KK",  "5334933574493683027"),
    "kakao":      ("KK",  "5334933574493683027"),
    "wechat":     ("WC",  "5333252412361043082"),
    "reddit":     ("RD",  "5330321861949539755"),
    "linkedin":   ("LI",  "5346024520081751155"),
    "spotify":    ("SP",  "5346074681004801565"),
    "twitch":     ("TV",  "5334678011054669335"),
    "zoom":       ("ZM",  "5349328830039496657"),
    "uber":       ("UB",  "5332806467195189606"),
    "bitcoin":    ("BTC", "5359584650958226302"),
    "ethereum":   ("ETH", "5359321266383766546"),
    "airbnb":     ("AB",  "5336606809736506670"),
    "github":     ("GH",  "5346181118884331907"),
    "slack":      ("SL",  "5363899233369868662"),
    "notion":     ("NT",  "5364199932620194408"),
    "figma":      ("FG",  "5357286671656176924"),
    "blender":    ("BL",  "5364290083983736876"),
}


def number_file_label(number):
    """رقم الملف اللي الرقم ده جاي منه (مثلاً «3» لـ Yemen 3).
       الأول من المستخدم اللي ماسك الرقم (سريع)، وبعدين من الملفات نفسها"""
    d = re.sub(r"\D", "", str(number or ""))
    if not d:
        return None

    def _label_of(info):
        idx = info.get("file_index")
        if idx not in (None, "", 0, "0", 1, "1"):
            return str(idx)
        m = re.search(r"(\d+)\s*$", str(info.get("display_name", "")))
        return m.group(1) if m else None

    try:
        for _uid, _u in list(USERS.items()):
            if not isinstance(_u, dict):
                continue
            _sel = list(_u.get("selected_numbers") or []) + list(_u.get("display_numbers") or [])
            if _u.get("selected_number"):
                _sel.append(_u["selected_number"])
            if any(re.sub(r"\D", "", str(x)) == d for x in _sel):
                _info = COUNTRIES.get(_u.get("selected_country") or "", {})
                if _info:
                    return _label_of(_info)
                break
    except Exception:
        pass
    idx = get_number_file_index(number)
    return idx if idx not in ("1", "0") else None

def get_number_file_index(number, country_name=None, region_code=None):
    target = re.sub(r'\D', '', str(number or ''))
    if not target:
        return None
    try:
        candidates = []
        for _cid, _info in COUNTRIES.items():
            if not isinstance(_info, dict):
                continue
            _code = re.sub(r'\D', '', str(_info.get('code', '')))
            if _code and not (target.startswith(_code) or (region_code and _code == re.sub(r'\D', '', str(region_code)))):
                continue
            _file = _info.get('file')
            if _file:
                candidates.append((_info, _file))
        for _info, _file in candidates:
            try:
                with open(_file, 'r', encoding='utf-8', errors='ignore') as _fh:
                    for _line in _fh:
                        _n = re.sub(r'\D', '', _line)
                        if _n and (_n == target or _n.endswith(target) or target.endswith(_n)):
                            _idx = _info.get('file_index')
                            return str(_idx) if _idx is not None else None
            except (OSError, TypeError):
                continue
    except Exception:
        return None
    return None

def format_otp_message_v2(number, sms_text, service_name="[TG]", otp_code=None, is_group=False, user_lang=None, bot_uid="", tg_user_id="", reward=None, balance=None, file_label=None):
    country_name, flag, region_code = detect_country_from_number(number)
    masked = mask_number(number)
    otp_text = otp_code if otp_code and otp_code != "N/A" else "----"
    # Default: unknown service emoji
    lbl, eid = "Service", "5422367288890248751"
    for kw,(l,e) in SERVICE_MAP_OTP.items():
        if kw in (sms_text or "").lower():
            lbl, eid = l, e
            break
    else:
        raw = str(service_name).strip("[]").strip()
        if raw and not raw.startswith("<"): lbl = raw.upper()
        for kw,(l,e) in SERVICE_MAP_OTP.items():
            if kw in str(service_name).lower():
                lbl, eid = l, e
                break
    sico = f"<tg-emoji emoji-id='{eid}'>📞</tg-emoji>"
    plain_flag = extract_plain_emoji(flag)
    flag_eid = extract_tg_emoji_id(flag)
    flag_display = f"<tg-emoji emoji-id='{flag_eid}'>{plain_flag}</tg-emoji>" if flag_eid else plain_flag
    mlang = detect_text_language(sms_text or "")

    # ─── شكل الجروب ───
    if is_group:
        full_number = str(number).lstrip("+")
        if file_label is None:
            file_label = number_file_label(number)
        country_display = str(country_name or region_code or "Unknown").strip()
        if file_label and country_display and country_display.lower() != "unknown":
            country_display = f"{country_display.upper()} ({file_label})"
        elif country_display and country_display.lower() != "unknown":
            country_display = country_display.upper()
        else:
            country_display = str(region_code or "Unknown").upper()
        unknown_grp = (lbl in ("Service", "SMS", "service", "") or eid == "5422367288890248751")
        lang_labels = {
            "Arabic": "Arabic", "English": "English", "Russian": "Russian",
            "Chinese": "Chinese", "Hindi": "Hindi", "Japanese": "Japanese",
            "Korean": "Korean", "Thai": "Thai", "Burmese": "Burmese",
            "Spanish": "Spanish", "French": "French", "German": "German",
            "Indonesian": "Indonesian",
        }
        lang_display = lang_labels.get(mlang, "English")
        speaker_eid = "5388632425314140043"
        num_digits = full_number.lstrip("+")
        if len(num_digits) >= 8:
            num_display = f"+{num_digits[:4]}••{num_digits[-4:]}"
        else:
            num_display = f"+{num_digits}"
        if unknown_grp:
            # خدمة مجهولة: 🇬🇭 GH | 😶 Authmsg +2335••0468 | 🔈 English
            raw_svc = str(service_name).strip("[]").strip()
            
            # محاولة استخراج اسم المنصة من SMS text
            if not raw_svc or raw_svc in ("Service","SMS","TG","", "Unknown 🌐"):
                # ابحث عن أسماء منصات معروفة في النص
                sms_lower = (sms_text or "").lower()
                service_names = {
                    "authmsg": "Authmsg",
                    "auth": "Auth",
                    "verification": "Verification",
                    "confirm": "Confirm",
                    "code": "Code",
                    "pin": "PIN",
                    "otp": "OTP",
                    "verify": "Verify",
                    "account": "Account",
                }
                svc_display_name = "SMS"
                for key, display in service_names.items():
                    if key in sms_lower:
                        svc_display_name = display
                        break
            else:
                svc_display_name = raw_svc if raw_svc not in ("Unknown 🌐",) else "SMS"
            
            num_fox = "<tg-emoji emoji-id='5116512467194741904'>🦊</tg-emoji>"
            num_raw = full_number.lstrip("+")
            num_prefix = num_raw[:3]
            num_suffix = num_raw[-4:]
            msg_text = (
                f"╭────── <tg-emoji emoji-id='5084613633418199991'>✨</tg-emoji> ──────╮\n"
                f"│{flag_display} <b>{country_display}</b> <b>+{num_prefix}</b>{num_fox}<b>{num_suffix}</b> <b>#{lang_display[:2].upper()}</b>\n"
                f"╰────── <tg-emoji emoji-id='5208575460551710333'>🦊</tg-emoji> ──────╯\n"
            )
        else:
            # خدمة معروفة
            svc_icon = f"<tg-emoji emoji-id='{eid}'>📱</tg-emoji>"
            num_fox = "<tg-emoji emoji-id='5116512467194741904'>🦊</tg-emoji>"
            num_raw = full_number.lstrip("+")
            num_prefix = num_raw[:3]
            num_suffix = num_raw[-4:]
            msg_text = (
                f"╭────── <tg-emoji emoji-id='5084613633418199991'>✨</tg-emoji> ──────╮\n"
                f"│{flag_display} <b>{country_display}</b> <b>+{num_prefix}</b>{num_fox}<b>{num_suffix}</b> <b>#{lang_display[:2].upper()}</b> {svc_icon}\n"
                f"╰────── <tg-emoji emoji-id='5208575460551710333'>🦊</tg-emoji> ──────╯\n"
            )
        return (msg_text, full_number, otp_code)

    # ─── شكل المستخدم ───
    full_num_display = str(number).lstrip("+")

    if otp_text != "----":
        otp_clean = str(otp_text).replace("-", "").replace(" ", "")
        mid = len(otp_clean) // 2
        otp_formatted = f"{otp_clean[:mid]}-{otp_clean[mid:]}" if mid > 0 else otp_clean
    else:
        otp_formatted = "----"

    if reward is None:
        try:
            _ref_settings = load_referral_settings()
            reward = _ref_settings.get("code_bonus", 0.0020)
        except Exception:
            reward = 0.0020
    if balance is None:
        balance = reward

    reward_val = float(reward)
    if reward_val < 0.01:
        reward_display = f"+{reward_val:.4f}$"
    else:
        reward_display = f"+{reward_val:.2f}$"

    # ── شكل الكود للمستخدم ──
    # معروفة: 🇳🇴 Norway | 📱 +4740383569
    # مجهولة: 🇳🇴 Norway | 😶 IMO | +4740383569
    
    unknown_service = (lbl in ("Service", "SMS", "service", "") or eid == "5422367288890248751")

    if unknown_service:
        # استخرج الاسم الأصلي من service_name
        raw_svc = str(service_name).strip("[]").strip()
        
        # محاولة استخراج اسم المنصة من SMS text
        if not raw_svc or raw_svc in ("Service", "SMS", "TG", "", "Unknown 🌐"):
            sms_lower = (sms_text or "").lower()
            service_names = {
                "authmsg": "Authmsg",
                "auth": "Auth",
                "verification": "Verification",
                "confirm": "Confirm",
                "code": "Code",
                "pin": "PIN",
                "otp": "OTP",
                "verify": "Verify",
                "account": "Account",
            }
            svc_display_name = ""
            for key, display in service_names.items():
                if key in sms_lower:
                    svc_display_name = display
                    break
        else:
            svc_display_name = raw_svc if raw_svc not in ("Unknown 🌐",) else ""
        
        # شكل المستخدم الجديد - إطار مع الرقم والايموجي في المنتصف
        display_country = country_name if country_name and country_name != "Unknown" else ""
        num_digits = full_num_display
        num_mid = len(num_digits) // 2
        num_first = num_digits[:num_mid]
        num_last = num_digits[num_mid:]
        num_emoji = "<tg-emoji emoji-id='5116512467194741904'>🔥</tg-emoji>"
        svc_part = ""
        if svc_display_name:
            svc_part = f" {svc_display_name}"
        lang_code = mlang[:2].upper() if mlang else "EN"
        return (
            f"╭────── <tg-emoji emoji-id='5084613633418199991'>✨</tg-emoji> ──────╮\n"
            f"│{flag_display} <b>#{region_code}</b> <b>{num_first}</b>{num_emoji}<b>{num_last}</b> <b>#{lang_code}</b>{svc_part}\n"
            f"╰────── <tg-emoji emoji-id='5208575460551710333'>🦊</tg-emoji> ──────╯"
        )
    else:
        # خدمة معروفة: إطار مع الرقم والايموجي في المنتصف
        display_country = country_name if country_name and country_name != "Unknown" else ""
        svc_icon = f"<tg-emoji emoji-id='{eid}'>📱</tg-emoji>"
        num_digits = full_num_display
        num_mid = len(num_digits) // 2
        num_first = num_digits[:num_mid]
        num_last = num_digits[num_mid:]
        num_emoji = "<tg-emoji emoji-id='5116512467194741904'>🔥</tg-emoji>"
        lang_code = mlang[:2].upper() if mlang else "EN"
        return (
            f"╭────── <tg-emoji emoji-id='5084613633418199991'>✨</tg-emoji> ──────╮\n"
            f"│{flag_display} <b>#{region_code}</b> <b>{num_first}</b>{num_emoji}<b>{num_last}</b> <b>#{lang_code}</b> {svc_icon}\n"
            f"╰────── <tg-emoji emoji-id='5208575460551710333'>🦊</tg-emoji> ──────╯"
        )


# ═══════════════════════════════════════════════════════════════════════
#  🆕 رسالة الكود للمستخدم (الشكل الجديد - Rich Message)
#   ╭── ✨ ──╮ │🇪🇬 #EG 201🔥0473 #AR 🟢│ ╰── 🦊 ──╯
#   ▌💬 نص الرسالة كامل
#   ▌⏰ ~ 2026-12-05 01:32:55
#   [ 💲 456489 ]  ← زرار نسخ أزرق
#   | ✅ Added   | $0.001 |
#   | 💵 Balance | $0.003 |
#   | 🎁 المكافأة الجاية | فاضلك 9 أكواد |
#  لو فشل لأي سبب → بيرجع تلقائي للشكل القديم
# ═══════════════════════════════════════════════════════════════════════
USER_RICH_EMOJI_IDS = {
    "sms":     "5443038326535759644",   # 💬 قبل نص الرسالة
    "time":    "5805205259018048822",   # ⏰ الوقت
    "copy":    "5330115548900501467",   # أيقونة زرار نسخ الكود
    "added":   "5273806972871787310",   # ✅ Added
    "balance": "5409048419211682843",   # 💵 Balance
    "reward":  "5193085063998224234",   # 🎁 المكافأة الجاية
    "codes":   "5413879192267805083",   # 🕒 عدد الأكواد (لو المكافأة مقفولة)
    "withdraw": "5472250091332993630",  # 💳 باقي على السحب
}

def get_min_withdrawal():
    """الحد الأدنى للسحب زي ما الأدمن محدده"""
    try:
        return float(load_referral_settings().get("min_withdrawal", 0.5) or 0)
    except Exception:
        return 0.5

def _wd_label(lang):
    return tr(lang, "wd_left")

def _wd_value(balance, lang):
    """نسخة HTML بالإيموجي المميز (للرسالة القديمة الاحتياطية)"""
    return _wd_value_html(balance, lang, lambda k, fb: _ce(USER_RICH_EMOJI_IDS.get(k), fb))

def _wd_value_html(balance, lang, ce):
    remaining = get_min_withdrawal() - float(balance or 0)
    if remaining <= 0:
        return ce("added", "✅") + " " + tr(lang, "wd_ready")
    return _money(remaining)
USER_RICH_SHOW_LINK_BUTTONS = False   # True = يظهر زرار القناة + البوت تحت الجدول

def _money(v):
    v = float(v or 0)
    return f"${v:.3f}" if v >= 0.001 or v == 0 else f"${v:.4f}"

def _ar_codes(n):
    if n == 1: return "كود واحد"
    if n == 2: return "كودين"
    if 3 <= n <= 10: return f"{n} أكواد"
    return f"{n} كود"

def get_milestone_info(user_id, include_current=True):
    """(every, bonus, remaining, total_codes) - المكافأة الجاية كل X كود"""
    s = load_referral_settings()
    every = int(s.get("milestone_every", 10) or 0)
    bonus = float(s.get("milestone_bonus", 0) or 0)
    try:
        total = int(load_referrals().get(str(user_id), {}).get("codes_received", 0))
    except Exception:
        total = 0
    if include_current:
        total += 1   # الكود الحالي (الرسالة بتتبعت قبل add_code_bonus)
    remaining = (every - (total % every)) if every > 0 else 0
    return every, bonus, remaining, total

def build_user_otp_rich_html(number, sms_text, service_name, otp_code, user_id,
                             reward, balance, user_lang="en", custom=True, inside_buttons=True, quote=True):
    E = USER_RICH_EMOJI_IDS if custom else {}
    ce = lambda k, fb: _ce(E.get(k), fb)
    q = lambda v: html.escape(str(v), quote=True)

    # الهيدر (الإطار) من نفس الدالة القديمة
    header = format_otp_message_v2(number, sms_text or "", service_name or "[📱]", otp_code,
                                   is_group=False, user_lang=user_lang, reward=reward, balance=balance)
    if not custom:
        header = re.sub(r"<tg-emoji[^>]*>(.*?)</tg-emoji>", r"\1", header)
    header = header.strip().replace("\n", "<br/>")

    sms_html = html.escape(str(sms_text or "").strip()).replace("\n", "<br/>") or "—"
    now_txt = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    out = (
        f"{header}"
        f"<blockquote>{ce('sms', '💬')} {sms_html}</blockquote>"
        f"<blockquote>• {ce('time', '⏰')} ~ {now_txt}</blockquote>"
    )

    otp_raw = _otp_clean(otp_code)
    copy_val = otp_raw.replace("-", "").replace(" ", "") if otp_raw else ""
    if inside_buttons and copy_val:
        out += (f'<tg-button-row><tg-button type="copy_text" text="{q(copy_val)}"{_style_attr(get_extra_color("otp_copy"))}>'
                f'{ce("copy", "💲")} {html.escape(copy_val)}</tg-button></tg-button-row>')

    # الصف التالت: المكافأة الجاية (لو مفعلة) أو عدد الأكواد
    every, m_bonus, remaining, total = get_milestone_info(user_id)
    user_lang = get_lang4(user_id)   # عربي / إنجليزي / بنغالي / أردو
    is_ar = (user_lang == "ar")
    if every > 0 and m_bonus > 0:
        r3_label = tr(user_lang, "next_reward")
        r3_val = (f"فاضلك {_ar_codes(remaining)}" if is_ar
                  else (f"{remaining} code{'s' if remaining != 1 else ''} left" if user_lang == "en"
                        else tr(user_lang, "codes_left", n=remaining)))
        r3_icon = ce("reward", "🎁")
    else:
        r3_label = tr(user_lang, "your_codes")
        r3_val = str(total)
        r3_icon = ce("codes", "📊")

    out += (
        ("<blockquote>" if quote else "") +
        "<table bordered>"
        f"<tr><td>{ce('added', '✅')} Added</td><td align=\"center\"><b>{_money(reward)}</b></td></tr>"
        f"<tr><td>{ce('balance', '💲')} Balance</td><td align=\"center\"><b>{_money(balance)}</b></td></tr>"
        f"<tr><td>{r3_icon} {r3_label}</td><td align=\"center\"><b>{html.escape(r3_val)}</b></td></tr>"
        f"<tr><td>{ce('withdraw', '💳')} {html.escape(_wd_label(user_lang))}</td>"
        f"<td align=\"center\"><b>{_wd_value_html(balance, user_lang, ce)}</b></td></tr>"
        "</table>" + ("</blockquote>" if quote else "")
    )

    if inside_buttons and USER_RICH_SHOW_LINK_BUTTONS:
        (ch_name, ch_url), (bt_name, bt_url) = _btn_info()
        out += (f'<tg-button-row>'
                f'<tg-button type="url" url="{q(bt_url)}" style="success">{html.escape(bt_name)}</tg-button>'
                f'<tg-button type="url" url="{q(ch_url)}" style="danger">{html.escape(ch_name)}</tg-button>'
                f'</tg-button-row>')
    return out

def _user_rich_keyboard(otp_code, custom=True):
    """احتياطي: نفس الأزرار بس تحت الرسالة"""
    otp_raw = _otp_clean(otp_code)
    if not otp_raw and not USER_RICH_SHOW_LINK_BUTTONS:
        return None
    mk = InlineKeyboardMarkup(row_width=2)
    if otp_raw:
        cv = otp_raw.replace("-", "").replace(" ", "")
        kw = dict(copy_text=CopyTextButton(text=cv), **_xc_style("otp_copy"))
        if custom:
            kw["icon_custom_emoji_id"] = USER_RICH_EMOJI_IDS["copy"]
        try:
            mk.add(InlineKeyboardButton(cv, **kw))
        except Exception:
            mk.add(InlineKeyboardButton(cv, callback_data=f"copy_{cv}"))
    if USER_RICH_SHOW_LINK_BUTTONS:
        (ch_name, ch_url), (bt_name, bt_url) = _btn_info()
        mk.row(InlineKeyboardButton(bt_name, url=bt_url), InlineKeyboardButton(ch_name, url=ch_url))
    return mk

def send_user_otp_rich(chat_id, number, sms_text, service_name, otp_code, reward, balance, user_lang="en"):
    """بيجرب: (مميز + أزرار جوه) ← (عادي + أزرار جوه) ← (مميز + أزرار تحت) ← (عادي + أزرار تحت)"""
    errors = []
    for inside, custom, quote in ((True, True, True), (True, True, False), (True, False, False),
                                  (False, True, False), (False, False, False)):
        try:
            return _send_rich_html(
                chat_id,
                build_user_otp_rich_html(number, sms_text, service_name, otp_code, chat_id,
                                         reward, balance, user_lang, custom, inside, quote),
                None if inside else _user_rich_keyboard(otp_code, custom),
            )
        except Exception as e:
            errors.append(f"{inside}/{custom}: {e}")
            if any(w in str(e).lower() for w in ("chat not found", "forbidden", "blocked", "deactivated")):
                break
    raise RuntimeError(" | ".join(errors))


@bot.message_handler(commands=["language", "lang", "lan"])
def language_command(msg):
    user_id = msg.from_user.id
    channels = check_subscription(user_id)
    if channels:
        send_subscription_message_with_image(msg.chat.id, user_id)
        return
    _send_language_selector(msg.chat.id, user_id)


@bot.message_handler(commands=["help"])
def help_command(msg):
    user_id = msg.from_user.id
    channels = check_subscription(user_id)
    if channels:
        send_subscription_message_with_image(msg.chat.id, user_id)
        return
    _send_help_msg(msg.chat.id, user_id)


@bot.message_handler(commands=["start"])
def start(msg):
    threading.Thread(target=_start_handler, args=(msg,), daemon=True).start()

def _start_handler(msg):
    user_id = msg.from_user.id
    if is_banned(user_id):
        bot.reply_to(msg, t(user_id, "banned"))
        return
    if msg.chat.type == "private":
        referrer_id = None
        if msg.text and len(msg.text.split()) > 1:
            param = msg.text.split()[1]
            if param.startswith("ref_"):
                try:
                    referrer_id = int(param.replace("ref_",""))
                    if referrer_id == user_id: referrer_id = None
                except: referrer_id = None

        is_new_user = str(user_id) not in USERS
        if is_new_user:
            if referrer_id:
                USERS[str(user_id)] = {"selected_country":None,"selected_number":None,"join_date":datetime.now().strftime('%Y-%m-%d'),"activations":0,"language":"en","pending_referrer":referrer_id}
            else:
                USERS[str(user_id)] = {"selected_country":None,"selected_number":None,"join_date":datetime.now().strftime('%Y-%m-%d'),"activations":0,"language":"en"}
            save_users()

            # تم إيقاف إشعار الأدمن عند دخول مستخدم جديد بناءً على طلب المالك.

        # 🔗 جاي من زرار إشعار مخزون (من البوت أو القناة) → احفظه لحد ما يخلص الاشتراك/اللغة
        if msg.text and len(msg.text.split()) > 1 and msg.text.split()[1].startswith("stk_"):
            USERS.setdefault(str(user_id), {})["pending_stock"] = msg.text.split()[1][4:]
            save_users()

        # 1️⃣ أول حاجة: الاشتراك الإجباري
        channels = check_subscription(user_id)
        if channels:
            send_subscription_message_with_image(msg.chat.id, user_id)
            return

        # 2️⃣ لو مستخدم جديد ولسه ما اختارش لغة: اختيار اللغة
        user_lang_set = USERS.get(str(user_id), {}).get("lang_chosen", False)
        if not user_lang_set:
            send_language_picker(msg.chat.id)
            return

        # 3️⃣ معالجة الإحالة للمستخدم الجديد
        if referrer_id and is_new_user:
            process_referral(user_id, referrer_id)
            try:
                settings_ref = load_referral_settings()
                _cb = settings_ref.get("code_bonus", 0.003)
                bot.send_message(user_id,
                    f"🎉 <b>Welcome!</b> You joined via a referral link!\n\n"
                    f"<tg-emoji emoji-id='5888663955412359816'>🔥</tg-emoji> Earn <b>+${_cb:.3f}</b> for each OTP you receive!",
                    parse_mode="HTML")
            except: pass

        if str(user_id) in USERS:
            USERS[str(user_id)]["last_seen"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            save_users()

        USERS.setdefault(str(user_id), {})
        USERS[str(user_id)]["welcome_shown"] = True
        save_users()

        # 🔗 جاي من زرار إشعار مخزون → على الأرقام على طول
        if USERS[str(user_id)].get("pending_stock") and consume_pending_stock(msg, user_id):
            return

        # 4️⃣ الخدمات — أول الأزرار الأرضية بعدين المنصات
        user_obj = msg.from_user
        lang = get_user_language(user_id)
        welcome_msg = get_mody_welcome_msg(user_obj, get_lang4(user_id))
        
        # إرسال الأزرار الأرضية فقط مع رسالة الترحيب
        bot.send_message(msg.chat.id, welcome_msg, parse_mode="HTML", reply_markup=get_main_reply_keyboard(user_id))
    else:
        if is_admin(user_id):
            bot.send_message(msg.chat.id, t(user_id,"group_hello_admin"), parse_mode="HTML")
        else:
            bot.send_message(msg.chat.id, t(user_id,"group_hello"), parse_mode="HTML")


@bot.message_handler(commands=["takenumber"])
def getnumber_command(msg):
    user_id = msg.from_user.id
    if is_banned(user_id):
        bot.reply_to(msg, t(user_id, "banned"))
        return
    if msg.chat.type != "private":
        return
    channels = check_subscription(user_id)

    if channels:
        send_subscription_message_with_image(msg.chat.id, user_id)
        return
    if not send_platform_menu(msg.chat.id, user_id):
        bot.send_message(msg.chat.id, get_welcome_text(user_id), parse_mode="HTML")

@bot.callback_query_handler(func=lambda call: call.data.startswith("set_lang_"))
def set_language_callback(call):
    user_id = call.from_user.id
    selected_lang = call.data.replace("set_lang_", "")  # en / ar / bn / id / hi / ur / es

    if str(user_id) not in USERS:
        USERS[str(user_id)] = {"selected_country": None, "selected_number": None, "language": selected_lang, "activations": 0, "join_date": datetime.now().strftime('%Y-%m-%d'), "lang_chosen": True}
    else:
        USERS[str(user_id)]["language"] = selected_lang
        USERS[str(user_id)]["lang_chosen"] = True
    save_users()

    pending_referrer = USERS[str(user_id)].pop("pending_referrer", None)
    if pending_referrer:
        process_referral(user_id, pending_referrer)

    # رسالة تأكيد تغيير اللغة حسب اللغة المختارة
    _lang_confirm = {
        "en": "Language set to English ✅",
        "ar": "تم تغيير اللغة إلى العربية ✅",
        "bn": "ভাষা বাংলায় সেট করা হয়েছে ✅",
        "id": "Bahasa diatur ke Indonesia ✅",
        "hi": "भाषा हिंदी में सेट की गई ✅",
        "ur": "زبان اردو میں سیٹ کر دی گئی ✅",
        "es": "Idioma configurado en Español ✅",
    }
    bot.answer_callback_query(call.id, _lang_confirm.get(selected_lang, "Language changed ✅"), show_alert=False)

    try:
        bot.delete_message(call.message.chat.id, call.message.message_id)
    except:
        pass

    USERS[str(user_id)]["last_seen"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    save_users()

    user_obj = call.from_user
    lang = get_lang4(user_id)   # الترحيب بالبنغالي/الأردو كمان
    welcome_msg = get_mody_welcome_msg(user_obj, lang)
    
    # إرسال رسالة الترحيب مع الكيبورد المحدث حسب اللغة الجديدة
    bot.send_message(call.message.chat.id, welcome_msg, parse_mode="HTML", reply_markup=get_main_reply_keyboard(user_id))

    # 🔗 كان جاي من زرار إشعار مخزون → على الأرقام على طول
    if USERS.get(str(user_id), {}).get("pending_stock") and not check_subscription(user_id):
        consume_pending_stock(call.message, user_id)


@bot.callback_query_handler(func=lambda call: call.data == "show_instructions")
def show_instructions_callback(call):
    user_id = call.from_user.id
    lang = get_user_language(user_id)
    
    settings = load_referral_settings()
    code_bonus = settings.get("code_bonus", 0.01)
    referral_bonus = settings.get("referral_bonus", 0.005)
    min_withdrawal = settings.get("min_withdrawal", 0.5)
    
    if lang == 'ar':
        instructions_text = f"""📖 <b>دليل استخدام البوت</b>

━━━━━━ <b>📱 استلام الأكواد</b> ━━━━━━

1️⃣ <b>اختيار الدولة:</b>
   • اضغط على "Take a number"
   • اختر الدولة التي تريدها

2️⃣ <b>اختيار الرقم:</b>
   • ستظهر لك الأرقام المتاحة
   • اختر الرقم المناسب

3️⃣ <b>استلام الكود:</b>
   • استخدم الرقم للتسجيل في أي موقع/تطبيق
   • سيصلك الكود تلقائياً هنا في البوت

━━━━━━ <b>💰 نظام الأرباح</b> ━━━━━━

💎 <b>بونص الكود:</b>
   • تحصل على <b>${format_decimal(code_bonus)}</b> عن كل كود تستلمه

👥 <b>بونص الإحالة:</b>
   • شارك رابط الإحالة مع أصدقائك
   • عندما ينضم صديقك عبر رابطك
   • تحصل على <b>${referral_bonus:.2f}</b> مباشرة!

━━━━━━ <b>💵 السحب</b> ━━━━━━

💰 <b>الحد الأدنى:</b> ${min_withdrawal:.2f}
📝 <b>طرق السحب:</b>
   • فودافون كاش
   • USDT (TRC20/BEP20)
   • Binance ID

⚡ <b>خطوات السحب:</b>
   1. اذهب إلى "حسابي"
   2. اضغط "سحب الرصيد"
   3. اختر طريقة السحب
   4. أدخل بياناتك
   5. سيتم التحويل خلال 24 ساعة

━━━━━━ <b>📋 ملاحظات</b> ━━━━━━

⏰ انتظر الكود بعد طلب التحقق من الموقع
🔄 يمكنك تغيير الرقم في أي وقت
✅ الأرباح تُضاف تلقائياً لرصيدك

━━━━━━ شكراً لثقتك ━━━━━━

🆘 للمساعدة تواصل مع المطور"""
    else:
        instructions_text = f"""📖 <b>Bot Guide</b>

━━━━━━ <b>📱 Receiving Codes</b> ━━━━━━

1️⃣ <b>Choose Country:</b>
   • Click on "Take a number"
   • Select your desired country

2️⃣ <b>Choose Number:</b>
   • Available numbers will appear
   • Select the number you want

3️⃣ <b>Receive Code:</b>
   • Use the number to register on any site/app
   • The code will arrive automatically here in the bot

━━━━━━ <b>💰 Earning System</b> ━━━━━━

💎 <b>Code Bonus:</b>
   • Earn <b>${format_decimal(code_bonus)}</b> for each code you receive

👥 <b>Referral Bonus:</b>
   • Share your referral link with friends
   • When your friend joins through your link
   • You get <b>${referral_bonus:.2f}</b> instantly!

━━━━━━ <b>💵 Withdrawal</b> ━━━━━━

💰 <b>Minimum:</b> ${min_withdrawal:.2f}
📝 <b>Withdrawal Methods:</b>
   • Vodafone Cash
   • USDT (TRC20/BEP20)
   • Binance ID

⚡ <b>How to Withdraw:</b>
   1. Go to "My Account"
   2. Click "Withdraw Balance"
   3. Choose withdrawal method
   4. Enter your details
   5. Transfer within 24 hours

━━━━━━ <b>📋 Notes</b> ━━━━━━

⏰ Wait for code after verification request from the site
🔄 You can change the number anytime
✅ Earnings are added automatically

━━━━━━ Thanks for your trust ━━━━━━

🆘 For help, contact the developer"""
    
    markup = InlineKeyboardMarkup(row_width=1)
    developer_btn_text = "🆘 Contact Developer" if get_user_language(user_id) == "en" else "🆘 تواصل مع المطور"
    markup.add(
        InlineKeyboardButton(developer_btn_text, url=f"https://t.me/{SUPPORT_USERNAME}")
    )
    markup.add(
        InlineKeyboardButton(
            "رجوع" if get_user_language(user_id) == "ar" else "Back",
            callback_data="back_to_main_user",
            icon_custom_emoji_id="5321334093126842469",
            style="primary"
        )
    )
    
    bot.edit_message_text(
        instructions_text,
        call.message.chat.id,
        call.message.message_id,
        parse_mode="HTML",
        reply_markup=markup
    )

@bot.callback_query_handler(func=lambda call: call.data == "my_account")
def my_account_callback(call):
    user_id = call.from_user.id
    
    user_data = USERS.get(str(user_id), {})
    activations = user_data.get("activations", 0)
    join_date = user_data.get("join_date", datetime.now().strftime('%Y-%m-%d'))
    lang = get_user_language(user_id)
    
    selected_country = user_data.get("selected_country")
    selected_number = user_data.get("selected_number")
    
    if selected_number and selected_country:
        number_status = f"✅ رقم نشط: <code>+{selected_number.lstrip('+')}</code>" if lang == "ar" else f"✅ Active number: <code>+{selected_number.lstrip('+')}</code>"
    else:
        number_status = "❌ لا يوجد رقم حالياً" if lang == "ar" else "❌ No number currently"
    
    if lang == "ar":
        account_text = (
            f"👤 <b>معلومات حسابك:</b>\n\n"
            f"🆔 <b>معرفك:</b> <code>{user_id}</code>\n"
            f"📅 <b>تاريخ الانضمام:</b> {join_date}\n"
            f"📊 <b>الأكواد المستلمة:</b> {activations}\n"
            f"🌐 <b>اللغة:</b> العربية\n\n"
            f"💡 <b>حالة رقمك:</b>\n{number_status}"
        )
    else:
        account_text = (
            f"👤 <b>Your Account Info:</b>\n\n"
            f"🆔 <b>ID:</b> <code>{user_id}</code>\n"
            f"📅 <b>Join Date:</b> {join_date}\n"
            f"📊 <b>Codes Received:</b> {activations}\n"
            f"🌐 <b>Language:</b> English\n\n"
            f"💡 <b>Number Status:</b>\n{number_status}"
        )
    
    markup = InlineKeyboardMarkup(row_width=1)
    back_text = "رجوع" if lang == "ar" else "Back"
    markup.add(InlineKeyboardButton(back_text, callback_data="back_to_main_user", icon_custom_emoji_id="5321334093126842469"))
    
    try:
        bot.edit_message_text(account_text, call.message.chat.id, call.message.message_id, parse_mode="HTML", reply_markup=markup)
    except:
        bot.send_message(call.message.chat.id, account_text, parse_mode="HTML", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data == "bonus_info")
def bonus_info_callback(call):
    user_id = call.from_user.id
    lang = get_user_language(user_id)
    settings = load_referral_settings()
    
    code_bonus = settings.get("code_bonus", 0.01)
    referral_bonus = settings.get("referral_bonus", 0.005)
    min_withdrawal = settings.get("min_withdrawal", 0.5)
    
    if lang == "ar":
        info_text = (
            "📖 <b>نظام البونص والإحالات</b>\n\n"
            "━━━━━━ <b>كيف تربح؟</b> ━━━━━━\n\n"
            f"💎 <b>بونص الكود:</b>\n"
            f"   • تحصل على <b>${format_decimal(code_bonus)}</b> عن كل كود تستلمه\n\n"
            f"👥 <b>بونص الإحالة:</b>\n"
            f"   • شارك رابط الإحالة مع أصدقائك\n"
            f"   • عندما ينضم صديق عبر رابطك\n"
            f"   • تحصل على <b>${referral_bonus:.2f}</b> مباشرة!\n\n"
            "━━━━━━ <b>السحب</b> ━━━━━━\n\n"
            f"💰 <b>الحد الأدنى للسحب:</b> ${min_withdrawal:.2f}\n"
            "📝 <b>طرق السحب المتاحة:</b>\n"
            "   • فودافون كاش\n"
            "   • USDT (TRC20/BEP20)\n"
            "   • Binance ID\n\n"
            "━━━━━━ <b>ملاحظات مهمة</b> ━━━━━━\n\n"
            "✅ الأرباح تُضاف تلقائياً لرصيدك\n"
            "✅ يمكنك تتبع إحالاتك من صفحة حسابك\n"
            "✅ طلبات السحب تُعالج خلال 24 ساعة"
        )
    else:
        info_text = (
            "📖 <b>Bonus & Referral System</b>\n\n"
            "━━━━━━ <b>How to Earn?</b> ━━━━━━\n\n"
            f"💎 <b>Code Bonus:</b>\n"
            f"   • Get <b>${format_decimal(code_bonus)}</b> for each code you receive\n\n"
            f"👥 <b>Referral Bonus:</b>\n"
            f"   • Share your referral link with friends\n"
            f"   • When a friend joins via your link\n"
            f"   • You get <b>${referral_bonus:.2f}</b> instantly!\n\n"
            "━━━━━━ <b>Withdrawal</b> ━━━━━━\n\n"
            f"💰 <b>Minimum Withdrawal:</b> ${min_withdrawal:.2f}\n"
            "📝 <b>Available Methods:</b>\n"
            "   • Vodafone Cash\n"
            "   • USDT (TRC20/BEP20)\n"
            "   • Binance ID\n\n"
            "━━━━━━ <b>Important Notes</b> ━━━━━━\n\n"
            "✅ Earnings are added automatically to your balance\n"
            "✅ Track your referrals from your account page\n"
            "✅ Withdrawal requests are processed within 24 hours"
        )
    
    markup = InlineKeyboardMarkup()
    back_text = "رجوع" if lang == "ar" else "Back"
    markup.add(InlineKeyboardButton(f" {back_text}", callback_data="my_account", icon_custom_emoji_id="5321334093126842469"))
    
    bot.edit_message_text(
        info_text,
        call.message.chat.id,
        call.message.message_id,
        parse_mode="HTML",
        reply_markup=markup
    )

@bot.callback_query_handler(func=lambda call: call.data == "change_lang")
def change_language_callback(call):
    user_id = call.from_user.id
    
    send_language_picker(call.message.chat.id, call.message)

@bot.callback_query_handler(func=lambda call: call.data == "back_to_main_user")
def back_to_main_user_callback(call):
    user_id = call.from_user.id
    lang = get_user_language(user_id)
    
    markup = get_country_buttons(user_id)
    if markup:
        if lang == "ar":
            welcome_text = get_welcome_text()
        else:
            welcome_text = get_welcome_text()
        try:
            bot.edit_message_text(
                welcome_text,
                call.message.chat.id,
                call.message.message_id,
                parse_mode="HTML",
                reply_markup=markup
            )
        except:
            bot.send_message(call.message.chat.id, welcome_text, parse_mode="HTML", reply_markup=markup)
    else:
        try:
            text = t(user_id, "welcome")
            if not text: text = "🌐 <b>مرحباً بك!</b>"
            bot.edit_message_text(
                text,
                call.message.chat.id,
                call.message.message_id,
                parse_mode="HTML",
                reply_markup=get_main_menu_lang(user_id)
            )
        except:
            pass


@bot.callback_query_handler(func=lambda call: call.data == "verify_subscription")
def verify_subscription_callback(call):
    user_id = call.from_user.id
    channels = check_subscription(user_id)

    if not channels:
        # اشترك — نشوف هل اختار لغة قبل كده
        try: bot.delete_message(call.message.chat.id, call.message.message_id)
        except: pass
        delete_sub_photo(call.message.chat.id)

        lang_chosen = USERS.get(str(user_id), {}).get("lang_chosen", False)
        if not lang_chosen:
            # وجهه لاختيار اللغة
            send_language_picker(call.message.chat.id)
        else:
            start(call.message)
    else:
        bot.answer_callback_query(call.id, ml(user_id, "join_first"), show_alert=True)
        try:
            bot.edit_message_text(
                get_subscription_message(user_id),
                call.message.chat.id, call.message.message_id,
                parse_mode="HTML",
                reply_markup=get_full_subscription_keyboard(user_id)
            )
        except: pass

    if str(user_id) not in USERS:
        USERS[str(user_id)] = {"selected_country": None, "selected_number": None}
        save_users()

    markup = get_country_buttons(user_id)
    welcome_text = get_welcome_text(user_id)
    
    # إرسال الأزرار الأرضية أولاً
    bot.send_message(call.message.chat.id, get_welcome_text(user_id), parse_mode="HTML", reply_markup=get_main_reply_keyboard(user_id))
    if markup:
        bot.send_message(call.message.chat.id, welcome_text, parse_mode="HTML", reply_markup=markup)
    else:
        bot.send_message(call.message.chat.id, t(user_id, "welcome"), parse_mode="HTML", reply_markup=get_main_menu_lang(user_id))

# ═══════════════════════════════════════════════════════════════════════
#  🏆 أكتر المستخدمين أرباح (لوحة الأدمن)
#   الاسم + اليوزر (ولو مفيش يوزر → الآيدي) + إجمالي الأرباح + الرصيد
# ═══════════════════════════════════════════════════════════════════════
TOP_EARNERS_LIMIT = 50
_TOP_NAME_CACHE = {}   # uid -> (اسم, يوزر, وقت)

def _top_user_info(uid):
    """اسم ويوزر المستخدم من تليجرام (بيتحفظ ساعة)"""
    hit = _TOP_NAME_CACHE.get(uid)
    if hit and time.time() - hit[2] < 3600:
        return hit[0], hit[1]
    name, uname = "", ""
    try:
        ch = bot.get_chat(int(uid))
        name = " ".join(x for x in (getattr(ch, "first_name", "") or "", getattr(ch, "last_name", "") or "") if x).strip()
        uname = getattr(ch, "username", "") or ""
    except Exception:
        pass
    _TOP_NAME_CACHE[uid] = (name, uname, time.time())
    return name, uname

def _top_earners_data(mode="total"):
    ref = load_referrals() or {}
    key = "total_earned" if mode == "total" else "balance"
    rows = []
    for uid, d in ref.items():
        if not isinstance(d, dict):
            continue
        try:
            v = float(d.get(key, 0) or 0)
        except Exception:
            v = 0.0
        if v > 0:
            rows.append((uid, v, float(d.get("total_earned", 0) or 0), float(d.get("balance", 0) or 0)))
    rows.sort(key=lambda r: r[1], reverse=True)
    rows = rows[:TOP_EARNERS_LIMIT]
    if not rows:
        return []
    # نجيب الأسماء مع بعض عشان تبقى سريعة
    with ThreadPoolExecutor(max_workers=8) as ex:
        infos = list(ex.map(lambda r: _top_user_info(r[0]), rows))
    out = []
    for (uid, v, earned, bal), (name, uname) in zip(rows, infos):
        try:
            codes = int((ref.get(uid) or {}).get("codes_received", 0) or 0)
        except Exception:
            codes = 0
        out.append({"uid": uid, "name": (name or "بدون اسم").strip(), "uname": uname,
                    "codes": codes, "value": v})
    return out

def _top_earners_rich(mode, data, links=True):
    """📊 جدول: الاسم | اليوزر | عدد الأكواد | الأرباح"""
    title = "إجمالي الأرباح" if mode == "total" else "الرصيد الحالي"
    col4 = "الأرباح" if mode == "total" else "الرصيد"
    if not data:
        return f"<p>🏆 <b>أكتر المستخدمين أرباح</b> ({title})</p><p>لسه مفيش أرباح.</p>"
    medals = {1: "🥇", 2: "🥈", 3: "🥉"}
    rows = ""
    for i, r in enumerate(data, 1):
        _n = r["name"] if len(r["name"]) <= 18 else r["name"][:17] + "…"
        nm = html.escape(_n)
        if links:
            nm = f'<a href="tg://user?id={html.escape(str(r["uid"]))}">{nm}</a>'
        who = f"@{html.escape(r['uname'])}" if r["uname"] else f"<code>{html.escape(str(r['uid']))}</code>"
        rows += (f"<tr><td>{medals.get(i, f'{i}.')} {nm}</td><td>{who}</td>"
                 f"<td align=\"center\">{r['codes']}</td><td align=\"center\"><b>{_money(r['value'])}</b></td></tr>")
    table = (f"<table bordered striped><tr><th align=\"center\">الاسم</th><th align=\"center\">اليوزر</th>"
             f"<th align=\"center\">الأكواد</th><th align=\"center\">{col4}</th></tr>{rows}</table>")
    return f"<p>🏆 <b>أكتر {len(data)} مستخدم أرباح</b> ({title})</p>{table}"

def _top_earners_text(mode, data):
    """احتياطي (من غير جدول) لو الجدول ما اشتغلش"""
    title = "إجمالي الأرباح" if mode == "total" else "الرصيد الحالي"
    if not data:
        return f"🏆 <b>أكتر المستخدمين أرباح</b> ({title})\n\nلسه مفيش أرباح."
    medals = {1: "🥇", 2: "🥈", 3: "🥉"}
    head = f"🏆 <b>أكتر {len(data)} مستخدم أرباح</b> ({title})\nالاسم · اليوزر · الأكواد · {'الأرباح' if mode == 'total' else 'الرصيد'}\n"
    lines = []
    for i, r in enumerate(data, 1):
        _n = r["name"] if len(r["name"]) <= 18 else r["name"][:17] + "…"
        who = f"@{html.escape(r['uname'])}" if r["uname"] else f"<code>{html.escape(str(r['uid']))}</code>"
        lines.append(f"{medals.get(i, f'{i}.')} {html.escape(_n)} · {who} · {r['codes']} · <b>{_money(r['value'])}</b>")
    _plain = lambda s: html.unescape(re.sub(r"<[^>]+>", "", s))
    while lines and len(_plain(head + "\n".join(lines))) > 4000:   # حد تليجرام
        lines.pop()
    return head + "\n".join(lines)

@bot.callback_query_handler(func=lambda call: call.data.startswith("top_earn|"))
def top_earners_callback(call):
    if not is_admin(call.from_user.id):
        bot.answer_callback_query(call.id, "⛔️ غير مصرح", show_alert=True)
        return
    mode = call.data.split("|", 1)[1]
    mode = "balance" if mode == "balance" else "total"
    bot.answer_callback_query(call.id, "⏳ ...")
    mk = InlineKeyboardMarkup(row_width=2)
    mk.add(InlineKeyboardButton(("✅ " if mode == "total" else "") + "إجمالي الأرباح", callback_data="top_earn|total"),
           InlineKeyboardButton(("✅ " if mode == "balance" else "") + "الرصيد الحالي", callback_data="top_earn|balance"))
    mk.add(InlineKeyboardButton("🔄 تحديث", callback_data=f"top_earn|{mode}"))
    mk.add(InlineKeyboardButton("🔙 رجوع للوحة الإدارة", callback_data="admin_panel"))
    data = _top_earners_data(mode)
    chat_id = call.message.chat.id
    # 📊 الجدول (بالترتيب: بلينكات للأسماء ← من غير لينكات)، والأزرار جوه الرسالة
    for links in (True, False):
        try:
            _show_rich_in_place(chat_id, _top_earners_rich(mode, data, links) + markup_to_rich_html(mk),
                                None, call.message)
            return
        except Exception as e:
            print(f"⚠️ جدول الأرباح ({'لينكات' if links else 'عادي'}) فشل: {e}")
    # احتياطي: نص عادي
    txt = _top_earners_text(mode, data)
    try:
        bot.edit_message_text(txt, chat_id, call.message.message_id,
                              parse_mode="HTML", reply_markup=mk, disable_web_page_preview=True)
    except Exception as e:
        if "not modified" not in str(e).lower():
            bot.send_message(chat_id, txt, parse_mode="HTML", reply_markup=mk,
                             disable_web_page_preview=True)


@bot.callback_query_handler(func=lambda call: call.data == "admin_panel")
def admin_panel_callback(call):
    user_id = call.from_user.id

    if not is_admin(user_id):
        bot.answer_callback_query(call.id, "⛔️ غير مصرح لك بالوصول لهذه اللوحة", show_alert=True)
        return

    try:
        bot.edit_message_text(
            "🎛 <b>لوحة الإدارة</b>\n\nاختر الإجراء المطلوب:",
            call.message.chat.id,
            call.message.message_id,
            parse_mode="HTML",
            reply_markup=get_admin_menu()
        )
    except Exception:
        # (مثلاً جاي من رسالة جدول) → ابعت جديدة وامسح القديمة
        bot.send_message(call.message.chat.id, "🎛 <b>لوحة الإدارة</b>\n\nاختر الإجراء المطلوب:",
                         parse_mode="HTML", reply_markup=get_admin_menu())
        try:
            bot.delete_message(call.message.chat.id, call.message.message_id)
        except Exception:
            pass


@bot.callback_query_handler(func=lambda call: call.data.startswith("na_add_country_srv_"))
def na_add_country_server_callback(call):
    user_id = call.from_user.id
    if not is_admin(user_id):
        return
    
    state = user_states.get(user_id, {})
    if not state.get("numbers_file"):
        bot.answer_callback_query(call.id, "❌ Session expired!", show_alert=True)
        return
    
    server = call.data.replace("na_add_country_srv_", "")
    
    # حفظ السيرفر وإنهاء الإضافة
    user_states[user_id] = {
        "action": "na_add_country_finish_ready",
        "numbers_file": state.get("numbers_file"),
        "country_code": state.get("country_code"),
        "country_name": state.get("country_name"),
        "num_cleaned": state.get("num_cleaned"),
        "original_file_name": state.get("original_file_name", ""),
        "country_display_name": state.get("country_display_name"),
        "country_file_index": state.get("country_file_index"),
        "server": server,
        "selected_platform": state.get("selected_platform"),
        "na_selected_plts": state.get("na_selected_plts"),
        "activation_reward": state.get("activation_reward"),
    }
    
    state = user_states[user_id]
    country_name = state.get("country_name")
    num_cleaned = state.get("num_cleaned", 0)
    country_code = state.get("country_code")
    selected_platform = html.escape(", ".join(state.get("na_selected_plts") or []) or str(state.get("selected_platform") or "General"))
    country_display_name = get_country_file_label_from_state(state)
    flag = get_flag_for_country_code(country_code)
    
    markup = InlineKeyboardMarkup(row_width=1)
    markup.add(InlineKeyboardButton("✅ تأكيد الإضافة", callback_data="na_add_country_finish"))
    markup.add(InlineKeyboardButton("❌ إلغاء", callback_data="admin"))
    source_file_line = ""
    if state.get("original_file_name"):
        source_file_name = html.escape(str(state["original_file_name"]))
        file_index = state.get("country_file_index", 1)
        file_suffix = f" ({file_index})" if file_index > 1 else ""
        source_file_line = f"📄 الملف: <b>{source_file_name}{file_suffix}</b>\n"
    
    try:
        bot.edit_message_text(
            f"✅ <b>تأكيد إضافة الدولة</b>\n\n"
            f"🌍 الاسم: <b>{flag} {country_display_name}</b>\n"
            f"🔢 رمز الدولة: <b>+{country_code}</b>\n"
            f"📊 عدد الأرقام: <b>{num_cleaned}</b>\n"
            f"💵 ربح كل تفعيل: <b>{format_activation_price(state.get('activation_reward', 0))}/OTP</b>\n"
            f"🖥️ السيرفر: <b>{server}</b>\n"
            f"📱 المنصات: <b>{selected_platform}</b>\n\n"
            f"{source_file_line}اضغط تأكيد للإضافة:",
            call.message.chat.id, call.message.message_id,
            parse_mode="HTML", reply_markup=markup
        )
    except:
        bot.send_message(call.message.chat.id,
            f"✅ <b>تأكيد:</b> {flag} {country_display_name} ({num_cleaned} أرقام)\nاضغط تأكيد:",
            parse_mode="HTML", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data == "na_add_country_edit_name")
def na_add_country_edit_name_callback(call):
    user_id = call.from_user.id
    if not is_numbers_admin(user_id):
        return
    
    lang = get_user_language(user_id)
    state = user_states.get(user_id)
    if not state:
        bot.answer_callback_query(call.id, "❌ انتهت الجلسة!", show_alert=True)
        return
    
    state["action"] = "na_add_country_edit_name_input"
    text = "📝 يرجى إرسال الاسم الجديد للدولة:" if lang == "ar" else "📝 Please send the new country name:"
    bot.edit_message_text(text, call.message.chat.id, call.message.message_id)

@bot.callback_query_handler(func=lambda call: call.data.startswith("na_add_country_plt_"))
def na_add_country_platform_callback(call):
    user_id = call.from_user.id
    if not is_numbers_admin(user_id):
        return
    
    if user_id not in user_states or user_states[user_id].get("action") != "na_add_country_platforms":
        bot.answer_callback_query(call.id, "❌ انتهت الجلسة!", show_alert=True)
        return
    
    platform = call.data.replace("na_add_country_plt_", "")
    state = user_states[user_id]
    selected_platforms = state.get("selected_platforms", [])
    
    if platform == "ALL":
        selected_platforms = ["Facebook", "WhatsApp", "Telegram", "Instagram", "Twitter", "TikTok", "Discord", "Gmail"]
    elif platform in selected_platforms:
        selected_platforms.remove(platform)
    else:
        selected_platforms.append(platform)
    
    user_states[user_id]["selected_platforms"] = selected_platforms
    
    platform_icons = {
        "Facebook": "📘", "WhatsApp": "💬", "Telegram": "✈️",
        "Instagram": "📸", "Twitter": "🐦", "TikTok": "📱",
        "Discord": "🎮", "Gmail": "📧"
    }
    
    def get_btn_text(name, icon):
        check = "✅" if name in selected_platforms else ""
        return f"{check} {icon} {name}"
    
    markup = InlineKeyboardMarkup(row_width=2)
    markup.add(
        InlineKeyboardButton(get_btn_text("Facebook", "📘"), callback_data="na_add_country_plt_Facebook"),
        InlineKeyboardButton(get_btn_text("WhatsApp", "💬"), callback_data="na_add_country_plt_WhatsApp")
    )
    markup.add(
        InlineKeyboardButton(get_btn_text("Telegram", "✈️"), callback_data="na_add_country_plt_Telegram"),
        InlineKeyboardButton(get_btn_text("Instagram", "📸"), callback_data="na_add_country_plt_Instagram")
    )
    markup.add(
        InlineKeyboardButton(get_btn_text("Twitter", "🐦"), callback_data="na_add_country_plt_Twitter"),
        InlineKeyboardButton(get_btn_text("TikTok", "📱"), callback_data="na_add_country_plt_TikTok")
    )
    markup.add(
        InlineKeyboardButton(get_btn_text("Discord", "🎮"), callback_data="na_add_country_plt_Discord"),
        InlineKeyboardButton(get_btn_text("Gmail", "📧"), callback_data="na_add_country_plt_Gmail")
    )
    markup.add(
        InlineKeyboardButton("🌐 جميع المنصات", callback_data="na_add_country_plt_ALL")
    )
    markup.add(InlineKeyboardButton("✅ تأكيد وإنهاء", callback_data="na_add_country_finish"))
    markup.add(InlineKeyboardButton("❌ إلغاء", callback_data="numbers_admin_panel"))
    
    
    platform_icons = {
        "Facebook": "📘", "WhatsApp": "💬", "Telegram": "✈️",
        "Instagram": "📸", "Twitter": "🐦", "TikTok": "📱",
        "Discord": "🎮", "Gmail": "📧"
    }
    
    platforms_text = ", ".join([f"{platform_icons.get(p, '📱')} {p}" for p in selected_platforms]) if selected_platforms else "لا يوجد"
    
    bot.edit_message_text(
        f"✅ <b>الخطوة 5/5 - اختيار المنصات</b>\n\n"
        f"🌍 الدولة: <b>{state.get('country_name')}</b>\n"
        f"🔢 رمز الدولة: <b>{state.get('country_code')}</b>\n"
        f"📱 <b>المنصات المختارة:</b> {platforms_text}\n\n"
        f"اختر المنصات التي تعمل عليها هذه الأرقام:",
        call.message.chat.id,
        call.message.message_id,
        parse_mode="HTML",
        reply_markup=markup
    )

@bot.callback_query_handler(func=lambda call: call.data == "na_add_country_finish")
def na_add_country_finish_callback(call):
    user_id = call.from_user.id
    if not is_admin(user_id):
        return
    
    state = user_states.get(user_id, {})
    country_name = state.get("country_name")
    country_code = state.get("country_code")
    numbers_file = state.get("numbers_file")
    server = state.get("server")
    selected_platform = state.get("selected_platform")  # منصة واحدة من platforms.json
    num_cleaned = state.get("num_cleaned", 0)
    
    if not country_name or not numbers_file or not server:
        bot.answer_callback_query(call.id, "❌ Session expired!", show_alert=True)
        return
    
    flag = get_flag_for_country_code(country_code)
    country_display_name = get_country_file_label_from_state(state)
    country_id = f"{country_display_name}_{uuid.uuid4().hex[:6]}"
    
    # المنصات: لو في منصة مختارة → [plt_name] وإلا ["General"]
    platforms_list = list(state.get("na_selected_plts") or []) or ([selected_platform] if selected_platform else ["General"])
    
    COUNTRIES[country_id] = {
        "display_name": country_display_name,
        "file": numbers_file,
        "code": country_code,
        "flag": flag,
        "server": server,
        "platforms": platforms_list,
        "activation_reward": get_country_activation_reward(state),
        "numbers_count": num_cleaned,
        "source_file_name": state.get("original_file_name", ""),
        "file_index": state.get("country_file_index", 1),
        "added_by": user_id,
        "added_at": datetime.now().isoformat()
    }
    save_countries()
    
    # ═══ إذاعة تلقائية لجميع المستخدمين عند إضافة دولة جديدة ═══
    def _broadcast_new_country():
        try:
            # إيموجي المنصات مع emoji-id مميز لكل منصة
            PLATFORM_EMOJIS = {
                "whatsapp":  ("<tg-emoji emoji-id='5233354831984353090'>📱</tg-emoji>", "5233354831984353090"),
                "facebook":  ("<tg-emoji emoji-id='5323261730283863478'>📱</tg-emoji>", "5323261730283863478"),
                "telegram":  ("<tg-emoji emoji-id='5330237710655306682'>📱</tg-emoji>", "5330237710655306682"),
                "instagram": ("<tg-emoji emoji-id='6055534429978238683'>📱</tg-emoji>", "6055534429978238683"),
                "twitter":   ("<tg-emoji emoji-id='5393608179286297620'>📱</tg-emoji>", "5393608179286297620"),
                "tiktok":    ("<tg-emoji emoji-id='5327982530702359565'>📱</tg-emoji>", "5327982530702359565"),
                "discord":   ("<tg-emoji emoji-id='5325612636467903082'>📱</tg-emoji>", "5325612636467903082"),
                "gmail":     ("<tg-emoji emoji-id='5303416490295304868'>📱</tg-emoji>", "5303416490295304868"),
                "imo":       ("<tg-emoji emoji-id='6300798614725727117'>📱</tg-emoji>", "6300798614725727117"),
                "apple":     ("<tg-emoji emoji-id='6269378983335303174'>📱</tg-emoji>", "6269378983335303174"),
                "snapchat":  ("<tg-emoji emoji-id='5330248916224983855'>📱</tg-emoji>", "5330248916224983855"),
                "viber":     ("<tg-emoji emoji-id='5282843764451195532'>📱</tg-emoji>", "5282843764451195532"),
                "youtube":   ("<tg-emoji emoji-id='5334681713316479679'>📱</tg-emoji>", "5334681713316479679"),
                "google":    ("<tg-emoji emoji-id='5359758030198031389'>📱</tg-emoji>", "5359758030198031389"),
                "amazon":    ("<tg-emoji emoji-id='5346056560537779652'>📱</tg-emoji>", "5346056560537779652"),
                "paypal":    ("<tg-emoji emoji-id='5364111181415996352'>📱</tg-emoji>", "5364111181415996352"),
                "microsoft": ("<tg-emoji emoji-id='5370857634440170316'>📱</tg-emoji>", "5370857634440170316"),
            }

            def get_platform_emoji_str(platform_name):
                key = platform_name.lower().strip()
                if key in PLATFORM_EMOJIS:
                    return PLATFORM_EMOJIS[key][0]
                for k, v in PLATFORM_EMOJIS.items():
                    if k in key or key in k:
                        return v[0]
                return "<tg-emoji emoji-id='5233354831984353090'>📱</tg-emoji>"

            # بناء سطر Service مع تفاعلات المنصات
            if platforms_list and platforms_list != ["General"]:
                service_emojis = "".join(get_platform_emoji_str(p) for p in platforms_list)
            else:
                service_emojis = "<tg-emoji emoji-id='5233354831984353090'>📱</tg-emoji>"

            # علم الدولة
            flag_display = flag if flag else "🌍"

            # جلب يوزر البوت
            try:
                bot_info = bot.get_me()
                bot_username = f"@{bot_info.username}"
            except:
                bot_username = "@Bot"

            # ── إشعار NEW STOCK: بالإيموجي المميز + خط عريض + حسب لغة كل مستخدم ──
            _name = html.escape(str(country_display_name))
            _plt_names = [x for x in platforms_list if x and x != "General"]
            _plt_txt = html.escape(" / ".join(_plt_names)) if _plt_names else ""
            try:
                _pv = f"{float(get_country_activation_reward(COUNTRIES.get(country_id))):.8f}".rstrip("0")
                _ip, _, _dp = _pv.partition(".")
                _price = f"${_ip}.{_dp.ljust(4, '0')}"
            except Exception:
                _price = format_activation_price(get_country_activation_reward(COUNTRIES.get(country_id)))
            _flag_eid = extract_tg_emoji_id(flag) if flag else None
            _flag_txt = flag_display if flag_display else "🌍"
            if "<tg-emoji" not in _flag_txt and _flag_eid:
                _flag_txt = f"<tg-emoji emoji-id='{_flag_eid}'>{_flag_txt}</tg-emoji>"
            _E_HEAD  = "<tg-emoji emoji-id='6224489303712472312'>💯</tg-emoji>"
            _E_PRICE = "<tg-emoji emoji-id='5409048419211682843'>💵</tg-emoji>"
            _E_AVAIL = "<tg-emoji emoji-id='5974047364090957805'>📊</tg-emoji>"
            # Use the exact platform label helper so the icon always matches the selected platform.
            # This affects the notification text only; the Get Number button is unchanged.
            if _plt_names:
                _sep = f" · {platform_label_html(_plt_names[0])}"
            else:
                _sep = f" · {service_emojis}"

            # ── 🆕 الشكل الجديد ──
            #   🆕 New Stock Updated!
            #   • 🇾🇪 Yemen [FB] Facebook: 100000 Pcs
            #   • 🇾🇪 Yemen [WA] WhatsApp: 100000 Pcs
            #   Grab them before they are gone! 🚀
            #   [🇾🇪 Yemen — Facebook] [🇾🇪 Yemen — WhatsApp]
            _E_NEW    = "<tg-emoji emoji-id='6224489303712472312'>🆕</tg-emoji>"
            _E_ROCKET = "<tg-emoji emoji-id='5445284980978621387'>🚀</tg-emoji>"
            _all_plts = list(COUNTRIES.get(country_id, {}).get("platforms", platforms_list))

            def _stock_words(lang_code):
                """عربي / إنجليزي / بنغالي / أردو"""
                return dict(head=tr(lang_code, "st_head"), unit=tr(lang_code, "st_unit"),
                            foot=tr(lang_code, "st_foot"), c=tr(lang_code, "st_c"),
                            p=tr(lang_code, "st_p"), n=tr(lang_code, "st_n"))

            def _stock_text(lang_code):
                """الشكل الاحتياطي (من غير جدول) — كله خط عريض"""
                w = _stock_words(lang_code)
                if _plt_names:
                    lines = "\n".join(
                        f"<b>• {_flag_txt} {_name} {platform_label_html(n, bold=False)}: {num_cleaned} {w['unit']}"
                        f" · {_E_PRICE} {_price}</b>"
                        for n in _plt_names)
                else:
                    lines = f"<b>• {_flag_txt} {_name}: {num_cleaned} {w['unit']} · {_E_PRICE} {_price}</b>"
                return f"{_E_NEW} <b>{w['head']}</b>\n{lines}\n<b>{w['foot']}</b> {_E_ROCKET}"

            def _stock_inner_markup():
                """أزرار صغيرة جوه الجدول: اتنين جنب بعض، واللي زيادة لوحده في النص
                   [🟢 WhatsApp] [🔵 Facebook]
                         [📸 Instagram]"""
                mk = InlineKeyboardMarkup()
                _style = _xc_style("stock_btn")
                btns = []
                for n in (_plt_names or [None]):
                    try:
                        _url = stock_deep_link(country_id, n)
                    except Exception as _le:
                        print(f"⚠️ stock link error: {_le}")
                        continue
                    _peid = platform_emoji_id(n) if n else None
                    # اسم قصير: المنصة بس (العلم بيظهر كأيقونة جنب الاسم)
                    _lbl = n if n else str(country_display_name)
                    _eid = _peid if (n and len(_plt_names) > 1) else (_flag_eid or _peid)
                    try:
                        kw = dict(url=_url, **_style)
                        if _eid:
                            kw["icon_custom_emoji_id"] = _eid
                        btns.append(InlineKeyboardButton(_lbl, **kw))
                    except Exception:
                        btns.append(InlineKeyboardButton(_lbl, url=_url))
                for i in range(0, len(btns), 2):
                    mk.row(*btns[i:i + 2])
                return mk

            def _stock_rich(lang_code, custom=True, quote=True, inside=True):
                """🆕 الشكل الجديد: جدول صغير في اقتباس — كله خط عريض
                   | 🇬🇧 United kingdom | 🟢 WhatsApp | 📊 500 Pcs   |
                   |                   |             | 💵 $0.0100  |
                   [ أزرار المنصات جوه الاقتباس ]
                   Grab them before they are gone! 🚀"""
                w = _stock_words(lang_code)
                st = (lambda s: s) if custom else _strip_custom_emoji
                rows = ""
                for n in (_plt_names or [None]):
                    _pl = platform_label_html(n, bold=False) if n else str(service_emojis or "—")
                    rows += (f"<tr><td><b>{_flag_txt} {_name}</b></td>"
                             f"<td><b>{_pl}</b></td>"
                             f"<td align=\"center\"><b>{_E_AVAIL} {num_cleaned} {w['unit']}</b><br/>"
                             f"<b>{_E_PRICE} {_price}</b></td></tr>")
                table = (f"<table bordered compact><tr><th align=\"center\">{w['c']}</th>"
                         f"<th align=\"center\">{w['p']}</th><th align=\"center\">{w['n']}</th></tr>"
                         f"{rows}</table>")
                _foot = f"<p><b>{w['foot']}</b> {_E_ROCKET}</p>"
                if inside:   # الكلام فوق الأزرار، والأزرار جوه نفس مربع الجدول
                    table += _foot + markup_to_rich_html(_stock_inner_markup(), custom)
                    _foot = ""
                if quote:
                    table = f"<blockquote>{table}</blockquote>"
                return st(f"<p>{_E_NEW} <b>{w['head']}</b></p>{table}{_foot}")

            def _stock_markup(lang_code):
                mk = InlineKeyboardMarkup(row_width=1)
                _plain = extract_plain_emoji(flag) if flag else "🌍"
                _style = _xc_style("stock_btn")
                _items = []
                for n in (_plt_names or [None]):
                    _lbl = n if n else str(country_display_name)   # اسم قصير
                    # زرار لينك (↗) بيفتح البوت على الأرقام على طول — بيشتغل كمان لو الرسالة اتحولت لقناة
                    try:
                        _items.append((_lbl, dict(url=stock_deep_link(country_id, n))))
                    except Exception as _le:
                        print(f"⚠️ stock link error: {_le}")
                        if n:
                            _idx = _all_plts.index(n) if n in _all_plts else 0
                            _cid_b = country_id
                            _items.append((_lbl, dict(callback_data=f"stkp|{_cid_b}|{_idx}")))
                        else:
                            _items.append((_lbl, dict(callback_data=f"stock_go|{country_id}")))
                for _lbl, _act in _items:
                    try:
                        kw = dict(_act, **_style)
                        if _flag_eid:
                            mk.add(InlineKeyboardButton(_lbl, icon_custom_emoji_id=_flag_eid, **kw))
                        else:
                            mk.add(InlineKeyboardButton(f"{_plain} {_lbl}", **kw))
                    except Exception:
                        mk.add(InlineKeyboardButton(f"{_plain} {_lbl}", **_act))
                return mk

            def _stock_text_old(lang_code):
                if len(_plt_names) > 1:
                    if lang_code == "ar":
                        _ln = "\n".join(f"{platform_label_html(n)} · <b>سعر الكود: {_price}</b>" for n in _plt_names)
                        return (f"{_E_HEAD} <b>مخزون جديد متاح</b>\n\n"
                                f"{_flag_txt} <b>{_name}</b>\n\n{_ln}\n\n"
                                f"{_E_AVAIL} <b>المتاح: {num_cleaned} رقم</b>")
                    _ln = "\n".join(f"{platform_label_html(n)} · <b>Price per code: {_price}</b>" for n in _plt_names)
                    return (f"{_E_HEAD} <b>NEW STOCK AVAILABLE</b>\n\n"
                            f"{_flag_txt} <b>{_name}</b>\n\n{_ln}\n\n"
                            f"{_E_AVAIL} <b>Available: {num_cleaned} numbers</b>")
                if lang_code == "ar":
                    return (f"{_E_HEAD} <b>مخزون جديد متاح</b>\n\n"
                            f"{_flag_txt} <b>{_name}</b>{_sep}\n\n"
                            f"{_E_PRICE} <b>سعر الكود: {_price}</b>\n"
                            f"{_E_AVAIL} <b>المتاح: {num_cleaned} رقم</b>")
                return (f"{_E_HEAD} <b>NEW STOCK AVAILABLE</b>\n\n"
                        f"{_flag_txt} <b>{_name}</b>{_sep}\n\n"
                        f"{_E_PRICE} <b>Price per code: {_price}</b>\n"
                        f"{_E_AVAIL} <b>Available: {num_cleaned} numbers</b>")

            def _stock_markup_old(lang_code):
                label = "احصل على رقم" if lang_code == "ar" else "Get Number"
                cb = f"stock_go|{country_id}"
                mk = InlineKeyboardMarkup(row_width=1)
                try:
                    kw = dict(callback_data=cb, style="danger")
                    if _flag_eid:
                        kw["icon_custom_emoji_id"] = _flag_eid
                        mk.add(InlineKeyboardButton(label, **kw))
                    else:
                        mk.add(InlineKeyboardButton(f"{extract_plain_emoji(flag) if flag else '🌍'} {label}", **kw))
                except Exception:
                    mk.add(InlineKeyboardButton(f"{extract_plain_emoji(flag) if flag else '🌍'} {label}", callback_data=cb))
                return mk

            _texts = {l: _stock_text(l) for l in LANGS4}
            _marks = {l: _stock_markup(l) for l in LANGS4}

            sent = 0
            for uid in list(USERS.keys()):
                try:
                    if is_banned(int(uid)):
                        continue
                    _l = get_lang4(uid)   # عربي / إنجليزي / بنغالي / أردو
                    # 🆕 الجدول + الأزرار جوه المربع (ولو ما نفعش → الأزرار تحت الرسالة)
                    _rich_ok = False
                    for _in, _q, _c in ((True, True, True), (True, True, False), (False, True, True),
                                        (False, False, True), (False, False, False)):
                        try:
                            _send_rich_html(int(uid), _stock_rich(_l, _c, _q, _in), None if _in else _marks[_l])
                            _rich_ok = True
                            break
                        except Exception as _re:
                            _rs = str(_re).lower()
                            if any(x in _rs for x in ("blocked", "deactivated", "chat not found", "forbidden")):
                                raise
                    if _rich_ok:
                        sent += 1
                        time.sleep(0.05)
                        continue
                    try:
                        bot.send_message(int(uid), _texts[_l], parse_mode="HTML", reply_markup=_marks[_l])
                    except Exception as _e1:
                        if "custom" in str(_e1).lower() or "emoji" in str(_e1).lower() or "entit" in str(_e1).lower():
                            _plain = re.sub(r"<tg-emoji[^>]*>(.*?)</tg-emoji>", r"\1", _texts[_l])
                            bot.send_message(int(uid), _plain, parse_mode="HTML", reply_markup=_marks[_l])
                        else:
                            raise
                    sent += 1
                    time.sleep(0.05)
                except:
                    pass
            print(f"✅ تم إرسال إشعار إضافة الدولة '{country_name}' لـ {sent} مستخدم")
        except Exception as e:
            print(f"⚠️ خطأ في إذاعة الدولة الجديدة: {e}")

    Thread(target=_broadcast_new_country, daemon=True).start()
    # ════════════════════════════════════════════════════════════

    if user_id in user_states:
        del user_states[user_id]
    
    markup = InlineKeyboardMarkup(row_width=1)
    # زرار إضافة نفس الدولة لمنصة أخرى بدون رفع ملف تاني
    try:
        markup.add(InlineKeyboardButton(
            "📱 إضافة لمنصة أخرى",
            callback_data=f"add_country_to_plt_{country_id}",
            style="primary"
        ))
    except:
        markup.add(InlineKeyboardButton("📱 إضافة لمنصة أخرى", callback_data=f"add_country_to_plt_{country_id}"))
    markup.add(
        InlineKeyboardButton("➕ إضافة دولة أخرى", callback_data="admin_add_country"),
    )
    try:
        markup.add(make_back_button("رجوع للوحة", "admin"))
    except:
        markup.add(InlineKeyboardButton("◀ رجوع", callback_data="admin"))
    
    plt_text = html.escape(", ".join(platforms_list))
    try:
        bot.edit_message_text(
            f"✅ <b>Country Added Successfully!</b>\n\n"
            f"🌍 Name: <b>{flag} {country_name}</b>\n"
            f"🔢 Code: <b>+{country_code}</b>\n"
            f"📊 Numbers: <b>{num_cleaned}</b>\n"
            f"🖥️ Server: <b>{server}</b>\n"
            f"📱 Platforms: <b>{plt_text}</b>",
            call.message.chat.id,
            call.message.message_id,
            parse_mode="HTML",
            reply_markup=markup
        )
    except:
        bot.send_message(call.message.chat.id,
            f"✅ <b>Country Added!</b>\n🌍 {flag} {country_name} | {num_cleaned} numbers",
            parse_mode="HTML", reply_markup=markup)


@bot.callback_query_handler(func=lambda call: call.data.startswith("add_country_to_plt_"))
def add_country_to_another_platform(call):
    """إضافة نفس الدولة لمنصة أخرى بدون رفع ملف جديد"""
    user_id = call.from_user.id
    if not is_admin(user_id):
        return
    country_id = call.data.replace("add_country_to_plt_", "")
    if country_id not in COUNTRIES:
        bot.answer_callback_query(call.id, "❌ الدولة غير موجودة!", show_alert=True)
        return
    cinfo = COUNTRIES[country_id]
    existing_platforms = list(cinfo.get("platforms", []))
    user_states[user_id] = {
        "action": "add_to_platform_select",
        "country_id": country_id,
        "new_platforms": list(existing_platforms)
    }
    def get_btn_text(name, icon):
        check = "✅" if name in existing_platforms else ""
        return f"{check} {icon} {name}"
    markup = InlineKeyboardMarkup(row_width=2)
    markup.add(
        InlineKeyboardButton(get_btn_text("Facebook", "📘"), callback_data=f"atplt_toggle_Facebook|{country_id}"),
        InlineKeyboardButton(get_btn_text("WhatsApp", "💬"), callback_data=f"atplt_toggle_WhatsApp|{country_id}")
    )
    markup.add(
        InlineKeyboardButton(get_btn_text("Telegram", "✈️"), callback_data=f"atplt_toggle_Telegram|{country_id}"),
        InlineKeyboardButton(get_btn_text("Instagram", "📸"), callback_data=f"atplt_toggle_Instagram|{country_id}")
    )
    markup.add(
        InlineKeyboardButton(get_btn_text("Twitter", "🐦"), callback_data=f"atplt_toggle_Twitter|{country_id}"),
        InlineKeyboardButton(get_btn_text("TikTok", "📱"), callback_data=f"atplt_toggle_TikTok|{country_id}")
    )
    markup.add(
        InlineKeyboardButton(get_btn_text("Discord", "🎮"), callback_data=f"atplt_toggle_Discord|{country_id}"),
        InlineKeyboardButton(get_btn_text("Gmail", "📧"), callback_data=f"atplt_toggle_Gmail|{country_id}")
    )
    markup.add(InlineKeyboardButton("✅ حفظ", callback_data=f"atplt_save|{country_id}"))
    try:
        markup.add(make_back_button("رجوع للوحة", "admin"))
    except:
        markup.add(InlineKeyboardButton("◀ رجوع", callback_data="admin"))
    flag = cinfo.get("flag", "🌍")
    plain_flag = extract_plain_emoji(flag)
    existing_txt = ", ".join(existing_platforms) if existing_platforms else "لا يوجد"
    bot.answer_callback_query(call.id)
    try:
        bot.edit_message_text(
            f"📱 <b>إضافة منصات لـ {plain_flag} {cinfo.get('display_name', country_id)}</b>\n\n"
            f"المنصات الحالية: <b>{existing_txt}</b>\n\nاختر المنصات الإضافية:",
            call.message.chat.id, call.message.message_id,
            parse_mode="HTML", reply_markup=markup
        )
    except:
        bot.send_message(
            call.message.chat.id,
            f"📱 <b>إضافة منصات لـ {plain_flag} {cinfo.get('display_name', country_id)}</b>\n\nالمنصات الحالية: <b>{existing_txt}</b>\n\nاختر المنصات الإضافية:",
            parse_mode="HTML", reply_markup=markup
        )


@bot.callback_query_handler(func=lambda call: call.data.startswith("atplt_toggle_"))
def atplt_toggle_callback(call):
    user_id = call.from_user.id
    if not is_admin(user_id):
        return
    raw = call.data[len("atplt_toggle_"):]
    parts = raw.split("|", 1)
    if len(parts) != 2:
        return
    platform, country_id = parts[0], parts[1]
    if country_id not in COUNTRIES:
        bot.answer_callback_query(call.id, "❌ الدولة غير موجودة!", show_alert=True)
        return
    state = user_states.get(user_id, {})
    new_platforms = state.get("new_platforms", list(COUNTRIES[country_id].get("platforms", [])))
    if platform in new_platforms:
        new_platforms.remove(platform)
    else:
        new_platforms.append(platform)
    user_states[user_id] = {"action": "add_to_platform_select", "country_id": country_id, "new_platforms": new_platforms}
    def get_btn_text(name, icon):
        check = "✅" if name in new_platforms else ""
        return f"{check} {icon} {name}"
    markup = InlineKeyboardMarkup(row_width=2)
    markup.add(
        InlineKeyboardButton(get_btn_text("Facebook", "📘"), callback_data=f"atplt_toggle_Facebook|{country_id}"),
        InlineKeyboardButton(get_btn_text("WhatsApp", "💬"), callback_data=f"atplt_toggle_WhatsApp|{country_id}")
    )
    markup.add(
        InlineKeyboardButton(get_btn_text("Telegram", "✈️"), callback_data=f"atplt_toggle_Telegram|{country_id}"),
        InlineKeyboardButton(get_btn_text("Instagram", "📸"), callback_data=f"atplt_toggle_Instagram|{country_id}")
    )
    markup.add(
        InlineKeyboardButton(get_btn_text("Twitter", "🐦"), callback_data=f"atplt_toggle_Twitter|{country_id}"),
        InlineKeyboardButton(get_btn_text("TikTok", "📱"), callback_data=f"atplt_toggle_TikTok|{country_id}")
    )
    markup.add(
        InlineKeyboardButton(get_btn_text("Discord", "🎮"), callback_data=f"atplt_toggle_Discord|{country_id}"),
        InlineKeyboardButton(get_btn_text("Gmail", "📧"), callback_data=f"atplt_toggle_Gmail|{country_id}")
    )
    markup.add(InlineKeyboardButton("✅ حفظ", callback_data=f"atplt_save|{country_id}"))
    try:
        markup.add(make_back_button("رجوع للوحة", "admin"))
    except:
        markup.add(InlineKeyboardButton("◀ رجوع", callback_data="admin"))
    cinfo = COUNTRIES[country_id]
    plain_flag = extract_plain_emoji(cinfo.get("flag", "🌍"))
    new_txt = ", ".join(new_platforms) if new_platforms else "لا يوجد"
    bot.answer_callback_query(call.id)
    try:
        bot.edit_message_text(
            f"📱 <b>إضافة منصات لـ {plain_flag} {cinfo.get('display_name', country_id)}</b>\n\nالمنصات المختارة: <b>{new_txt}</b>\n\nاختر المنصات:",
            call.message.chat.id, call.message.message_id,
            parse_mode="HTML", reply_markup=markup
        )
    except:
        pass


@bot.callback_query_handler(func=lambda call: call.data.startswith("atplt_save|"))
def atplt_save_callback(call):
    user_id = call.from_user.id
    if not is_admin(user_id):
        return
    country_id = call.data.replace("atplt_save|", "")
    if country_id not in COUNTRIES:
        bot.answer_callback_query(call.id, "❌ الدولة غير موجودة!", show_alert=True)
        return
    state = user_states.get(user_id, {})
    new_platforms = state.get("new_platforms", COUNTRIES[country_id].get("platforms", []))
    if not new_platforms:
        bot.answer_callback_query(call.id, "⚠️ اختر منصة واحدة على الأقل!", show_alert=True)
        return
    COUNTRIES[country_id]["platforms"] = new_platforms
    save_countries()
    if user_id in user_states:
        del user_states[user_id]
    cinfo = COUNTRIES[country_id]
    flag = extract_plain_emoji(cinfo.get("flag", "🌍"))
    plts_txt = ", ".join(new_platforms)
    bot.answer_callback_query(call.id, "✅ تم الحفظ!", show_alert=True)
    markup = InlineKeyboardMarkup()
    try:
        markup.add(make_back_button("رجوع للوحة", "admin"))
    except:
        markup.add(InlineKeyboardButton("◀ رجوع", callback_data="admin"))
    try:
        bot.edit_message_text(
            f"✅ <b>تم تحديث المنصات!</b>\n\n🌍 الدولة: {flag} <b>{cinfo.get('display_name', country_id)}</b>\n📱 المنصات: <b>{plts_txt}</b>",
            call.message.chat.id, call.message.message_id,
            parse_mode="HTML", reply_markup=markup
        )
    except:
        bot.send_message(
            call.message.chat.id,
            f"✅ تم!\n🌍 {flag} {cinfo.get('display_name', country_id)}\n📱 {plts_txt}",
            parse_mode="HTML", reply_markup=markup
        )


def get_flag_for_country_code(country_code):
    try:
       
        code_str = str(country_code).replace('+', '').strip()
        if not code_str.isdigit():
            return "🌍"
            
        import phonenumbers
        from phonenumbers.phonenumberutil import region_code_for_country_code
        
       
        region = region_code_for_country_code(int(code_str))
        if region and region != 'ZZ':
            return get_flag(region)
    except Exception as e:
        print(f"Error getting flag for code {country_code}: {e}")
        
    return "🌍"

@bot.callback_query_handler(func=lambda call: call.data == "na_list_countries")
def na_list_countries_callback(call):
    user_id = call.from_user.id
    if not is_numbers_admin(user_id):
        return
    
    if not COUNTRIES:
        text = "📋 <b>الدول المتاحة</b>\n\n❌ لا توجد دول مضافة بعد!"
    else:
        text = "📋 <b>الدول المتاحة</b>\n\n"
        for idx, (country_name, info) in enumerate(sorted(COUNTRIES.items()), 1):
            flag = info.get("flag", "🌍")
            server = info.get("server", "N/A")
            platforms = info.get("platforms", [])
            platforms_count = len(platforms)
            text += f"{idx}. {flag} <b>{country_name}</b> - {server} ({platforms_count} منصات)\n"
    
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton(
        "رجوع",
        callback_data="numbers_admin_panel",
        icon_custom_emoji_id="5321334093126842469",
        style="primary"
    ))
    
    bot.edit_message_text(
        text,
        call.message.chat.id,
        call.message.message_id,
        parse_mode="HTML",
        reply_markup=markup
    )

@bot.callback_query_handler(func=lambda call: call.data == "na_ban_user")
def na_ban_user_callback(call):
    user_id = call.from_user.id
    if not is_numbers_admin(user_id):
        return
    
    user_states[user_id] = {"mode": "na_ban_user"}
    
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("❌ إلغاء", callback_data="numbers_admin_panel"))
    
    bot.edit_message_text(
        "🚫 <b>حظر مستخدم</b>\n\n"
        "📝 أرسل معرف المستخدم (ID) الذي تريد حظره:",
        call.message.chat.id,
        call.message.message_id,
        parse_mode="HTML",
        reply_markup=markup
    )

@bot.callback_query_handler(func=lambda call: call.data == "na_unban_user")
def na_unban_user_callback(call):
    user_id = call.from_user.id
    if not is_numbers_admin(user_id):
        return
    
    user_states[user_id] = {"mode": "na_unban_user"}
    
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("❌ إلغاء", callback_data="numbers_admin_panel"))
    
    bot.edit_message_text(
        "✅ <b>إلغاء حظر مستخدم</b>\n\n"
        "📝 أرسل معرف المستخدم (ID) الذي تريد إلغاء حظره:",
        call.message.chat.id,
        call.message.message_id,
        parse_mode="HTML",
        reply_markup=markup
    )

@bot.callback_query_handler(func=lambda call: call.data == "na_banned_list")
def na_banned_list_callback(call):
    user_id = call.from_user.id
    if not is_numbers_admin(user_id):
        return
    
    if not BANNED:
        text = "📊 <b>قائمة المحظورين</b>\n\n✅ لا يوجد مستخدمين محظورين!"
    else:
        text = "📊 <b>قائمة المحظورين</b>\n\n"
        for idx, banned_id in enumerate(BANNED[:50], 1):
            text += f"{idx}. <code>{banned_id}</code>\n"
        if len(BANNED) > 50:
            text += f"\n... و {len(BANNED) - 50} آخرين"
    
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton(
        "رجوع",
        callback_data="numbers_admin_panel",
        icon_custom_emoji_id="5321334093126842469",
        style="primary"
    ))
    
    bot.edit_message_text(
        text,
        call.message.chat.id,
        call.message.message_id,
        parse_mode="HTML",
        reply_markup=markup
    )

@bot.callback_query_handler(func=lambda call: call.data == "admin_manage_numbers_admins")
def admin_manage_numbers_admins_callback(call):
    user_id = call.from_user.id
    if not is_admin(user_id):
        bot.answer_callback_query(call.id, "⛔️ غير مصرح لك!", show_alert=True)
        return
    
    text = "🧮 <b>إدارة أدمن الأرقام</b>\n\n"
    text += f"👥 عدد أدمن الأرقام: {len(NUMBERS_ADMINS)}\n\n"
    
    if NUMBERS_ADMINS:
        text += "<b>القائمة الحالية:</b>\n"
        for idx, admin_id in enumerate(NUMBERS_ADMINS, 1):
            text += f"{idx}. <code>{admin_id}</code>\n"
    
    markup = InlineKeyboardMarkup(row_width=2)
    markup.add(
        InlineKeyboardButton("➕ إضافة أدمن أرقام", callback_data="add_numbers_admin"),
        InlineKeyboardButton("➖ حذف أدمن أرقام", callback_data="remove_numbers_admin")
    )
    markup.add(InlineKeyboardButton(
        "رجوع",
        callback_data="admin_panel",
        icon_custom_emoji_id="5321334093126842469",
        style="primary"
    ))
    
    bot.edit_message_text(
        text,
        call.message.chat.id,
        call.message.message_id,
        parse_mode="HTML",
        reply_markup=markup
    )

@bot.callback_query_handler(func=lambda call: call.data == "add_numbers_admin")
def add_numbers_admin_callback(call):
    user_id = call.from_user.id
    if not is_admin(user_id):
        return
    
    user_states[user_id] = {"mode": "add_numbers_admin"}
    
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("❌ إلغاء", callback_data="admin_manage_numbers_admins"))
    
    bot.edit_message_text(
        "➕ <b>إضافة أدمن أرقام جديد</b>\n\n"
        "📝 أرسل معرف المستخدم (User ID) الذي تريد تعيينه كأدمن أرقام:",
        call.message.chat.id,
        call.message.message_id,
        parse_mode="HTML",
        reply_markup=markup
    )

@bot.callback_query_handler(func=lambda call: call.data == "remove_numbers_admin")
def remove_numbers_admin_callback(call):
    user_id = call.from_user.id
    if not is_admin(user_id):
        return
    
    if not NUMBERS_ADMINS:
        bot.answer_callback_query(call.id, "❌ لا يوجد أدمن أرقام!", show_alert=True)
        return
    
    markup = InlineKeyboardMarkup(row_width=1)
    for admin_id in NUMBERS_ADMINS:
        markup.add(
            InlineKeyboardButton(
                f"🗑 حذف {admin_id}",
                callback_data=f"del_numbers_admin_{admin_id}"
            )
        )
    markup.add(InlineKeyboardButton(
        "رجوع",
        callback_data="admin_manage_numbers_admins",
        icon_custom_emoji_id="5321334093126842469",
        style="primary"
    ))
    
    bot.edit_message_text(
        "➖ <b>حذف أدمن أرقام</b>\n\n"
        "اختر الأدمن الذي تريد حذفه:",
        call.message.chat.id,
        call.message.message_id,
        parse_mode="HTML",
        reply_markup=markup
    )

@bot.callback_query_handler(func=lambda call: call.data.startswith("del_numbers_admin_"))
def del_numbers_admin_callback(call):
    user_id = call.from_user.id
    if not is_admin(user_id):
        return
    
    admin_to_remove = int(call.data.replace("del_numbers_admin_", ""))
    
    if admin_to_remove in NUMBERS_ADMINS:
        NUMBERS_ADMINS.remove(admin_to_remove)
        save_numbers_admins()
        bot.answer_callback_query(call.id, f"✅ تم حذف {admin_to_remove} من أدمن الأرقام!", show_alert=True)
    else:
        bot.answer_callback_query(call.id, "❌ الأدمن غير موجود!", show_alert=True)
    
    admin_manage_numbers_admins_callback(call)

@bot.callback_query_handler(func=lambda call: call.data == "admin_statistics")
def admin_statistics_callback(call):
    user_id = call.from_user.id
    
    if not is_admin(user_id):
        return
    
    stats_text = get_statistics_text()
    bot.send_message(call.message.chat.id, stats_text, parse_mode="HTML")

@bot.callback_query_handler(func=lambda call: call.data == "admin_referral_settings")
def admin_referral_settings_callback(call):
    user_id = call.from_user.id
    
    if not is_admin(user_id):
        return
    
    settings = load_referral_settings()
    tiers_text = "\n".join(
        f"  • من {tier['min_referrals']} إحالة: ${tier['bonus']:.3f} لكل إحالة"
        for tier in get_referral_tiers(settings)
    )
    
    text = (
        "💰 <b>إعدادات نظام الإحالات والبونص</b>\n\n"
        f"🎁 بونص الكود: <b>${settings.get('code_bonus', 0.01)}</b>\n"
        f"👥 ربح الإحالة الأساسي: <b>${settings.get('referral_bonus', 0.005):.3f}</b>\n"
        "📈 <b>مستويات الإحالة:</b>\n"
        f"{tiers_text}\n"
        f"💵 الحد الأدنى للسحب: <b>${settings.get('min_withdrawal', 0.5)}</b>\n\n"
        "اختر الإعداد الذي تريد تعديله:"
    )
    
    markup = InlineKeyboardMarkup(row_width=2)
    markup.add(
        InlineKeyboardButton("🎁 بونص الكود", callback_data="edit_code_bonus"),
        InlineKeyboardButton("📈 مستويات الإحالة", callback_data="edit_referral_tiers")
    )
    markup.add(
        InlineKeyboardButton("👥 تعديل ربح الإحالة الأساسي", callback_data="edit_referral_bonus"),
        InlineKeyboardButton("💵 حد السحب", callback_data="edit_min_withdrawal")
    )
    markup.add(
        InlineKeyboardButton("➕ إضافة رصيد لمستخدم", callback_data="admin_add_balance"),
        InlineKeyboardButton("➖ خصم رصيد من مستخدم", callback_data="admin_subtract_balance")
    )
    markup.add(
        InlineKeyboardButton("📋 طلبات السحب", callback_data="view_withdrawal_requests"),
        InlineKeyboardButton("⚙️ طرق السحب", callback_data="admin_withdrawal_methods")
    )
    markup.add(InlineKeyboardButton(
        "رجوع",
        callback_data="admin",
        icon_custom_emoji_id="5321334093126842469",
        style="primary"
    ))
    
    bot.edit_message_text(
        text,
        call.message.chat.id,
        call.message.message_id,
        parse_mode="HTML",
        reply_markup=markup
    )

@bot.callback_query_handler(func=lambda call: call.data == "edit_code_bonus")
def edit_code_bonus_callback(call):
    user_id = call.from_user.id
    if not is_admin(user_id):
        return
    
    user_states[user_id] = {"action": "edit_code_bonus"}
    bot.send_message(
        call.message.chat.id,
        "🎁 <b>تعديل بونص الكود</b>\n\n"
        "أرسل القيمة الجديدة (مثال: 0.01 أو 0.02):",
        parse_mode="HTML"
    )

@bot.callback_query_handler(func=lambda call: call.data == "edit_referral_bonus")
def edit_referral_bonus_callback(call):
    user_id = call.from_user.id
    if not is_admin(user_id):
        return
    
    user_states[user_id] = {"action": "edit_referral_bonus"}
    bot.send_message(
        call.message.chat.id,
        "👥 <b>تعديل بونص الإحالة</b>\n\n"
        "أرسل القيمة الجديدة (مثال: 0.50 أو 1.00):",
        parse_mode="HTML"
    )

@bot.callback_query_handler(func=lambda call: call.data == "edit_referral_tiers")
def edit_referral_tiers_callback(call):
    user_id = call.from_user.id
    if not is_admin(user_id):
        return
    user_states[user_id] = {"action": "edit_referral_tiers"}
    bot.send_message(
        call.message.chat.id,
        "📈 <b>تعديل مستويات الإحالة</b>\n\n"
        "أرسل المستويات بهذا الشكل:\n"
        "<code>1:0.005, 11:0.007, 51:0.010, 101:0.015</code>\n\n"
        "الرقم قبل : = أقل عدد إحالات للمستوى، وبعد : = الربح لكل إحالة جديدة.\n"
        "يجب أن يبدأ أول مستوى من 1.",
        parse_mode="HTML"
    )

@bot.callback_query_handler(func=lambda call: call.data == "edit_codes_required")
def edit_codes_required_callback(call):
    user_id = call.from_user.id
    if not is_admin(user_id):
        return
    
    user_states[user_id] = {"action": "edit_codes_required"}
    bot.send_message(
        call.message.chat.id,
        "📊 <b>تعديل عدد الأكواد المطلوبة</b>\n\n"
        "أرسل العدد الجديد (مثال: 3 أو 5):",
        parse_mode="HTML"
    )

@bot.callback_query_handler(func=lambda call: call.data == "edit_min_withdrawal")
def edit_min_withdrawal_callback(call):
    user_id = call.from_user.id
    if not is_admin(user_id):
        return
    
    user_states[user_id] = {"action": "edit_min_withdrawal"}
    bot.send_message(
        call.message.chat.id,
        "💵 <b>تعديل الحد الأدنى للسحب</b>\n\n"
        "أرسل القيمة الجديدة (مثال: 5.00 أو 10.00):",
        parse_mode="HTML"
    )

@bot.callback_query_handler(func=lambda call: call.data == "admin_add_balance")
def admin_add_balance_callback(call):
    user_id = call.from_user.id
    if not is_admin(user_id):
        return
    
    user_states[user_id] = {"action": "admin_add_balance"}
    bot.send_message(
        call.message.chat.id,
        "➕ <b>إضافة رصيد لمستخدم</b>\n\n"
        "أرسل معرف المستخدم والمبلغ بالصيغة التالية:\n"
        "<code>USER_ID AMOUNT</code>\n\n"
        "مثال: <code>123456789 5.00</code>",
        parse_mode="HTML"
    )

@bot.callback_query_handler(func=lambda call: call.data == "admin_subtract_balance")
def admin_subtract_balance_callback(call):
    user_id = call.from_user.id
    if not is_admin(user_id):
        return
    
    user_states[user_id] = {"action": "admin_subtract_balance"}
    bot.send_message(
        call.message.chat.id,
        "➖ <b>خصم رصيد من مستخدم</b>\n\n"
        "أرسل معرف المستخدم والمبلغ بالصيغة التالية:\n"
        "<code>USER_ID AMOUNT</code>\n\n"
        "مثال: <code>123456789 5.00</code>",
        parse_mode="HTML"
    )

@bot.callback_query_handler(func=lambda call: call.data == "view_withdrawal_requests")
def view_withdrawal_requests_callback(call):
    user_id = call.from_user.id
    if not is_admin(user_id):
        return
    
    requests = load_withdrawal_requests()
    pending_requests = [r for r in requests if r.get("status") == "pending"]
    
    if not pending_requests:
        bot.answer_callback_query(call.id, "📭 لا توجد طلبات سحب معلقة!", show_alert=True)
        return
    
    markup = InlineKeyboardMarkup(row_width=1)
    for req in pending_requests[:10]:
        req_id = req.get("id", "")[:8]
        user_req_id = req.get("user_id")
        amount = req.get("amount", 0)
        request_name = str(req.get("full_name") or "بدون اسم").strip()[:16]
        request_username = str(req.get("username") or "").strip().lstrip("@")[:14]
        user_label = f"@{request_username}" if request_username else "بدون يوزر"
        markup.add(
            InlineKeyboardButton(
                f"👤 {request_name} {user_label} | ${amount:.2f}",
                callback_data=f"view_wd_req_{req_id}"
            )
        )
    markup.add(InlineKeyboardButton(
        "رجوع",
        callback_data="admin_referral_settings",
        icon_custom_emoji_id="5321334093126842469",
        style="primary"
    ))
    
    bot.edit_message_text(
        f"📋 <b>طلبات السحب المعلقة</b>\n\nعدد الطلبات: {len(pending_requests)}",
        call.message.chat.id,
        call.message.message_id,
        parse_mode="HTML",
        reply_markup=markup
    )

@bot.callback_query_handler(func=lambda call: call.data.startswith("view_wd_req_"))
def view_wd_request_callback(call):
    user_id = call.from_user.id
    if not is_admin(user_id):
        return
    
    req_id = call.data.replace("view_wd_req_", "")
    requests = load_withdrawal_requests()
    
    req = None
    for r in requests:
        if r.get("id", "").startswith(req_id):
            req = r
            break
    
    if not req:
        bot.answer_callback_query(call.id, "❌ الطلب غير موجود!", show_alert=True)
        return
    
    target_user_id = req.get('user_id')
    target_user_data = USERS.get(str(target_user_id), {})
    target_referral_data = get_user_referral_data(target_user_id)
    request_username = html.escape(str(
        req.get("username") or target_user_data.get("username") or "غير متاح"
    ).lstrip("@"))
    request_name = html.escape(str(
        req.get("full_name") or " ".join(
            part for part in (
                target_user_data.get("first_name", ""),
                target_user_data.get("last_name", "")
            ) if part
        ) or "غير متاح"
    ))
    request_details = html.escape(str(req.get("details", "غير محدد")))
    request_method = html.escape(str(req.get("method", "غير محدد")))
    
    join_date = target_user_data.get("join_date", "غير محدد")
    total_codes = target_referral_data.get("codes_received", 0)   # الأكواد اللي وصلته فعلاً
    total_referrals = len(target_referral_data.get("referrals", []))
    active_referrals = target_referral_data.get("active_referrals", 0)
    total_earned = target_referral_data.get("total_earned", 0.0)
    current_balance = target_referral_data.get("balance", 0.0)
    
    text = (
        f"📋 <b>تفاصيل طلب السحب</b>\n\n"
        f"🆔 معرف الطلب: <code>{req.get('id', '')[:8]}</code>\n"
        f"━━━━━━━━━━━━━━━━\n"
        f"👤 <b>بيانات المستخدم:</b>\n"
        f"├ 🆔 ID: <code>{target_user_id}</code>\n"
        f"├ الاسم: {request_name}\n"
        f"├ يوزر الحساب: @{request_username}\n"
        f"├ 📅 تاريخ الانضمام: {join_date}\n"
        f"├ 📊 إجمالي الأكواد: {total_codes}\n"
        f"├ 👥 إجمالي الإحالات: {total_referrals}\n"
        f"├ ✅ إحالات نشطة: {active_referrals}\n"
        f"├ 💰 إجمالي الأرباح: ${total_earned:.2f}\n"
        f"└ 💵 الرصيد الحالي: ${current_balance:.2f}\n\n"
        f"━━━━━━━━━━━━━━━━\n"
        f"💳 <b>تفاصيل السحب:</b>\n"
        f"├ 💵 المبلغ: <b>${req.get('amount', 0):.2f}</b>\n"
        f"├ 📝 الطريقة: {request_method}\n"
        f"├ 📋 المحفظة / التفاصيل: <code>{request_details}</code>\n"
        f"├ 📅 التاريخ: {req.get('date', 'غير محدد')}\n"
        f"└ 📊 الحالة: {({'pending': '⏳ قيد الانتظار', 'approved': '✅ اتدفع', 'rejected': '❌ مرفوض'}).get(req.get('status', 'pending'), req.get('status'))}"
    )
    
    markup = InlineKeyboardMarkup(row_width=2)
    markup.add(
        InlineKeyboardButton("✅ تأكيد الدفع", callback_data=f"approve_wd_{req_id}"),
        InlineKeyboardButton("❌ رفض", callback_data=f"reject_wd_{req_id}")
    )
    markup.add(InlineKeyboardButton(
        "رجوع",
        callback_data="view_withdrawal_requests",
        icon_custom_emoji_id="5321334093126842469",
        style="primary"
    ))
    
    bot.edit_message_text(
        text,
        call.message.chat.id,
        call.message.message_id,
        parse_mode="HTML",
        reply_markup=markup
    )

@bot.callback_query_handler(func=lambda call: call.data.startswith("approve_wd_") or call.data.startswith("wd_approve_"))
def approve_withdrawal_callback(call):
    user_id = call.from_user.id
    if not is_admin(user_id):
        return
    
    if call.data.startswith("wd_approve_"):
        req_id = call.data.replace("wd_approve_", "")
    else:
        req_id = call.data.replace("approve_wd_", "")
    
    requests = load_withdrawal_requests()

    for i, req in enumerate(requests):
        if req.get("id", "").startswith(req_id):
            # 🛡 الطلب اتعمله تأكيد/رفض قبل كده (من أدمن تاني أو دوسة مكررة) → ماتعملش حاجة
            if req.get("status") != "pending":
                _st = "اتأكد" if req.get("status") == "approved" else "اترفض"
                bot.answer_callback_query(call.id, f"⚠️ الطلب ده {_st} قبل كده", show_alert=True)
                return
            requests[i]["status"] = "approved"
            requests[i]["handled_by"] = user_id
            requests[i]["handled_at"] = datetime.now().strftime('%Y-%m-%d %H:%M')
            save_withdrawal_requests(requests)

            target_user_id = req.get("user_id")
            user_lang = get_user_language(target_user_id)
            _rid = html.escape(str(req.get('id', ''))[:8])
            _meth = html.escape(str(req.get('method', '')))
            _det = html.escape(str(req.get('details', '')))

            try:
                if user_lang == "ar":
                    bot.send_message(
                        target_user_id,
                        f"✅ <b>تم إرسال المبلغ بنجاح!</b>\n\n"
                        f"🆔 رقم الطلب: <code>{_rid}</code>\n"
                        f"💵 المبلغ: <b>${req.get('amount', 0):.2f}</b>\n"
                        f"📝 الطريقة: {_meth}\n"
                        f"📋 التفاصيل: <code>{_det}</code>\n\n"
                        f"💰 تم تحويل المبلغ إلى حسابك بنجاح.\n"
                        f"شكراً لاستخدامك البوت! 🎉",
                        parse_mode="HTML"
                    )
                else:
                    bot.send_message(
                        target_user_id,
                        f"✅ <b>Payment sent successfully!</b>\n\n"
                        f"🆔 Request ID: <code>{_rid}</code>\n"
                        f"💵 Amount: <b>${req.get('amount', 0):.2f}</b>\n"
                        f"📝 Method: {_meth}\n"
                        f"📋 Details: <code>{_det}</code>\n\n"
                        f"💰 The amount has been successfully transferred to your account.\n"
                        f"Thank you for using the bot! 🎉",
                        parse_mode="HTML"
                    )
                _notified = "✅ تم إشعار المستخدم بإرسال المبلغ"
            except Exception as _ne:
                print(f"⚠️ إشعار تأكيد السحب للمستخدم {target_user_id} فشل: {_ne}")
                _notified = "⚠️ ماقدرتش أبعت إشعار للمستخدم (ممكن يكون عامل بلوك)"

            try:
                bot.answer_callback_query(call.id, "✅ تم تأكيد الدفع!")
            except Exception:
                pass
            try:
                bot.edit_message_text(
                    f"✅ <b>تم تأكيد الدفع!</b>\n\n"
                    f"🆔 رقم الطلب: <code>{_rid}</code>\n"
                    f"👤 المستخدم: <code>{target_user_id}</code>\n"
                    f"💵 المبلغ: <b>${req.get('amount', 0):.2f}</b>\n"
                    f"📝 الطريقة: {_meth}\n"
                    f"📋 التفاصيل: <code>{_det}</code>\n\n"
                    f"{_notified}",
                    call.message.chat.id,
                    call.message.message_id,
                    parse_mode="HTML"
                )
            except Exception:
                pass
            return
    bot.answer_callback_query(call.id, "❌ الطلب غير موجود!", show_alert=True)

@bot.callback_query_handler(func=lambda call: call.data.startswith("reject_wd_") or call.data.startswith("wd_reject_"))
def reject_withdrawal_callback(call):
    user_id = call.from_user.id
    if not is_admin(user_id):
        return
    
    if call.data.startswith("wd_reject_"):
        req_id = call.data.replace("wd_reject_", "")
    else:
        req_id = call.data.replace("reject_wd_", "")
    
    requests = load_withdrawal_requests()
    
    for i, req in enumerate(requests):
        if req.get("id", "").startswith(req_id):
            # 🛡 لو الطلب اتعمله تأكيد/رفض قبل كده → مانرجّعش الفلوس تاني
            if req.get("status") != "pending":
                _st = "اتأكد" if req.get("status") == "approved" else "اترفض"
                bot.answer_callback_query(call.id, f"⚠️ الطلب ده {_st} قبل كده", show_alert=True)
                return
            requests[i]["status"] = "rejected"
            requests[i]["handled_by"] = user_id
            requests[i]["handled_at"] = datetime.now().strftime('%Y-%m-%d %H:%M')
            save_withdrawal_requests(requests)   # الأول نقفل الطلب، وبعدين نرجّع الفلوس

            global REFERRALS
            REFERRALS = load_referrals()
            target_user_id = req.get("user_id")
            user_key = str(target_user_id)
            # حتى لو المستخدم مش موجود في الملف → نعمله سجل ونرجّعله فلوسه
            _r = REFERRALS.setdefault(user_key, {"balance": 0.0, "referrals": [], "total_earned": 0.0})
            _r["balance"] = round(float(_r.get("balance", 0) or 0) + float(req.get("amount", 0) or 0), 8)
            save_referrals(REFERRALS)

            user_lang = get_user_language(target_user_id)
            _rid = html.escape(str(req.get('id', ''))[:8])

            try:
                if user_lang == "ar":
                    bot.send_message(
                        target_user_id,
                        f"❌ <b>تم رفض طلب السحب</b>\n\n"
                        f"🆔 رقم الطلب: <code>{_rid}</code>\n"
                        f"💵 المبلغ: <b>${req.get('amount', 0):.2f}</b>\n\n"
                        f"تم إرجاع المبلغ إلى رصيدك.",
                        parse_mode="HTML"
                    )
                else:
                    bot.send_message(
                        target_user_id,
                        f"❌ <b>Withdrawal request rejected</b>\n\n"
                        f"🆔 Request ID: <code>{_rid}</code>\n"
                        f"💵 Amount: <b>${req.get('amount', 0):.2f}</b>\n\n"
                        f"The amount has been returned to your balance.",
                        parse_mode="HTML"
                    )
                _notified = "تم إرجاع المبلغ للمستخدم وإشعاره."
            except Exception as _ne:
                print(f"⚠️ إشعار رفض السحب للمستخدم {target_user_id} فشل: {_ne}")
                _notified = "تم إرجاع المبلغ لرصيده، بس ⚠️ ماقدرتش أبعتله إشعار."

            try:
                bot.answer_callback_query(call.id, "❌ تم رفض الطلب وإرجاع المبلغ!")
            except Exception:
                pass
            try:
                bot.edit_message_text(
                    f"❌ <b>تم رفض الطلب!</b>\n\n"
                    f"🆔 رقم الطلب: <code>{_rid}</code>\n"
                    f"👤 المستخدم: <code>{target_user_id}</code>\n"
                    f"💵 المبلغ: <b>${req.get('amount', 0):.2f}</b>\n"
                    f"{_notified}",
                    call.message.chat.id,
                    call.message.message_id,
                    parse_mode="HTML"
                )
            except Exception:
                pass
            return
    bot.answer_callback_query(call.id, "❌ الطلب غير موجود!", show_alert=True)

@bot.callback_query_handler(func=lambda call: call.data == "admin_withdrawal_methods")
def admin_withdrawal_methods_callback(call):
    user_id = call.from_user.id
    if not is_admin(user_id):
        return
    
    methods = load_withdrawal_methods()
    
    text = "⚙️ <b>إدارة طرق السحب</b>\n\n"
    text += "اضغط على طريقة السحب لتفعيلها أو تعطيلها:\n\n"
    
    method_icons = {"vodafone": "💳", "usdt_trc20": "📱", "usdt_bep20": "🔗", "binance_id": "🅱️"}
    
    markup = InlineKeyboardMarkup(row_width=1)
    
    for method_key, method_data in methods.items():
        enabled = method_data.get("enabled", True)
        name = method_data.get("name_ar", method_key)
        icon = method_icons.get(method_key, "💰")
        status = "✅" if enabled else "❌"
        markup.add(InlineKeyboardButton(f"{status} {icon} {name}", callback_data=f"toggle_wd_method_{method_key}"))
    
    markup.add(InlineKeyboardButton(
        "رجوع",
        callback_data="admin_referral_settings",
        icon_custom_emoji_id="5321334093126842469",
        style="primary"
    ))
    
    bot.edit_message_text(
        text,
        call.message.chat.id,
        call.message.message_id,
        parse_mode="HTML",
        reply_markup=markup
    )

@bot.callback_query_handler(func=lambda call: call.data.startswith("toggle_wd_method_"))
def toggle_withdrawal_method_callback(call):
    user_id = call.from_user.id
    if not is_admin(user_id):
        return
    
    method_key = call.data.replace("toggle_wd_method_", "")
    methods = load_withdrawal_methods()
    
    if method_key in methods:
        methods[method_key]["enabled"] = not methods[method_key].get("enabled", True)
        save_withdrawal_methods(methods)
        
        status = "مفعّل ✅" if methods[method_key]["enabled"] else "معطّل ❌"
        bot.answer_callback_query(call.id, f"تم تغيير الحالة إلى: {status}", show_alert=True)
    
    admin_withdrawal_methods_callback(call)

@bot.callback_query_handler(func=lambda call: call.data == "admin_welcome_messages")
def admin_welcome_messages_callback(call):
    user_id = call.from_user.id
    if not is_admin(user_id):
        return
    
    # الرسالة الحالية هي النص الذي يظهر فوق الدول/الخدمات
    bot_settings = load_bot_settings()
    current_welcome = bot_settings.get("custom_welcome_msg", 
        get_welcome_text())
    
    markup = InlineKeyboardMarkup(row_width=1)
    markup.add(InlineKeyboardButton("✏️ تعديل الرسالة", callback_data="edit_main_welcome_msg"))
    try:
        markup.add(make_back_button("رجوع للوحة", "admin"))
    except:
        markup.add(InlineKeyboardButton("◀ رجوع", callback_data="admin"))
    
    try:
        bot.edit_message_text(
            f"📝 <b>رسالة الترحيب (فوق الخدمات)</b>\n\n"
            f"<b>الرسالة الحالية:</b>\n{current_welcome[:300]}",
            call.message.chat.id, call.message.message_id,
            parse_mode="HTML", reply_markup=markup
        )
    except:
        bot.send_message(call.message.chat.id,
            f"📝 <b>رسالة الترحيب (فوق الخدمات)</b>\n\n"
            f"<b>الرسالة الحالية:</b>\n{current_welcome[:300]}",
            parse_mode="HTML", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data == "edit_main_welcome_msg")
def edit_main_welcome_msg_cb(call):
    user_id = call.from_user.id
    if not is_admin(user_id): return
    bot.answer_callback_query(call.id)
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("❌ إلغاء", callback_data="admin"))
    bot.send_message(call.message.chat.id,
        "📝 أرسل الرسالة الجديدة (تدعم tg-emoji وHTML):",
        parse_mode="HTML", reply_markup=markup)
    user_states[user_id] = {"action": "edit_main_welcome"}

@bot.callback_query_handler(func=lambda call: call.data == "edit_welcome_ar")
def edit_welcome_ar_callback(call):
    user_id = call.from_user.id
    if not is_admin(user_id):
        return
    
    user_states[user_id] = {"action": "edit_welcome_ar"}
    messages = load_welcome_messages()
    
    bot.send_message(
        call.message.chat.id,
        f"<tg-emoji emoji-id='5294163983983463099'>🇸🇦</tg-emoji> <b>تعديل رسالة الترحيب العربية</b>\n\n"
        f"الرسالة الحالية:\n<code>{messages.get('ar', '')}</code>\n\n"
        f"أرسل الرسالة الجديدة (يمكنك استخدام HTML):",
        parse_mode="HTML"
    )

@bot.callback_query_handler(func=lambda call: call.data == "edit_welcome_en")
def edit_welcome_en_callback(call):
    user_id = call.from_user.id
    if not is_admin(user_id):
        return
    
    user_states[user_id] = {"action": "edit_welcome_en"}
    messages = load_welcome_messages()
    
    bot.send_message(
        call.message.chat.id,
        f"<tg-emoji emoji-id='5293993521026453119'>🇬🇧</tg-emoji> <b>Edit English Welcome Message</b>\n\n"
        f"Current message:\n<code>{messages.get('en', '')}</code>\n\n"
        f"Send the new message (HTML supported):",
        parse_mode="HTML"
    )

@bot.callback_query_handler(func=lambda call: call.data == "admin_button_links")
def admin_button_links_callback(call):
    user_id = call.from_user.id
    if not is_admin(user_id):
        return
    
    links = load_button_links()
    
    text = (
        "🔗 <b>إعدادات روابط الأزرار</b>\n"
        "🔗 <b>Button Links Settings</b>\n\n"
        f"📢 <b>رابط الجروب / Group Link:</b>\n<code>{links.get('group_link', 'Not set')}</code>\n\n"
        f"📺 <b>رابط القناة / Channel Link:</b>\n<code>{links.get('channel_link', 'Not set')}</code>\n\n"
        f"👨‍💻 <b>رابط المطور / Developer Link:</b>\n<code>{links.get('developer_link', 'Not set')}</code>\n\n"
        "اختر الرابط لتعديله:\nChoose a link to edit:"
    )
    
    markup = InlineKeyboardMarkup(row_width=1)
    markup.add(
        InlineKeyboardButton("📢 تعديل رابط الجروب / Edit Group Link", callback_data="edit_link_group"),
        InlineKeyboardButton("📺 تعديل رابط القناة / Edit Channel Link", callback_data="edit_link_channel"),
        InlineKeyboardButton("👨‍💻 تعديل رابط المطور / Edit Developer Link", callback_data="edit_link_developer")
    )
    markup.add(InlineKeyboardButton(
        "رجوع / Back",
        callback_data="admin",
        icon_custom_emoji_id="5321334093126842469",
        style="primary"
    ))
    
    bot.edit_message_text(
        text,
        call.message.chat.id,
        call.message.message_id,
        parse_mode="HTML",
        reply_markup=markup
    )

@bot.callback_query_handler(func=lambda call: call.data.startswith("edit_link_"))
def edit_link_callback(call):
    user_id = call.from_user.id
    if not is_admin(user_id):
        return
    
    link_type = call.data.replace("edit_link_", "")
    link_names = {
        "group": ("رابط الجروب", "Group Link", "group_link"),
        "channel": ("رابط القناة", "Channel Link", "channel_link"),
        "developer": ("رابط المطور", "Developer Link", "developer_link")
    }
    
    ar_name, en_name, key = link_names.get(link_type, ("Link", "Link", "group_link"))
    links = load_button_links()
    current = links.get(key, "")
    
    user_states[user_id] = {"action": f"edit_button_link_{key}"}
    
    bot.send_message(
        call.message.chat.id,
        f"🔗 <b>تعديل {ar_name}</b>\n"
        f"🔗 <b>Edit {en_name}</b>\n\n"
        f"الرابط الحالي / Current link:\n<code>{current}</code>\n\n"
        f"أرسل الرابط الجديد / Send the new link:",
        parse_mode="HTML"
    )

@bot.callback_query_handler(func=lambda call: call.data == "admin_create_backup")
def admin_create_backup_callback(call):
    user_id = call.from_user.id
    if not is_admin(user_id): return
    bot.answer_callback_query(call.id, "جاري إنشاء النسخة الاحتياطية... ⏳")
    try:
        backup_file = backup_manager.create_backup()
        with open(backup_file, 'rb') as f:
            bot.send_document(call.message.chat.id, f, caption=f"✅ تم إنشاء النسخة الاحتياطية بنجاح!\n📅 التاريخ: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        os.remove(backup_file)
    except Exception as e:
        bot.send_message(call.message.chat.id, f"❌ حدث خطأ أثناء إنشاء النسخة الاحتياطية: {e}")

@bot.callback_query_handler(func=lambda call: call.data == "admin_restore_backup")
def admin_restore_backup_callback(call):
    user_id = call.from_user.id
    if not is_admin(user_id): return
    msg = bot.send_message(call.message.chat.id, "📤 من فضلك أرسل ملف النسخة الاحتياطية (zip).")
    bot.register_next_step_handler(msg, process_restore_backup)

def process_restore_backup(message):
    if not is_admin(message.from_user.id): return
    if not message.document or not message.document.file_name.endswith('.zip'):
        bot.reply_to(message, "❌ عذراً، يجب إرسال ملف بصيغة zip فقط.")
        return
    
    bot.reply_to(message, "جاري استعادة النسخة الاحتياطية... ⏳")
    try:
        file_info = bot.get_file(message.document.file_id)
        downloaded_file = bot.download_file(file_info.file_path)
        
        with open("restore_temp.zip", 'wb') as f:
            f.write(downloaded_file)
            
        if backup_manager.restore_backup("restore_temp.zip"):
            bot.reply_to(message, "✅ تم استعادة النسخة الاحتياطية بنجاح! جاري إعادة تحميل كل البيانات...")
            load_data()
            # إعادة تشغيل threads الجلب التلقائي للأكواد
            try:
                _restored_settings = load_settings()
                _restored_threads = []
                for _site_key, _site_data in _restored_settings.items():
                    if isinstance(_site_data, dict) and _site_data.get("enabled", False):
                        _accounts = _site_data.get("accounts", [])
                        for _account in _accounts:
                            if _account.get("enabled", True):
                                _t = Thread(target=start_monitoring_for_account, args=(_site_key, _account), daemon=True)
                                _restored_threads.append(_t)
                                _t.start()
                bot.send_message(message.chat.id, f"✅ تم استعادة كل شيء بنجاح!\n🔄 تم إعادة تشغيل {len(_restored_threads)} Thread لإرسال الأكواد تلقائياً.\n⚡ كل الأكواد ستُرسل تلقائياً الآن بدون إعادة تشغيل البوت.")
            except Exception as _restart_err:
                bot.send_message(message.chat.id, f"✅ تم استعادة البيانات.\n⚠️ إعادة تشغيل الجلب التلقائي: {_restart_err}\n💡 أعد تشغيل البوت لتطبيق كل التغييرات.")
        else:
            bot.reply_to(message, "❌ فشل استعادة النسخة الاحتياطية.")
        
        if os.path.exists("restore_temp.zip"):
            os.remove("restore_temp.zip")
    except Exception as e:
        bot.reply_to(message, f"❌ حدث خطأ أثناء الاستعادة: {e}")

@bot.callback_query_handler(func=lambda call: call.data == "admin_otp_buttons")
def admin_otp_buttons_callback(call):
    user_id = call.from_user.id
    if not is_admin(user_id):
        return
    
    global OTP_BUTTONS
    OTP_BUTTONS = load_otp_buttons()
    
    text = "🔘 <b>إعدادات أزرار رسالة OTP</b>\n\n"
    if OTP_BUTTONS:
        for i, btn in enumerate(OTP_BUTTONS, 1):
            text += f"{i}. <b>{btn['name']}</b>\n   🔗 <code>{btn['url']}</code>\n\n"
    else:
        text += "لا توجد أزرار مضافة\n\n"
    
    text += "اختر الإجراء المطلوب:"
    
    markup = InlineKeyboardMarkup(row_width=1)
    markup.add(
        InlineKeyboardButton("➕ إضافة زر جديد", callback_data="otp_btn_add"),
        InlineKeyboardButton("✏️ تعديل زر", callback_data="otp_btn_edit_list"),
        InlineKeyboardButton("🗑 حذف زر", callback_data="otp_btn_delete_list")
    )
    markup.add(InlineKeyboardButton(
        "رجوع",
        callback_data="admin",
        icon_custom_emoji_id="5321334093126842469",
        style="primary"
    ))
    
    bot.edit_message_text(
        text,
        call.message.chat.id,
        call.message.message_id,
        parse_mode="HTML",
        reply_markup=markup
    )

@bot.callback_query_handler(func=lambda call: call.data == "otp_btn_add")
def otp_btn_add_callback(call):
    user_id = call.from_user.id
    if not is_admin(user_id):
        return
    
    user_states[user_id] = {"action": "otp_btn_add_name"}
    
    bot.send_message(
        call.message.chat.id,
        "➕ <b>إضافة زر جديد</b>\n\n"
        "أرسل اسم الزر:\n"
        "(مثال: 𝕮𝖍𝖆𝖓𝖓𝖊𝖑 أو Channel)",
        parse_mode="HTML"
    )

@bot.callback_query_handler(func=lambda call: call.data == "otp_btn_edit_list")
def otp_btn_edit_list_callback(call):
    user_id = call.from_user.id
    if not is_admin(user_id):
        return
    
    global OTP_BUTTONS
    OTP_BUTTONS = load_otp_buttons()
    
    if not OTP_BUTTONS:
        bot.answer_callback_query(call.id, "❌ لا توجد أزرار للتعديل!", show_alert=True)
        return
    
    markup = InlineKeyboardMarkup(row_width=1)
    for i, btn in enumerate(OTP_BUTTONS):
        markup.add(InlineKeyboardButton(f"✏️ {btn['name']}", callback_data=f"otp_btn_edit_{i}"))
    markup.add(InlineKeyboardButton(
        "رجوع",
        callback_data="admin_otp_buttons",
        icon_custom_emoji_id="5321334093126842469",
        style="primary"
    ))
    
    bot.edit_message_text(
        "✏️ <b>اختر الزر للتعديل:</b>",
        call.message.chat.id,
        call.message.message_id,
        parse_mode="HTML",
        reply_markup=markup
    )

@bot.callback_query_handler(func=lambda call: call.data.startswith("otp_btn_edit_") and not call.data.startswith("otp_btn_edit_name_") and not call.data.startswith("otp_btn_edit_url_") and not call.data.startswith("otp_btn_edit_list"))
def otp_btn_edit_callback(call):
    user_id = call.from_user.id
    if not is_admin(user_id):
        return
    
    btn_idx = int(call.data.replace("otp_btn_edit_", ""))
    global OTP_BUTTONS
    OTP_BUTTONS = load_otp_buttons()
    
    if btn_idx >= len(OTP_BUTTONS):
        bot.answer_callback_query(call.id, "❌ الزر غير موجود!", show_alert=True)
        return
    
    btn = OTP_BUTTONS[btn_idx]
    
    markup = InlineKeyboardMarkup(row_width=1)
    markup.add(
        InlineKeyboardButton("✏️ تغيير الاسم", callback_data=f"otp_btn_edit_name_{btn_idx}"),
        InlineKeyboardButton("🔗 تغيير الرابط", callback_data=f"otp_btn_edit_url_{btn_idx}")
    )
    markup.add(InlineKeyboardButton(
        "رجوع",
        callback_data="otp_btn_edit_list",
        icon_custom_emoji_id="5321334093126842469",
        style="primary"
    ))
    
    bot.edit_message_text(
        f"✏️ <b>تعديل الزر:</b>\n\n"
        f"📝 <b>الاسم:</b> {btn['name']}\n"
        f"🔗 <b>الرابط:</b> <code>{btn['url']}</code>\n\n"
        f"اختر ما تريد تعديله:",
        call.message.chat.id,
        call.message.message_id,
        parse_mode="HTML",
        reply_markup=markup
    )

@bot.callback_query_handler(func=lambda call: call.data.startswith("otp_btn_edit_name_"))
def otp_btn_edit_name_callback(call):
    user_id = call.from_user.id
    if not is_admin(user_id):
        return
    
    btn_idx = int(call.data.replace("otp_btn_edit_name_", ""))
    user_states[user_id] = {"action": "otp_btn_edit_name", "btn_idx": btn_idx}
    
    bot.send_message(
        call.message.chat.id,
        "✏️ أرسل الاسم الجديد للزر:",
        parse_mode="HTML"
    )

@bot.callback_query_handler(func=lambda call: call.data.startswith("otp_btn_edit_url_"))
def otp_btn_edit_url_callback(call):
    user_id = call.from_user.id
    if not is_admin(user_id):
        return
    
    btn_idx = int(call.data.replace("otp_btn_edit_url_", ""))
    user_states[user_id] = {"action": "otp_btn_edit_url", "btn_idx": btn_idx}
    
    bot.send_message(
        call.message.chat.id,
        "🔗 أرسل الرابط الجديد للزر:",
        parse_mode="HTML"
    )

@bot.callback_query_handler(func=lambda call: call.data == "otp_btn_delete_list")
def otp_btn_delete_list_callback(call):
    user_id = call.from_user.id
    if not is_admin(user_id):
        return
    
    global OTP_BUTTONS
    OTP_BUTTONS = load_otp_buttons()
    
    if not OTP_BUTTONS:
        bot.answer_callback_query(call.id, "❌ لا توجد أزرار للحذف!", show_alert=True)
        return
    
    markup = InlineKeyboardMarkup(row_width=1)
    for i, btn in enumerate(OTP_BUTTONS):
        markup.add(InlineKeyboardButton(f"🗑 {btn['name']}", callback_data=f"otp_btn_delete_{i}"))
    markup.add(InlineKeyboardButton(
        "رجوع",
        callback_data="admin_otp_buttons",
        icon_custom_emoji_id="5321334093126842469",
        style="primary"
    ))
    
    bot.edit_message_text(
        "🗑 <b>اختر الزر للحذف:</b>",
        call.message.chat.id,
        call.message.message_id,
        parse_mode="HTML",
        reply_markup=markup
    )

@bot.callback_query_handler(func=lambda call: call.data.startswith("otp_btn_delete_") and not call.data.startswith("otp_btn_delete_list"))
def otp_btn_delete_callback(call):
    user_id = call.from_user.id
    if not is_admin(user_id):
        return
    
    btn_idx = int(call.data.replace("otp_btn_delete_", ""))
    global OTP_BUTTONS
    OTP_BUTTONS = load_otp_buttons()
    
    if btn_idx >= len(OTP_BUTTONS):
        bot.answer_callback_query(call.id, "❌ الزر غير موجود!", show_alert=True)
        return
    
    deleted_btn = OTP_BUTTONS.pop(btn_idx)
    save_otp_buttons(OTP_BUTTONS)
    
    bot.answer_callback_query(call.id, f"✅ تم حذف الزر: {deleted_btn['name']}", show_alert=True)
    
    text = "🔘 <b>إعدادات أزرار رسالة OTP</b>\n\n"
    if OTP_BUTTONS:
        for i, btn in enumerate(OTP_BUTTONS, 1):
            text += f"{i}. <b>{btn['name']}</b>\n   🔗 <code>{btn['url']}</code>\n\n"
    else:
        text += "لا توجد أزرار مضافة\n\n"
    
    markup = InlineKeyboardMarkup(row_width=1)
    markup.add(
        InlineKeyboardButton("➕ إضافة زر جديد", callback_data="otp_btn_add"),
        InlineKeyboardButton("✏️ تعديل زر", callback_data="otp_btn_edit_list"),
        InlineKeyboardButton("🗑 حذف زر", callback_data="otp_btn_delete_list")
    )
    markup.add(InlineKeyboardButton(
        "رجوع",
        callback_data="admin",
        icon_custom_emoji_id="5321334093126842469",
        style="primary"
    ))
    
    bot.edit_message_text(
        text,
        call.message.chat.id,
        call.message.message_id,
        parse_mode="HTML",
        reply_markup=markup
    )

_WD_ICONS = {"binance_id": "🟡", "usdt_trc20": "💲", "usdt_bep20": "🔗", "vodafone": "🔴", "paypal": "🅿️",
             "instapay": "💜", "etisalat": "🟢", "orange": "🟠"}

# أيقونات مميزة لأزرار وسائل الدفع (حط الـ emoji-id لأي وسيلة تانية هنا)
_WD_CUSTOM_ICONS = {"binance_id": "5838950799882853291", "usdt_trc20": "5359437015752401733", "usdt_bep20": "5359437015752401733", "paypal": "5364111181415996352",
                    "vodafone": "5409048419211682843", "instapay": "5409048419211682843",
                    "etisalat": "5409048419211682843", "orange": "5409048419211682843"}

def _wd_method_button(key, name):
    cb = f"wd_method_{key}"
    eid = _WD_CUSTOM_ICONS.get(key)
    if eid:
        try:
            return InlineKeyboardButton(f" {name}", callback_data=cb, icon_custom_emoji_id=eid)
        except Exception:
            pass
    return InlineKeyboardButton(f"{_WD_ICONS.get(key, '💰')} {name}", callback_data=cb)

def _withdraw_menu_send(chat_id, user_id, edit_message=None):
    """شاشة السحب: الحد الأدنى + وسائل الدفع"""
    lang = get_user_language(user_id)
    balance = get_user_referral_data(user_id).get("balance", 0.0)
    min_w = float(load_referral_settings().get("min_withdrawal", 0.5))
    methods = load_withdrawal_methods()

    markup = InlineKeyboardMarkup(row_width=2)
    btns = []
    for key in ordered_withdrawal_method_keys(methods):
        data = methods[key]
        if not data.get("enabled", True):
            continue
        name = data.get(f"name_{lang}", data.get("name_en", key))
        btns.append(_wd_method_button(key, name))
    for i in range(0, len(btns), 2):
        markup.row(*btns[i:i + 2])
    if edit_message is not None:
        markup.add(InlineKeyboardButton("رجوع" if lang == "ar" else "Back", callback_data="my_account"))

    if lang == "ar":
        text = (f"💰 <b>سحب الرصيد</b>\n\n"
                f"💵 رصيدك الحالي: <b>${balance:.4f}</b>\n"
                f"⬇️ الحد الأدنى للسحب: <b>${min_w:.2f}</b>\n\n"
                f"💳 <b>اختر وسيلة الدفع:</b>")
        if balance < min_w:
            text += f"\n\n⚠️ رصيدك أقل من الحد الأدنى للسحب."
    else:
        text = (f"💰 <b>Withdraw Balance</b>\n\n"
                f"💵 Your balance: <b>${balance:.4f}</b>\n"
                f"⬇️ Minimum withdrawal: <b>${min_w:.2f}</b>\n\n"
                f"💳 <b>Choose a payment method:</b>")
        if balance < min_w:
            text += f"\n\n⚠️ Your balance is below the minimum withdrawal."

    user_states[user_id] = {"action": "withdraw_method"}
    if edit_message is not None:
        try:
            bot.edit_message_text(text, edit_message.chat.id, edit_message.message_id, parse_mode="HTML", reply_markup=markup)
            return
        except Exception:
            pass
    bot.send_message(chat_id, text, parse_mode="HTML", reply_markup=markup)

def _wd_cancel_markup(lang):
    mk = InlineKeyboardMarkup(row_width=1)
    mk.add(InlineKeyboardButton("❌ إلغاء" if lang == "ar" else "❌ Cancel", callback_data="wd_cancel"))
    return mk

@bot.callback_query_handler(func=lambda call: call.data == "withdraw_balance")
def withdraw_balance_callback(call):
    try:
        bot.answer_callback_query(call.id)
    except Exception:
        pass
    _withdraw_menu_send(call.message.chat.id, call.from_user.id, edit_message=call.message)

@bot.callback_query_handler(func=lambda call: call.data.startswith("wd_method_"))
def withdraw_method_callback(call):
    user_id = call.from_user.id
    lang = get_user_language(user_id)
    method_key = call.data.replace("wd_method_", "")

    methods = load_withdrawal_methods()
    method_data = methods.get(method_key, {})
    if not method_data.get("enabled", True):
        bot.answer_callback_query(call.id, "❌ وسيلة الدفع دي غير متاحة حالياً" if lang == "ar" else "❌ This payment method is not available", show_alert=True)
        return

    balance = get_user_referral_data(user_id).get("balance", 0.0)
    min_w = float(load_referral_settings().get("min_withdrawal", 0.5))
    if balance < min_w:
        bot.answer_callback_query(
            call.id,
            f"❌ رصيدك (${balance:.4f}) أقل من الحد الأدنى للسحب (${min_w:.2f})" if lang == "ar"
            else f"❌ Your balance (${balance:.4f}) is below the minimum withdrawal (${min_w:.2f})",
            show_alert=True)
        return

    method_name = method_data.get(f"name_{lang}", method_data.get("name_en", method_key))
    user_states[user_id] = {"action": "withdraw_amount", "method": method_name, "method_key": method_key}
    bot.answer_callback_query(call.id)

    if lang == "ar":
        text = (f"💳 الوسيلة: <b>{html.escape(method_name)}</b>\n\n"
                f"💵 أرسل <b>المبلغ</b> اللي عاوز تسحبه\n"
                f"(من <b>${min_w:.2f}</b> إلى <b>${balance:.4f}</b>):")
    else:
        text = (f"💳 Method: <b>{html.escape(method_name)}</b>\n\n"
                f"💵 Send the <b>amount</b> you want to withdraw\n"
                f"(from <b>${min_w:.2f}</b> to <b>${balance:.4f}</b>):")
    bot.send_message(call.message.chat.id, text, parse_mode="HTML", reply_markup=_wd_cancel_markup(lang))

@bot.callback_query_handler(func=lambda call: call.data == "wd_cancel")
def withdraw_cancel_callback(call):
    user_id = call.from_user.id
    lang = get_user_language(user_id)
    st = user_states.get(user_id)
    if st and str(st.get("action", "")).startswith("withdraw"):
        del user_states[user_id]
    try:
        bot.answer_callback_query(call.id, "تم الإلغاء" if lang == "ar" else "Cancelled")
        bot.edit_message_text("❌ تم إلغاء طلب السحب." if lang == "ar" else "❌ Withdrawal request cancelled.",
                              call.message.chat.id, call.message.message_id)
    except Exception:
        pass

@bot.callback_query_handler(func=lambda call: call.data == "admin_admins_menu")
def admin_admins_menu_callback(call):
    user_id = call.from_user.id
    
    if not is_admin(user_id):
        return
    
    markup = InlineKeyboardMarkup(row_width=2)
    markup.add(
        InlineKeyboardButton("🔧 إضافة مشرف", callback_data="admin_add_admin"),
        InlineKeyboardButton("🗑 حذف مشرف", callback_data="admin_remove_admin")
    )
    markup.add(
        InlineKeyboardButton("🚫 حظر مستخدم", callback_data="admin_ban_user"),
        InlineKeyboardButton("✅ إلغاء حظر", callback_data="admin_unban_user")
    )
    markup.add(InlineKeyboardButton(
        "رجوع",
        callback_data="admin_panel",
        icon_custom_emoji_id="5321334093126842469",
        style="primary"
    ))
    
    bot.edit_message_text(
        "👥 <b>إدارة المشرفين والمستخدمين</b>\n\nاختر الإجراء المطلوب:",
        call.message.chat.id,
        call.message.message_id,
        parse_mode="HTML",
        reply_markup=markup
    )

@bot.callback_query_handler(func=lambda call: call.data == "admin_channels_menu")
def admin_channels_menu_callback(call):
    user_id = call.from_user.id
    
    if not is_admin(user_id):
        return
    
    markup = InlineKeyboardMarkup(row_width=2)
    markup.add(
        InlineKeyboardButton("➕ إضافة قناة", callback_data="admin_add_channel"),
        InlineKeyboardButton("🗑 حذف قناة", callback_data="admin_remove_channel")
    )
    markup.add(
        InlineKeyboardButton("📊 القنوات المضافة", callback_data="admin_list_channels")
    )
    markup.add(InlineKeyboardButton(
        "رجوع",
        callback_data="admin_panel",
        icon_custom_emoji_id="5321334093126842469",
        style="primary"
    ))
    
    bot.edit_message_text(
        "📢 <b>إدارة القنوات</b>\n\nاختر الإجراء المطلوب:",
        call.message.chat.id,
        call.message.message_id,
        parse_mode="HTML",
        reply_markup=markup
    )

@bot.callback_query_handler(func=lambda call: call.data in ("admin_countries", "numbers_admin_panel"))
def admin_cancel_to_menu_callback(call):
    """زراير «❌ إلغاء» اللي ماكانش ليها هاندلر → تلغي العملية وترجع"""
    if not is_admin(call.from_user.id):
        return
    user_states.pop(call.from_user.id, None)
    try:
        bot.clear_step_handler_by_chat_id(call.message.chat.id)
    except Exception:
        pass
    if call.data == "admin_countries":
        call.data = "admin_countries_menu"
        return admin_countries_menu_callback(call)
    call.data = "admin_panel"
    return admin_panel_callback(call)


@bot.callback_query_handler(func=lambda call: call.data == "admin_countries_menu")
def admin_countries_menu_callback(call):
    user_id = call.from_user.id
    
    if not is_admin(user_id):
        return
    
    markup = InlineKeyboardMarkup(row_width=2)
    markup.add(
        InlineKeyboardButton("➕ إضافة دولة", callback_data="admin_add_country"),
        InlineKeyboardButton("➖ حذف دولة", callback_data="admin_remove_country")
    )
    markup.add(
        InlineKeyboardButton("📋 الدول المتاحة", callback_data="admin_list_countries")
    )
    markup.add(InlineKeyboardButton(
        "رجوع",
        callback_data="admin_panel",
        icon_custom_emoji_id="5321334093126842469",
        style="primary"
    ))
    
    bot.edit_message_text(
        "🌍 <b>إدارة الدول</b>\n\nاختر الإجراء المطلوب:",
        call.message.chat.id,
        call.message.message_id,
        parse_mode="HTML",
        reply_markup=markup
    )

@bot.callback_query_handler(func=lambda call: call.data == "admin_groups_menu")
def admin_groups_menu_callback(call):
    user_id = call.from_user.id
    
    if not is_admin(user_id):
        return
    
    markup = InlineKeyboardMarkup(row_width=2)
    markup.add(
        InlineKeyboardButton("➕ إضافة جروب", callback_data="admin_add_group_start"),
        InlineKeyboardButton("➖ حذف جروب", callback_data="admin_remove_group")
    )
    markup.add(
        InlineKeyboardButton("📋 عرض الجروبات", callback_data="admin_list_groups")
    )
    markup.add(InlineKeyboardButton(
        "رجوع",
        callback_data="admin_panel",
        icon_custom_emoji_id="5321334093126842469",
        style="primary"
    ))
    
    bot.edit_message_text(
        "📱 <b>إدارة الجروبات</b>\n\nاختر الإجراء المطلوب:",
        call.message.chat.id,
        call.message.message_id,
        parse_mode="HTML",
        reply_markup=markup
    )

@bot.callback_query_handler(func=lambda call: call.data == "admin_add_group_start")
def admin_add_group_start_callback(call):
    user_id = call.from_user.id
    if not is_admin(user_id):
        return
    
    from telebot.types import ReplyKeyboardMarkup, KeyboardButton
    markup = ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True)
    markup.add(KeyboardButton("🔘 اختر جروب", request_chat=telebot.types.KeyboardButtonRequestChat(request_id=1, chat_is_channel=False)))
    
    bot.send_message(
        call.message.chat.id,
        "➕ <b>إضافة جروب جديد</b>\n\n"
        "إضغط على الزر بالأسفل لاختيار الجروب أو أرسل ID الجروب مباشرة:",
        parse_mode="HTML",
        reply_markup=markup
    )
    user_states[user_id] = {"action": "add_group"}

@bot.message_handler(func=lambda message: user_states.get(message.from_user.id, {}).get("action") == "add_group", content_types=['text', 'chat_shared'])
def handle_add_group_message(message):
    user_id = message.from_user.id
    if not is_admin(user_id):
        return

    group_id = None
    if message.content_type == 'chat_shared':
        group_id = message.chat_shared.chat_id
    else:
        text = message.text.strip()
        if text.startswith('-') and text[1:].isdigit() or text.isdigit():
            group_id = int(text)
    
    if group_id:
        if group_id not in GROUPS:
            GROUPS.append(group_id)
            save_groups()
            bot.send_message(message.chat.id, f"✅ تم إضافة الجروب بنجاح!\nID: <code>{group_id}</code>", parse_mode="HTML", reply_markup=ReplyKeyboardRemove())
        else:
            bot.send_message(message.chat.id, "⚠️ هذا الجروب مضاف بالفعل.", reply_markup=ReplyKeyboardRemove())
        user_states[user_id] = {}
    else:
        bot.send_message(message.chat.id, "❌ ID غير صالح. يرجى إرسال ID صحيح أو اختيار جروب من الزر.")

@bot.callback_query_handler(func=lambda call: call.data == "admin_add_group")
def admin_add_group_callback(call):
   
    admin_add_group_start_callback(call)

@bot.callback_query_handler(func=lambda call: call.data == "admin_remove_group")
def admin_remove_group_callback(call):
    user_id = call.from_user.id
    
    if not is_admin(user_id):
        return
    
    if not GROUPS:
        bot.answer_callback_query(call.id, "⚠️ لا توجد جروبات مضافة", show_alert=True)
        return
    
    groups_list = "\n".join([f"• <code>{gid}</code>" for gid in GROUPS])
    
    user_states[user_id] = {"action": "remove_group"}
    
    bot.send_message(
        call.message.chat.id,
        f"🗑 <b>حذف جروب</b>\n\n"
        f"<b>الجروبات المضافة:</b>\n{groups_list}\n\n"
        f"أرسل ID الجروب الذي تريد حذفه:",
        parse_mode="HTML"
    )

@bot.message_handler(func=lambda message: user_states.get(message.from_user.id, {}).get("action") == "remove_group")
def handle_remove_group_message(message):
    user_id = message.from_user.id
    if not is_admin(user_id):
        return

    try:
        group_id = int(message.text.strip())
        if group_id in GROUPS:
            GROUPS.remove(group_id)
            save_groups()
            bot.send_message(message.chat.id, f"✅ تم حذف الجروب <code>{group_id}</code> بنجاح!", parse_mode="HTML")
        else:
            bot.send_message(message.chat.id, "❌ هذا الجروب غير موجود في القائمة.")
    except ValueError:
        bot.send_message(message.chat.id, "❌ يرجى إرسال ID صحيح (رقم).")
    
    user_states[user_id] = {}

@bot.callback_query_handler(func=lambda call: call.data == "admin_list_groups")
def admin_list_groups_callback(call):
    user_id = call.from_user.id
    
    if not is_admin(user_id):
        return
    
    if not GROUPS:
        bot.answer_callback_query(call.id, "⚠️ لا توجد جروبات مضافة", show_alert=True)
        return
    
    groups_text = "📋 <b>الجروبات المضافة:</b>\n\n"
    for idx, gid in enumerate(GROUPS, 1):
        try:
            chat = bot.get_chat(gid)
            groups_text += f"{idx}. <b>{chat.title}</b>\n"
            groups_text += f"   🆔 <code>{gid}</code>\n\n"
        except:
            groups_text += f"{idx}. جروب غير معروف\n"
            groups_text += f"   🆔 <code>{gid}</code>\n\n"
    
    bot.send_message(call.message.chat.id, groups_text, parse_mode="HTML")

@bot.callback_query_handler(func=lambda call: call.data == "admin_broadcast_menu")
def admin_broadcast_menu_callback(call):
    user_id = call.from_user.id
    
    if not is_admin(user_id):
        return
    
    markup = InlineKeyboardMarkup(row_width=2)
    markup.add(
        InlineKeyboardButton("📣 إذاعة", callback_data="admin_broadcast_normal"),
        InlineKeyboardButton("📤 إذاعة توجيهية", callback_data="admin_broadcast_forward")
    )
    markup.add(InlineKeyboardButton(
        "رجوع",
        callback_data="admin_panel",
        icon_custom_emoji_id="5321334093126842469",
        style="primary"
    ))
    
    bot.edit_message_text(
        "📣 <b>نظام الإذاعة</b>\n\n"
        "اختر نوع الإذاعة:\n\n"
        "• <b>إذاعة:</b> رسالة جديدة لكل مستخدم\n"
        "• <b>إذاعة توجيهية:</b> إعادة توجيه رسالتك",
        call.message.chat.id,
        call.message.message_id,
        parse_mode="HTML",
        reply_markup=markup
    )

@bot.callback_query_handler(func=lambda call: call.data == "admin_broadcast_normal")
def admin_broadcast_normal_callback(call):
    user_id = call.from_user.id
    if not is_admin(user_id): return
    broadcast_state[user_id] = {"type": "normal", "step": "waiting_message"}
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton(" إلغاء", callback_data="cancel_broadcast", icon_custom_emoji_id="5321334093126842469"))
    bot.send_message(call.message.chat.id, "📣 <b>إذاعة عادية</b>\n\nأرسل الرسالة التي تريد إذاعتها:", parse_mode="HTML", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data == "admin_broadcast_forward")
def admin_broadcast_forward_callback(call):
    user_id = call.from_user.id
    if not is_admin(user_id): return
    broadcast_state[user_id] = {"type": "forward", "step": "waiting_message"}
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton(" إلغاء", callback_data="cancel_broadcast", icon_custom_emoji_id="5321334093126842469"))
    bot.send_message(call.message.chat.id, "📤 <b>إذاعة توجيهية</b>\n\nأرسل الرسالة التي تريد توجيهها:", parse_mode="HTML", reply_markup=markup)

@bot.message_handler(func=lambda msg: msg.from_user.id in broadcast_state and broadcast_state[msg.from_user.id].get("step") == "waiting_message", content_types=["text", "photo", "video", "document"])
def handle_broadcast_message(msg):
    user_id = msg.from_user.id
    state = broadcast_state[user_id]
    state["step"] = "confirm"
    state["message"] = msg
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("✅ تأكيد الإرسال", callback_data="confirm_broadcast"), InlineKeyboardButton("❌ إلغاء", callback_data="cancel_broadcast"))
    bot.reply_to(msg, "❓ <b>هل أنت متأكد من إرسال هذه الرسالة للجميع؟</b>", parse_mode="HTML", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data == "cancel_broadcast")
def cancel_broadcast_callback(call):
    user_id = call.from_user.id
    if user_id in broadcast_state:
        del broadcast_state[user_id]
    bot.answer_callback_query(call.id, "✅ تم الإلغاء")
    try:
        bot.delete_message(call.message.chat.id, call.message.message_id)
    except:
        pass

@bot.callback_query_handler(func=lambda call: call.data == "confirm_broadcast")
def confirm_broadcast_callback(call):
    user_id = call.from_user.id
    if user_id not in broadcast_state: return
    state = broadcast_state[user_id]
    msg = state["message"]
    success, failed = 0, 0
    progress = bot.send_message(call.message.chat.id, "⏳ جاري الإرسال...")
    for uid in list(USERS.keys()):
        try:
            if state["type"] == "forward":
                bot.forward_message(int(uid), msg.chat.id, msg.message_id)
            else:
                bot.copy_message(int(uid), msg.chat.id, msg.message_id)
            success += 1
        except: failed += 1
    bot.delete_message(progress.chat.id, progress.message_id)
    bot.send_message(call.message.chat.id, f"✅ <b>تم الإرسال!</b>\n\n📊 نجح: {success}\n❌ فشل: {failed}", parse_mode="HTML")
    del broadcast_state[user_id]


@bot.callback_query_handler(func=lambda call: call.data == "back_to_main")
def back_to_main_callback(call):
    user_id = call.from_user.id
    first_name = call.from_user.first_name or "User"
    lang = get_user_language(user_id)
    welcome_msg = get_mody_welcome_msg(first_name, get_lang4(user_id))
    bot.answer_callback_query(call.id)
    try:
        bot.delete_message(call.message.chat.id, call.message.message_id)
    except: pass
    bot.send_message(call.message.chat.id, welcome_msg, parse_mode="HTML", reply_markup=get_main_reply_keyboard(user_id))

@bot.callback_query_handler(func=lambda call: call.data == "admin_add_country")
def admin_add_country_callback(call):
    user_id = call.from_user.id

    if not is_admin(user_id):
        return

    user_states[user_id] = {"action": "na_add_country_file"}

    bot.send_message(
        call.message.chat.id,
        "📝 <b>Add New Country - Step 1/3</b>\n\n"
        "📤 Send the numbers file (.txt)\n\n"
        "<i>The file will be cleaned automatically and numbers extracted from each line</i>",
        parse_mode="HTML"
    )

@bot.callback_query_handler(func=lambda call: call.data == "admin_remove_country")
def admin_remove_country_callback(call):
    user_id = call.from_user.id
    if not is_admin(user_id):
        return
    
    if not COUNTRIES:
        bot.answer_callback_query(call.id, "❌ No countries added!", show_alert=True)
        return
    
    markup = InlineKeyboardMarkup(row_width=1)
    
    for cid in sorted(COUNTRIES.keys()):
        info = COUNTRIES[cid]
        cname = info.get("display_name", cid)
        flag = info.get("flag", "🌍")
        count = info.get("numbers_count", 0)
        plain_flag = extract_plain_emoji(flag)
        eid = extract_tg_emoji_id(flag)
        btn_text = f" {cname} ({count})" if eid else f"❌ {plain_flag} {cname} ({count})"
        try:
            kw = {"callback_data": f"delete_country_btn_{cid}"}
            if eid:
                kw["icon_custom_emoji_id"] = eid
                kw["style"] = "danger"
            markup.add(InlineKeyboardButton(btn_text, **kw))
        except:
            markup.add(InlineKeyboardButton(f"❌ {plain_flag} {cname} ({count})", callback_data=f"delete_country_btn_{cid}"))
    
    markup.add(InlineKeyboardButton(
        "Back",
        callback_data="admin_panel",
        icon_custom_emoji_id="5321334093126842469",
        style="primary"
    ))
    
    try:
        bot.edit_message_text(
            "🗑 <b>Delete Country</b>\n\nChoose the country to delete:",
            call.message.chat.id,
            call.message.message_id,
            parse_mode="HTML",
            reply_markup=markup
        )
    except:
        bot.send_message(
            call.message.chat.id,
            "🗑 <b>Delete Country</b>\n\nChoose the country to delete:",
            parse_mode="HTML",
            reply_markup=markup
        )

@bot.callback_query_handler(func=lambda call: call.data.startswith("delete_country_btn_"))
def delete_country_confirm_callback(call):
    user_id = call.from_user.id
    if not is_admin(user_id):
        return
    
    country_name = call.data.replace("delete_country_btn_", "")
    if country_name in COUNTRIES:
        
        file_path = COUNTRIES[country_name].get("file")
        if file_path and os.path.exists(file_path):
            try:
                os.remove(file_path)
            except:
                pass
        
        del COUNTRIES[country_name]
        save_countries()
        bot.answer_callback_query(call.id, f"✅ تم حذف {country_name} بنجاح!", show_alert=True)
        
        admin_remove_country_callback(call)
    else:
        bot.answer_callback_query(call.id, "❌ هذه الدولة غير موجودة!", show_alert=True)

@bot.callback_query_handler(func=lambda call: call.data == "admin_list_countries")
def admin_list_countries_callback(call):
    user_id = call.from_user.id

    if not is_admin(user_id):
        return

    if not COUNTRIES:
        bot.answer_callback_query(call.id, "⚠️ لا توجد دول مضافة حالياً", show_alert=True)
        return

    countries_text = "📋 <b>الدول المتاحة:</b>\n\n"
    for cid, info in COUNTRIES.items():
        cname = info.get("display_name", cid)
        original_file_name = info.get("source_file_name") or os.path.basename(info.get("file", "N/A"))
        file_index = info.get("file_index", 1)
        file_suffix = f" ({file_index})" if file_index > 1 else ""
        countries_text += f"🌍 <b>{cname}</b> {info.get('flag', '🌐')}\n"
        countries_text += f"   🆔 المعرف: <code>{cid}</code>\n"
        countries_text += f"   📊 الأرقام: {info.get('numbers_count', 0)}\n"
        countries_text += f"   ⚙️ الخدمة: {info.get('service', 'N/A')}\n"
        countries_text += f"   📄 الملف: {html.escape(str(original_file_name))}{file_suffix}\n"
        if info.get('server'):
            countries_text += f"   🖥️ السيرفر: {info.get('server')}\n"
        if info.get('platforms'):
            countries_text += f"   📱 المنصات: {', '.join(info.get('platforms', []))}\n"
        countries_text += "\n"

    bot.send_message(call.message.chat.id, countries_text, parse_mode="HTML")

@bot.callback_query_handler(func=lambda call: call.data.startswith("add_country_srv_"))
def add_country_server_callback(call):
    user_id = call.from_user.id
    
    if not is_admin(user_id):
        return
    
    if user_id not in user_states or user_states[user_id].get("action") != "add_country_server":
        bot.answer_callback_query(call.id, "❌ انتهت الجلسة!", show_alert=True)
        return
    
    server = call.data.replace("add_country_srv_", "")
    state = user_states[user_id]
    
    user_states[user_id] = {
        "action": "add_country_platforms",
        "temp_file": state.get("temp_file"),
        "country_code": state.get("country_code"),
        "country_name": state.get("country_name"),
        "num_cleaned": state.get("num_cleaned"),
        "server": server,
        "selected_platforms": []
    }
    
    markup = InlineKeyboardMarkup(row_width=2)
    markup.add(
        InlineKeyboardButton("📘 Facebook", callback_data="add_country_plt_Facebook"),
        InlineKeyboardButton("💬 WhatsApp", callback_data="add_country_plt_WhatsApp")
    )
    markup.add(
        InlineKeyboardButton("✈️ Telegram", callback_data="add_country_plt_Telegram"),
        InlineKeyboardButton("📸 Instagram", callback_data="add_country_plt_Instagram")
    )
    markup.add(
        InlineKeyboardButton("🐦 Twitter/X", callback_data="add_country_plt_Twitter"),
        InlineKeyboardButton("📱 TikTok", callback_data="add_country_plt_TikTok")
    )
    markup.add(
        InlineKeyboardButton("🎮 Discord", callback_data="add_country_plt_Discord"),
        InlineKeyboardButton("📧 Gmail", callback_data="add_country_plt_Gmail")
    )
    markup.add(
        InlineKeyboardButton("🌐 جميع المنصات", callback_data="add_country_plt_ALL")
    )
    markup.add(InlineKeyboardButton("✅ تأكيد وإنهاء", callback_data="add_country_finish"))
    markup.add(InlineKeyboardButton("❌ إلغاء", callback_data="admin_countries"))
    
    server_names = {
        "IVASMS": "🌐 IVASMS",
    }
    
    bot.edit_message_text(
        f"✅ <b>الخطوة 5/5 - اختيار المنصات</b>\n\n"
        f"🌍 الدولة: <b>{state.get('country_name')}</b>\n"
        f"🔢 رمز الدولة: <b>{state.get('country_code')}</b>\n"
        f"🖥️ السيرفر: <b>{server_names.get(server, server)}</b>\n\n"
        f"📱 <b>المنصات المختارة:</b> لا يوجد\n\n"
        f"اختر المنصات التي تعمل عليها هذه الأرقام:",
        call.message.chat.id,
        call.message.message_id,
        parse_mode="HTML",
        reply_markup=markup
    )

@bot.callback_query_handler(func=lambda call: call.data.startswith("add_country_plt_"))
def add_country_platform_callback(call):
    user_id = call.from_user.id
    
    if not is_admin(user_id):
        return
    
    if user_id not in user_states or user_states[user_id].get("action") != "add_country_platforms":
        bot.answer_callback_query(call.id, "❌ انتهت الجلسة!", show_alert=True)
        return
    
    platform = call.data.replace("add_country_plt_", "")
    state = user_states[user_id]
    selected_platforms = state.get("selected_platforms", [])
    
    if platform == "ALL":
        selected_platforms = ["Facebook", "WhatsApp", "Telegram", "Instagram", "Twitter", "TikTok", "Discord", "Gmail"]
    elif platform in selected_platforms:
        selected_platforms.remove(platform)
    else:
        selected_platforms.append(platform)
    
    user_states[user_id]["selected_platforms"] = selected_platforms
    
    platform_icons = {
        "Facebook": "📘", "WhatsApp": "💬", "Telegram": "✈️",
        "Instagram": "📸", "Twitter": "🐦", "TikTok": "📱",
        "Discord": "🎮", "Gmail": "📧"
    }
    
    markup = InlineKeyboardMarkup(row_width=2)
    
    def get_btn_text(name, icon):
        check = "✅" if name in selected_platforms else ""
        return f"{check} {icon} {name}"
    
    markup.add(
        InlineKeyboardButton(get_btn_text("Facebook", "📘"), callback_data="add_country_plt_Facebook"),
        InlineKeyboardButton(get_btn_text("WhatsApp", "💬"), callback_data="add_country_plt_WhatsApp")
    )
    markup.add(
        InlineKeyboardButton(get_btn_text("Telegram", "✈️"), callback_data="add_country_plt_Telegram"),
        InlineKeyboardButton(get_btn_text("Instagram", "📸"), callback_data="add_country_plt_Instagram")
    )
    markup.add(
        InlineKeyboardButton(get_btn_text("Twitter", "🐦"), callback_data="add_country_plt_Twitter"),
        InlineKeyboardButton(get_btn_text("TikTok", "📱"), callback_data="add_country_plt_TikTok")
    )
    markup.add(
        InlineKeyboardButton(get_btn_text("Discord", "🎮"), callback_data="add_country_plt_Discord"),
        InlineKeyboardButton(get_btn_text("Gmail", "📧"), callback_data="add_country_plt_Gmail")
    )
    markup.add(
        InlineKeyboardButton("🌐 جميع المنصات", callback_data="add_country_plt_ALL")
    )
    markup.add(InlineKeyboardButton("✅ تأكيد وإنهاء", callback_data="add_country_finish"))
    markup.add(InlineKeyboardButton("❌ إلغاء", callback_data="admin_countries"))
    
    server_names = {
        "IVASMS": "🌐 IVASMS",
    }

    platform_icons = {
        "Facebook": "📘", "WhatsApp": "💬", "Telegram": "✈️",
        "Instagram": "📸", "Twitter": "🐦", "TikTok": "📱",
        "Discord": "🎮", "Gmail": "📧"
    }
    
    platforms_text = ", ".join([f"{platform_icons.get(p, '📱')} {p}" for p in selected_platforms]) if selected_platforms else "لا يوجد"
    
    try:
        bot.edit_message_text(
            f"✅ <b>الخطوة 5/5 - اختيار المنصات</b>\n\n"
            f"🌍 الدولة: <b>{state.get('country_name')}</b>\n"
            f"🔢 رمز الدولة: <b>{state.get('country_code')}</b>\n"
            f"🖥️ السيرفر: <b>{server_names.get(state.get('server'), state.get('server'))}</b>\n\n"
            f"📱 <b>المنصات المختارة:</b> {platforms_text}\n\n"
            f"اختر المنصات التي تعمل عليها هذه الأرقام:",
            call.message.chat.id,
            call.message.message_id,
            parse_mode="HTML",
            reply_markup=markup
        )
    except:
        pass
    
    bot.answer_callback_query(call.id)


@bot.callback_query_handler(func=lambda call: call.data == "add_country_finish")
def add_country_finish_callback(call):
    user_id = call.from_user.id
    if not is_admin(user_id): return
    if user_id not in user_states or user_states[user_id].get("action") != "add_country_platforms":
        bot.answer_callback_query(call.id, "❌ انتهت الجلسة!", show_alert=True)
        return
    
    state = user_states[user_id]
    temp_file = state.get("temp_file")
    server = state.get("server")
    selected_platforms = state.get("selected_platforms", ["WhatsApp"])
    
    bot.edit_message_text("🔍 جاري فحص الملف وتحديد الدولة تلقائياً...", call.message.chat.id, call.message.message_id)
    
    prefix = detect_country_code_from_file(temp_file)
    if not prefix:
        bot.send_message(call.message.chat.id, "❌ لم أتمكن من تحديد رمز الدولة من الملف.")
        return

    country_name, flag, region_code = detect_country_from_number(prefix)
    count, total, rejected = clean_and_filter_numbers(temp_file, prefix)
    
    if count == 0:
        bot.send_message(call.message.chat.id, f"❌ الملف لا يحتوي على أرقام تبدأ بـ +{prefix}")
        return

    final_country_name = country_name
    if region_code == "EG": final_country_name = "مصر"
    final_country_name, country_file_index = get_country_file_label(final_country_name, prefix)
    
    final_filename = f"numbers_{prefix}_{uuid.uuid4().hex[:8]}.txt"
    if os.path.exists(temp_file):
        os.rename(temp_file, final_filename)

    
    unique_id = uuid.uuid4().hex[:12]
    country_id = f"{final_country_name}_{unique_id}"
    
    
    timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")
    final_filename = f"numbers_{prefix}_{timestamp_str}_{unique_id}.txt"
    
    if os.path.exists(temp_file):
        
        while os.path.exists(final_filename):
            unique_id = uuid.uuid4().hex[:12]
            final_filename = f"numbers_{prefix}_{timestamp_str}_{unique_id}.txt"
            country_id = f"{final_country_name}_{unique_id}"
            
        os.rename(temp_file, final_filename)
        print(f"✅ تم حفظ الملف باسم فريد: {final_filename}")

    COUNTRIES[country_id] = {
        "display_name": final_country_name,
        "file": final_filename,
        "code": prefix,
        "flag": flag,
        "server": server,
        "platforms": selected_platforms,
        "numbers_count": state.get("admin_count", count),
        "source_file_name": state.get("original_file_name", ""),
        "file_index": country_file_index,
        "added_by": user_id,
        "added_at": datetime.now().isoformat()
    }
    
   
    with open(COUNTRIES_FILE, "w", encoding="utf-8") as f:
        json.dump(COUNTRIES, f, indent=2, ensure_ascii=False)
    
    del user_states[user_id]
    bot.send_message(
        call.message.chat.id,
        f"✅ <b>تم إضافة الدولة بنجاح!</b>\n\n"
        f"🌍 الدولة: {flag} {final_country_name} (#{region_code})\n"
        f"🔢 الرمز: +{prefix}\n"
        f"📱 العدد: {count} رقم\n"
        f"🖥 السيرفر: {server}\n"
        f"✨ تم التحديد تلقائياً من محتوى الملف",
        parse_mode="HTML"
    )


@bot.callback_query_handler(func=lambda call: call.data == "admin_add_channel")
def admin_add_channel_callback(call):
    user_id = call.from_user.id

    if not is_admin(user_id):
        return

    user_states[user_id] = {"action": "add_channel"}

    bot.send_message(
        call.message.chat.id,
        "📢 <b>إضافة قناة اشتراك إجباري</b>\n\n"
        "أرسل رابط القناة أو معرفها:\n\n"
        "<b>أمثلة:</b>\n"
        "• <code>@mody_6_otp</code>\n"
        "• <code>https://t.me/mody</code>\n"
        "• <code>-1003730743267</code> (ID)\n\n"
        "<b>ملاحظة:</b> يجب أن يكون البوت مشرفاً في القناة!",
        parse_mode="HTML"
    )

@bot.callback_query_handler(func=lambda call: call.data == "admin_remove_channel")
def admin_remove_channel_callback(call):
    user_id = call.from_user.id

    if not is_admin(user_id):
        return

    if not CHANNELS:
        bot.answer_callback_query(call.id, "⚠️ لا توجد قنوات مضافة حالياً", show_alert=True)
        return

    channels_list = "\n".join([f"{idx+1}. {ch['name']} ({ch['username']})" for idx, ch in enumerate(CHANNELS)])

    user_states[user_id] = {"action": "remove_channel"}

    bot.send_message(
        call.message.chat.id,
        f"🗑 <b>حذف قناة</b>\n\n"
        f"<b>القنوات المضافة:</b>\n{channels_list}\n\n"
        f"أرسل رقم القناة التي تريد حذفها:",
        parse_mode="HTML"
    )

@bot.callback_query_handler(func=lambda call: call.data == "admin_list_channels")
def admin_list_channels_callback(call):
    user_id = call.from_user.id

    if not is_admin(user_id):
        return

    if not CHANNELS:
        bot.answer_callback_query(call.id, "⚠️ لا توجد قنوات مضافة حالياً", show_alert=True)
        return

    channels_text = "📊 <b>القنوات المضافة:</b>\n\n"
    for idx, ch in enumerate(CHANNELS, 1):
        channels_text += f"{idx}. 📢 <b>{ch['name']}</b>\n"
        channels_text += f"   🔗 {ch['username']}\n"
        channels_text += f"   🆔 ID: <code>{ch['id']}</code>\n\n"

    bot.send_message(call.message.chat.id, channels_text, parse_mode="HTML")

@bot.callback_query_handler(func=lambda call: call.data == "admin_add_admin")
def admin_add_admin_callback(call):
    user_id = call.from_user.id
    if user_id != MAIN_ADMIN_ID:
        bot.answer_callback_query(call.id, "❌ عذراً، المالك فقط يمكنه إضافة مشرفين!", show_alert=True)
        return
    user_states[user_id] = {"action": "add_admin"}
    bot.send_message(call.message.chat.id, "🔧 <b>إضافة مشرف جديد</b>\n\nأرسل معرف المستخدم (User ID) الذي تريد جعله مشرفاً:", parse_mode="HTML")

@bot.callback_query_handler(func=lambda call: call.data == "admin_remove_admin")
def admin_remove_admin_callback(call):
    user_id = call.from_user.id
    if user_id != MAIN_ADMIN_ID:
        bot.answer_callback_query(call.id, "❌ عذراً، المالك فقط يمكنه حذف مشرفين!", show_alert=True)
        return
    
    admins_list = ""
    for aid in ADMINS:
        status = " (المالك 👑)" if aid == MAIN_ADMIN_ID else ""
        admins_list += f"• <code>{aid}</code>{status}\n"
    
    user_states[user_id] = {"action": "remove_admin"}
    bot.send_message(
        call.message.chat.id, 
        f"🗑 <b>حذف مشرف</b>\n\n📋 <b>المشرفون الحاليون:</b>\n{admins_list}\n\nأرسل معرف المشرف الذي تريد حذفه:", 
        parse_mode="HTML"
    )

@bot.callback_query_handler(func=lambda call: call.data == "admin_ban_user")
def admin_ban_user_callback(call):
    user_id = call.from_user.id

    if not is_admin(user_id):
        return

    user_states[user_id] = {"action": "ban_user"}

    bot.send_message(
        call.message.chat.id,
        "🚫 <b>حظر مستخدم</b>\n\n"
        "أرسل ID المستخدم:",
        parse_mode="HTML"
    )

@bot.callback_query_handler(func=lambda call: call.data == "admin_unban_user")
def admin_unban_user_callback(call):
    user_id = call.from_user.id

    if not is_admin(user_id):
        return

    if not BANNED:
        bot.answer_callback_query(call.id, "⚠️ لا يوجد مستخدمين محظورين!", show_alert=True)
        return

    banned_list = "\n".join([f"• <code>{uid}</code>" for uid in BANNED])

    user_states[user_id] = {"action": "unban_user"}

    bot.send_message(
        call.message.chat.id,
        f"✅ <b>إلغاء حظر مستخدم</b>\n\n"
        f"<b>المحظورين:</b>\n{banned_list}\n\n"
        f"أرسل ID المستخدم:",
        parse_mode="HTML"
    )

@bot.callback_query_handler(func=lambda call: call.data == "admin_set_otp_group")
def admin_set_otp_group_callback(call):
    user_id = call.from_user.id

    if not is_admin(user_id):
        return

    user_states[user_id] = {"action": "set_otp_group"}

    bot.send_message(
        call.message.chat.id,
        "📬 <b>تعيين مجموعة OTP</b>\n\n"
        "أرسل ID المجموعة التي سيتم إرسال رسائل OTP إليها:",
        parse_mode="HTML"
    )


@bot.callback_query_handler(func=lambda call: call.data == "admin_accounts_menu")
def admin_accounts_menu_callback(call):
    user_id = call.from_user.id
    
    if not is_admin(user_id):
        bot.answer_callback_query(call.id, "⛔️ غير مصرح لك بالوصول", show_alert=True)
        return
    
    bot.edit_message_text(
        "👥 <b>إدارة الحسابات</b>\n\nاختر الموقع لإدارة حساباته:",
        call.message.chat.id,
        call.message.message_id,
        parse_mode="HTML",
        reply_markup=get_accounts_menu()
    )

@bot.callback_query_handler(func=lambda call: call.data.startswith("accounts_site_"))
def accounts_site_callback(call):
    user_id = call.from_user.id
    
    if not is_admin(user_id):
        return
    
    site_key = call.data.replace("accounts_site_", "")
    site_name = SETTINGS[site_key]["name"]
    accounts = get_site_accounts(site_key)
    
    accounts_text = f"👥 <b>حسابات {site_name}</b>\n\n"
    if accounts:
        accounts_text += f"📊 عدد الحسابات: {len(accounts)}\n\n"
        for idx, account in enumerate(accounts, 1):
            username = account.get("username", "N/A")
            accounts_text += f"{idx}. 👤 <code>{username}</code>\n"
    else:
        accounts_text += "⚠️ لا توجد حسابات مضافة\n"
    
    accounts_text += "\nاختر حساباً لعرض تفاصيله أو أضف حساباً جديداً:"
    
    bot.edit_message_text(
        accounts_text,
        call.message.chat.id,
        call.message.message_id,
        parse_mode="HTML",
        reply_markup=get_site_accounts_menu(site_key)
    )

@bot.callback_query_handler(func=lambda call: call.data.startswith("view_account_"))
def view_account_callback(call):
    user_id = call.from_user.id
    
    if not is_admin(user_id):
        return
    
    data = call.data.replace("view_account_", "")
    parts = data.rsplit("_", 1)
    if len(parts) < 2:
        return
    
    site_key, account_id = parts[0], parts[1]
    account = get_account_by_id(site_key, account_id)
    
    if not account:
        bot.answer_callback_query(call.id, "❌ الحساب غير موجود", show_alert=True)
        return
    
    site_name = SETTINGS[site_key]["name"]
    full_id = account.get("id", "")
    
    account_text = (
        f"👤 <b>تفاصيل الحساب - {site_name}</b>\n\n"
        f"📛 <b>اليوزر:</b> <code>{account.get('username', 'N/A')}</code>\n"
        f"🔑 <b>الباسورد:</b> <code>{account.get('password', 'N/A')}</code>\n"
        f"🆔 <b>ID:</b> <code>{full_id[:8]}...</code>\n"
    )

    api_key = (account.get("api_key") or account.get("api_token") or "").strip()
    if api_key:
        account_text += f"🗝 <b>API Key:</b> <code>{api_key[:16]}...</code>\n"
    
    bot.edit_message_text(
        account_text,
        call.message.chat.id,
        call.message.message_id,
        parse_mode="HTML",
        reply_markup=get_account_details_menu(site_key, full_id)
    )

@bot.callback_query_handler(func=lambda call: call.data.startswith("add_account_"))
def add_account_callback(call):
    user_id = call.from_user.id
    
    if not is_admin(user_id):
        return
    
    site_key = call.data.replace("add_account_", "")
    site_name = SETTINGS[site_key]["name"]
    
    user_states[user_id] = {"action": "add_account_username", "site_key": site_key}
    
    bot.send_message(
        call.message.chat.id,
        f"➕ <b>إضافة حساب جديد - {site_name}</b>\n\n"
        f"📝 الخطوة 1/2: أرسل اسم المستخدم (Username):",
        parse_mode="HTML"
    )

@bot.callback_query_handler(func=lambda call: call.data.startswith("delete_account_"))
def delete_account_callback(call):
    user_id = call.from_user.id
    
    if not is_admin(user_id):
        return
    
    data = call.data.replace("delete_account_", "")
    parts = data.rsplit("_", 1)
    if len(parts) < 2:
        return
    
    site_key, account_id = parts[0], parts[1]
    site_name = SETTINGS[site_key]["name"]
    account = get_account_by_id(site_key, account_id)
    
    if not account:
        bot.answer_callback_query(call.id, "❌ الحساب غير موجود", show_alert=True)
        return
    
    accounts = get_site_accounts(site_key)
    if len(accounts) <= 1:
        bot.answer_callback_query(
            call.id, 
            "⚠️ لا يمكن حذف الحساب الوحيد!\nيجب أن يبقى حساب واحد على الأقل لكل موقع.", 
            show_alert=True
        )
        return
    
    username = account.get("username", "N/A")
    full_id = account.get("id", "")
    success = delete_account(site_key, full_id)
    
    if success:
        bot.answer_callback_query(call.id, f"✅ تم حذف الحساب {username} بنجاح!", show_alert=True)
        
        accounts = get_site_accounts(site_key)
        accounts_text = f"👥 <b>حسابات {site_name}</b>\n\n"
        accounts_text += f"📊 عدد الحسابات: {len(accounts)}\n\n"
        for idx, acc in enumerate(accounts, 1):
            acc_username = acc.get("username", "N/A")
            accounts_text += f"{idx}. 👤 <code>{acc_username}</code>\n"
        accounts_text += "\nاختر حساباً لعرض تفاصيله أو أضف حساباً جديداً:"
        
        bot.edit_message_text(
            accounts_text,
            call.message.chat.id,
            call.message.message_id,
            parse_mode="HTML",
            reply_markup=get_site_accounts_menu(site_key)
        )
    else:
        bot.answer_callback_query(call.id, "❌ فشل حذف الحساب", show_alert=True)

@bot.callback_query_handler(func=lambda call: call.data == "admin_sites_menu" or call.data == "admin")
def sites_menu_callback(call):
    user_id = call.from_user.id
    
    if not is_admin(user_id):
        bot.answer_callback_query(call.id, "⛔️ غير مصرح لك بالوصول", show_alert=True)
        return
    
    if call.data == "admin":
        bot.edit_message_text(
            "🎛 <b>لوحة الإدارة</b>\n\nاختر الإجراء المطلوب:",
            call.message.chat.id,
            call.message.message_id,
            parse_mode="HTML",
            reply_markup=get_admin_menu()
        )
    else:
        bot.edit_message_text(
            "⚙️ <b>إعدادات المواقع</b>\n\nاختر الموقع لتعديل إعداداته:",
            call.message.chat.id,
            call.message.message_id,
            parse_mode="HTML",
            reply_markup=get_sites_menu()
        )

@bot.callback_query_handler(func=lambda call: call.data.startswith("site_config_"))
def site_config_callback(call):
    user_id = call.from_user.id
    
    if not is_admin(user_id):
        return
    
    site_key = call.data.replace("site_config_", "")
    site_config = SETTINGS.get(site_key, {})
    site_name = site_config.get("name", site_key)
    accounts = get_site_accounts(site_key)
    
    if len(accounts) > 1:
        accounts_text = f"⚙️ <b>إعدادات {site_name}</b>\n\n"
        accounts_text += f"👥 <b>عدد الحسابات:</b> {len(accounts)}\n\n"
        accounts_text += "اختر الحساب الذي تريد التحكم فيه:"
        
        bot.edit_message_text(
            accounts_text,
            call.message.chat.id,
            call.message.message_id,
            parse_mode="HTML",
            reply_markup=get_site_accounts_selection_menu(site_key)
        )
    else:
        first_account = accounts[0] if accounts else {"username": "N/A", "password": "", "id": ""}
        account_id = first_account.get("id", "")
        
        info_text = (
            f"⚙️ <b>إعدادات {site_name}</b>\n\n"
            f"👤 <b>الحساب:</b> <code>{first_account.get('username', 'N/A')}</code>\n"
            f"🔑 <b>الباسورد:</b> <code>{'*' * len(first_account.get('password', ''))}</code>\n"
            f"⏱ <b>فترة البحث:</b> {site_config.get('check_interval', 0)} ثانية\n"
            f"⏳ <b>وقت الانتظار:</b> {site_config.get('timeout', 0)} ثانية\n\n"
            f"اختر الإجراء المطلوب:"
        )
        
        bot.edit_message_text(
            info_text,
            call.message.chat.id,
            call.message.message_id,
            parse_mode="HTML",
            reply_markup=get_site_config_menu(site_key, account_id)
        )

@bot.callback_query_handler(func=lambda call: call.data.startswith("select_account_config_"))
def select_account_config_callback(call):
    user_id = call.from_user.id
    
    if not is_admin(user_id):
        return
    
    data = call.data.replace("select_account_config_", "")
    parts = data.rsplit("_", 1)
    if len(parts) < 2:
        return
    
    site_key, account_id = parts[0], parts[1]
    site_config = SETTINGS.get(site_key, {})
    site_name = site_config.get("name", site_key)
    account = get_account_by_id(site_key, account_id)
    
    if not account:
        bot.answer_callback_query(call.id, "❌ الحساب غير موجود", show_alert=True)
        return
    
    info_text = (
        f"⚙️ <b>إعدادات {site_name}</b>\n\n"
        f"👤 <b>الحساب:</b> <code>{account.get('username', 'N/A')}</code>\n"
        f"🔑 <b>الباسورد:</b> <code>{'*' * len(account.get('password', ''))}</code>\n"
        f"⏱ <b>فترة البحث:</b> {site_config.get('check_interval', 0)} ثانية\n"
        f"⏳ <b>وقت الانتظار:</b> {site_config.get('timeout', 0)} ثانية\n\n"
        f"اختر الإجراء المطلوب:"
    )
    
    bot.edit_message_text(
        info_text,
        call.message.chat.id,
        call.message.message_id,
        parse_mode="HTML",
        reply_markup=get_site_config_menu(site_key, account_id)
    )

@bot.callback_query_handler(func=lambda call: call.data.startswith("site_change_user_"))
def site_change_user_callback(call):
    user_id = call.from_user.id
    
    if not is_admin(user_id):
        return
    
    data_parts = call.data.replace("site_change_user_", "").rsplit("_", 1)
    site_key = data_parts[0]
    account_id = data_parts[1] if len(data_parts) > 1 else None
    
    # لو مفيش حساب محدد → خد أول حساب في اللوحة
    if not account_id and site_key in ONLY_PANELS:
        accounts = get_site_accounts(site_key)
        if accounts:
            account = accounts[0]
            account_id = account.get("id", "")[:8]
        else:
            bot.answer_callback_query(call.id, "❌ لا يوجد حساب مسجل", show_alert=True)
            return

    account = get_account_by_id(site_key, account_id) if account_id else None
    
    if not account:
        bot.answer_callback_query(call.id, "❌ الحساب غير موجود", show_alert=True)
        return
    
    full_id = account.get("id", "")
    
    if SETTINGS.get(site_key, {}).get("api_mode"):   # IVASMS شغالة بـ API → نغيّر الـ Token
        user_states[user_id] = {
            "action": "change_site_api_token",
            "site_key": site_key,
            "account_id": full_id
        }
        site_name = SETTINGS[site_key]["name"]
        _tok = str(account.get('api_token') or '')
        bot.send_message(
            call.message.chat.id,
            f"🔑 <b>تغيير API Token - {site_name}</b>\n\n"
            f"الـ Token الحالي: <code>{html.escape(_tok[:12] + '…' if len(_tok) > 12 else (_tok or 'N/A'))}</code>\n\n"
            f"أرسل الـ API Token الجديد:",
            parse_mode="HTML"
        )
        return

    user_states[user_id] = {
        "action": "change_site_username",
        "site_key": site_key,
        "account_id": full_id
    }
    site_name = SETTINGS[site_key]["name"]
    bot.send_message(
        call.message.chat.id,
        f"👤 <b>تغيير اليوزر - {site_name}</b>\n\n"
        f"الحساب الحالي: <code>{account.get('username', 'N/A')}</code>\n\n"
        f"أرسل اسم المستخدم الجديد:",
        parse_mode="HTML"
    )

@bot.callback_query_handler(func=lambda call: call.data.startswith("site_change_pass_"))
def site_change_pass_callback(call):
    user_id = call.from_user.id
    
    if not is_admin(user_id):
        return
    
    data_parts = call.data.replace("site_change_pass_", "").rsplit("_", 1)
    site_key = data_parts[0]
    account_id = data_parts[1] if len(data_parts) > 1 else None
    # لو مفيش حساب محدد → خد أول حساب في اللوحة
    if not account_id and site_key in ONLY_PANELS:
        accounts = get_site_accounts(site_key)
        if accounts:
            account = accounts[0]
            account_id = account.get("id", "")[:8]
        else:
            bot.answer_callback_query(call.id, "❌ لا يوجد حساب مسجل", show_alert=True)
            return

    account = get_account_by_id(site_key, account_id) if account_id else None
    
    if not account:
        bot.answer_callback_query(call.id, "❌ الحساب غير موجود", show_alert=True)
        return
    
    full_id = account.get("id", "")
    site_name = SETTINGS[site_key]["name"]

    user_states[user_id] = {
        "action": "change_site_password",
        "site_key": site_key,
        "account_id": full_id
    }
    
    bot.send_message(
        call.message.chat.id,
        f"🔑 <b>تغيير الباسورد - {site_name}</b>\n\n"
        f"الحساب: <code>{account.get('username', 'N/A')}</code>\n\n"
        f"أرسل كلمة المرور الجديدة:",
        parse_mode="HTML"
    )

@bot.callback_query_handler(func=lambda call: call.data.startswith("site_change_interval_"))
def site_change_interval_callback(call):
    user_id = call.from_user.id
    
    if not is_admin(user_id):
        return
    
    site_key = call.data.replace("site_change_interval_", "")
    site_name = SETTINGS[site_key]["name"]
    current = SETTINGS[site_key]["check_interval"]
    
    user_states[user_id] = {"action": "change_site_interval", "site_key": site_key}
    
    bot.send_message(
        call.message.chat.id,
        f"⏱ <b>تغيير فترة البحث - {site_name}</b>\n\n"
        f"📊 الفترة الحالية: {current} ثانية\n\n"
        f"أرسل الفترة الجديدة بالثواني:",
        parse_mode="HTML"
    )

@bot.callback_query_handler(func=lambda call: call.data.startswith("site_change_timeout_"))
def site_change_timeout_callback(call):
    user_id = call.from_user.id
    
    if not is_admin(user_id):
        return
    
    site_key = call.data.replace("site_change_timeout_", "")
    site_name = SETTINGS[site_key]["name"]
    current = SETTINGS[site_key]["timeout"]
    
    user_states[user_id] = {"action": "change_site_timeout", "site_key": site_key}
    
    bot.send_message(
        call.message.chat.id,
        f"⏳ <b>تغيير وقت الانتظار - {site_name}</b>\n\n"
        f"📊 الوقت الحالي: {current} ثانية\n\n"
        f"أرسل الوقت الجديد بالثواني:",
        parse_mode="HTML"
    )

@bot.callback_query_handler(func=lambda call: call.data.startswith("site_test_login_"))
def site_test_login_callback(call):
    user_id = call.from_user.id
    
    if not is_admin(user_id):
        return
    
    data_parts = call.data.replace("site_test_login_", "").rsplit("_", 1)
    site_key = data_parts[0]
    account_id = data_parts[1] if len(data_parts) > 1 else None
    site_name = SETTINGS[site_key]["name"]
    # لو مفيش حساب محدد → خد أول حساب في اللوحة
    if not account_id and site_key in ONLY_PANELS:
        accounts = get_site_accounts(site_key)
        if accounts:
            account = accounts[0]
            account_id = account.get("id", "")[:8]
        else:
            bot.answer_callback_query(call.id, "❌ لا يوجد حساب مسجل", show_alert=True)
            return

    account = get_account_by_id(site_key, account_id) if account_id else None
    
    if not account:
        bot.answer_callback_query(call.id, "❌ الحساب غير موجود", show_alert=True)
        return
    
    bot.answer_callback_query(call.id, f"🔄 جاري اختبار تسجيل الدخول ل {account.get('username')}...")
    
    bot.send_message(
        call.message.chat.id,
        f"🔓 <b>اختبار تسجيل الدخول - {site_name}</b>\n\n"
        f"👤 الحساب: <code>{account.get('username')}</code>\n\n"
        f"⏳ جاري الاتصال والتحقق...",
        parse_mode="HTML"
    )
    
    Thread(target=test_site_login, args=(call.message.chat.id, site_key, account_id)).start()

@bot.callback_query_handler(func=lambda call: call.data.startswith("site_test_fetch_"))
def site_test_fetch_callback(call):
    user_id = call.from_user.id
    
    if not is_admin(user_id):
        return
    
    data_parts = call.data.replace("site_test_fetch_", "").rsplit("_", 1)
    site_key = data_parts[0]
    account_id = data_parts[1] if len(data_parts) > 1 else None
    site_name = SETTINGS[site_key]["name"]
    # لو مفيش حساب محدد → خد أول حساب في اللوحة
    if not account_id and site_key in ONLY_PANELS:
        accounts = get_site_accounts(site_key)
        if accounts:
            account = accounts[0]
            account_id = account.get("id", "")[:8]
        else:
            bot.answer_callback_query(call.id, "❌ لا يوجد حساب مسجل", show_alert=True)
            return

    account = get_account_by_id(site_key, account_id) if account_id else None
    
    if not account:
        bot.answer_callback_query(call.id, "❌ الحساب غير موجود", show_alert=True)
        return
    
    bot.answer_callback_query(call.id, f"🔄 جاري جلب آخر كود من {account.get('username')}...")
    
    bot.send_message(
        call.message.chat.id,
        f"📥 <b>اختبار جلب الكود - {site_name}</b>\n\n"
        f"👤 الحساب: <code>{account.get('username')}</code>\n\n"
        f"⏳ جاري جلب آخر رسالة...",
        parse_mode="HTML"
    )
    
    Thread(target=test_site_fetch, args=(call.message.chat.id, site_key, account_id)).start()

@bot.callback_query_handler(func=lambda call: call.data.startswith("country_"))
def country_selection_callback(call):
    user_id = call.from_user.id
    lang = get_user_language(user_id)
    channels = check_subscription(user_id)
    if channels:
        bot.answer_callback_query(call.id, ml(user_id, "subscribe_first"), show_alert=True)
        return
    country_name = call.data.replace("country_", "")
    if country_name not in COUNTRIES:
        bot.answer_callback_query(call.id, ml(user_id, "country_not_found"), show_alert=True)
        return
    bot.answer_callback_query(call.id)
    _assign_number(call.message, user_id, country_name, lang)


@bot.callback_query_handler(func=lambda call: call.data == "change_number")
def change_number_callback(call):
    user_id = call.from_user.id
    lang = get_user_language(user_id)

    channels = check_subscription(user_id)

    if channels:
        bot.answer_callback_query(call.id, ml(user_id, "subscribe_first"), show_alert=True)
        return

    user_data = USERS.get(str(user_id))
    if not user_data:
        bot.answer_callback_query(call.id, "❌ User data not found!", show_alert=True)
        return
        
    country_name = user_data.get("country") or user_data.get("selected_country")
    if not country_name:
        bot.answer_callback_query(call.id, ml(user_id, "no_country_selected"), show_alert=True)
        return
    number = get_random_number(country_name)

    if not number:
        bot.answer_callback_query(call.id, ml(user_id, "no_numbers"), show_alert=True)
        return

    country_info = COUNTRIES.get(country_name, {})
    service_type = country_info.get("service", "WS")
    flag = country_info.get("flag", "🌍")
    country_code = country_info.get("code", "")
    platform = user_data.get("platform", country_info.get("platforms", ["General"])[0] if country_info.get("platforms") else "General")

    display_number = f'+{number.lstrip("+")}'

    USERS[str(user_id)]["selected_number"] = number
    save_users()

    localized_country_name, _, _ = detect_country_from_number(country_code, user_id) if country_code else ("", "", "")
    if not localized_country_name:
        localized_country_name = country_info.get("display_name", country_name)

    flag_emoji_id = extract_tg_emoji_id(flag)
    links = load_button_links()

    # نص "Waiting for otp 🔥" زي الصورة الثالثة
    # جلب 4 أرقام جديدة
    country_name2 = user_data.get("country") or user_data.get("selected_country", "")
    new_display4 = []
    fname4 = COUNTRIES.get(country_name2, {}).get("file", "")
    if fname4 and os.path.exists(fname4):
        try:
            with open(fname4, "r", encoding="utf-8") as fh4:
                all4 = [l.strip() for l in fh4 if l.strip()]
            new_display4 = random.sample(all4, min(4, len(all4)))
        except: pass
    if not new_display4:
        new_display4 = [number]
    
    USERS[str(user_id)]["selected_number"] = new_display4[0]
    USERS[str(user_id)]["display_numbers"] = new_display4
    USERS[str(user_id)]["selected_numbers"] = new_display4
    USERS[str(user_id)]["reserved_at"] = time.time()   # ⏰ بداية مدة الحجز
    USERS[str(user_id)]["last_seen"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    save_users()
    
    flag4 = COUNTRIES.get(country_name2, {}).get("flag", "🌍")
    feid4 = extract_tg_emoji_id(flag4)
    plain_flag4 = extract_plain_emoji(flag4)
    flag_display4 = f"<tg-emoji emoji-id='{feid4}'>{plain_flag4}</tg-emoji>" if feid4 else plain_flag4

    country_display_name = COUNTRIES.get(country_name2, {}).get("display_name", country_name2)

    if lang == "ar":
        new_msg   = (f"{flag_display4} <b>{country_display_name} Number Assigned:</b>\n"
                     f"╭───────────────╮\n│    <tg-emoji emoji-id='5451732530048802485'>⏳</tg-emoji> <b>في انتظار الكود...</b>\n╰───────────────╯")
        _cn_txt   = "تغيير الرقم"
        _cc_txt   = "تغيير الدولة"
        _grp_txt  = "جروب OTP"
        _ans_txt  = "✅ تم تغيير الأرقام!"
    elif lang == "bn":
        new_msg   = (f"{flag_display4} <b>{country_display_name} Number Assigned:</b>\n"
                     f"╭───────────────╮\n│    <tg-emoji emoji-id='5451732530048802485'>⏳</tg-emoji> <b>OTP-এর জন্য অপেক্ষা করছি...</b>\n╰───────────────╯")
        _cn_txt   = "নম্বর পরিবর্তন"
        _cc_txt   = "দেশ পরিবর্তন"
        _grp_txt  = "OTP গ্রুপ"
        _ans_txt  = "✅ নম্বর পরিবর্তিত!"
    elif lang == "id":
        new_msg   = (f"{flag_display4} <b>{country_display_name} Number Assigned:</b>\n"
                     f"╭───────────────╮\n│    <tg-emoji emoji-id='5451732530048802485'>⏳</tg-emoji> <b>Menunggu OTP...</b>\n╰───────────────╯")
        _cn_txt   = "Ganti Nomor"
        _cc_txt   = "Ganti Negara"
        _grp_txt  = "Grup OTP"
        _ans_txt  = "✅ Nomor diubah!"
    elif lang == "hi":
        new_msg   = (f"{flag_display4} <b>{country_display_name} Number Assigned:</b>\n"
                     f"╭───────────────╮\n│    <tg-emoji emoji-id='5451732530048802485'>⏳</tg-emoji> <b>OTP का इंतज़ार है...</b>\n╰───────────────╯")
        _cn_txt   = "नंबर बदलें"
        _cc_txt   = "देश बदलें"
        _grp_txt  = "OTP ग्रुप"
        _ans_txt  = "✅ नंबर बदला!"
    elif lang == "ur":
        new_msg   = (f"{flag_display4} <b>{country_display_name} Number Assigned:</b>\n"
                     f"╭───────────────╮\n│    <tg-emoji emoji-id='5451732530048802485'>⏳</tg-emoji> <b>OTP کا انتظار ہے...</b>\n╰───────────────╯")
        _cn_txt   = "نمبر تبدیل کریں"
        _cc_txt   = "ملک تبدیل کریں"
        _grp_txt  = "OTP گروپ"
        _ans_txt  = "✅ نمبر تبدیل!"
    elif lang == "es":
        new_msg   = (f"{flag_display4} <b>{country_display_name} Number Assigned:</b>\n"
                     f"╭───────────────╮\n│    <tg-emoji emoji-id='5451732530048802485'>⏳</tg-emoji> <b>Esperando OTP...</b>\n╰───────────────╯")
        _cn_txt   = "Cambiar Número"
        _cc_txt   = "Cambiar País"
        _grp_txt  = "Grupo OTP"
        _ans_txt  = "✅ Número cambiado!"
    else:
        new_msg   = (f"{flag_display4} <b>{country_display_name} Number Assigned:</b>\n"
                     f"╭───────────────╮\n│    <tg-emoji emoji-id='5451732530048802485'>⏳</tg-emoji> <b>Waiting for OTP...</b>\n╰───────────────╯")
        _cn_txt   = "Change Number"
        _cc_txt   = "Change Country"
        _grp_txt  = "OTP Group"
        _ans_txt  = "✅ Numbers changed!"

    # 🆕 الشكل الجديد (Rich) — لو فشل نكمل بالقديم تحت
    if send_numbers_menu(call.message, user_id, country_name2, new_display4, lang):
        bot.answer_callback_query(call.id, _ans_txt)
        return

    new_mu = InlineKeyboardMarkup(row_width=1)

    # أيقونة المنصة للأزرار
    PLATFORM_ICON_IDS = {
        "WhatsApp":  "5138693920284214322",
        "Facebook":  "5323261730283863478",
        "Telegram":  "5136828508613379215",
        "Instagram": "6055534429978238683",
        "Twitter":   "5330337435500951363",
        "TikTok":    "5327982530702359565",
        "Discord":   "5325612636467903082",
        "Gmail":     "5303416490295304868",
    }
    user_platform_cn = user_data.get("platform", "")
    copy_icon_cn = PLATFORM_ICON_IDS.get(user_platform_cn, feid4 if feid4 else "5323261730283863478")

    # أزرار الأرقام القابلة للنسخ - 🔴 محروق / 🟢 سليم
    for n4 in new_display4:
        dn4 = f"+{n4.lstrip('+ ')}"
        burned4 = is_number_burned(n4)
        btn_style4 = "danger" if burned4 else "primary"
        try:
            new_mu.add(InlineKeyboardButton(
                f" {dn4}",
                copy_text=CopyTextButton(text=dn4),
                icon_custom_emoji_id=copy_icon_cn,
                style=btn_style4
            ))
        except:
            new_mu.add(InlineKeyboardButton(f"📋 {dn4}", callback_data=f"pick_num_{n4}"))

    # زر تغيير الرقم وتغيير الدولة في صف
    try:
        new_mu.row(
            InlineKeyboardButton(
                _cn_txt,
                callback_data=f"direct_reroll_{country_name2}",
                icon_custom_emoji_id="6006071074041632583",
                style="danger"
            ),
            InlineKeyboardButton(
                _cc_txt,
                callback_data="back_to_countries",
                icon_custom_emoji_id="5447410659077661506",
                style="success"
            )
        )
    except:
        new_mu.add(InlineKeyboardButton(_cn_txt, callback_data=f"direct_reroll_{country_name2}"))
        new_mu.add(InlineKeyboardButton(_cc_txt, callback_data="back_to_countries"))

    # زر جروب OTP
    try:
        new_mu.add(InlineKeyboardButton(
            _grp_txt,
            url="https://t.me/+amGUHQ2ABNZmYjlk",
            icon_custom_emoji_id="5458603043203327669",
            style="success"
        ))
    except:
        new_mu.add(InlineKeyboardButton(_grp_txt, url="https://t.me/+amGUHQ2ABNZmYjlk"))

    try:
        bot.edit_message_text(new_msg, call.message.chat.id, call.message.message_id, parse_mode="HTML", reply_markup=new_mu)
    except:
        try:
            bot.delete_message(call.message.chat.id, call.message.message_id)
        except: pass
        bot.send_message(call.message.chat.id, new_msg, parse_mode="HTML", reply_markup=new_mu)
    bot.answer_callback_query(call.id, _ans_txt)

@bot.callback_query_handler(func=lambda call: call.data.startswith("select_plt_"))
def select_platform_main_callback(call):
    user_id = call.from_user.id
    platform = call.data.replace("select_plt_", "")
    lang = get_user_language(user_id)
    
    markup = get_countries_for_platform(platform, user_id)
    if not markup:
        bot.answer_callback_query(call.id, "❌ No countries available for this platform!", show_alert=True)
        return
    
    _pl = platform_label_html(platform)
    title = f"<b>{tr(user_id, 'cty_for')}</b> {_pl}"
    if send_rich_menu(call.message.chat.id, f"<tg-emoji emoji-id='5204382305455467942'>🌍</tg-emoji> {title}", markup, call.message):
        return
    bot.edit_message_text(title, call.message.chat.id, call.message.message_id, parse_mode="HTML", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith("stock_go|"))
def stock_go_callback(call):
    """لما المستخدم يضغط GET NUMBER من إعلان Stock → يروح مباشرة لنفس الدولة"""
    user_id = call.from_user.id
    lang = get_user_language(user_id)
    channels = check_subscription(user_id)
    if channels:
        bot.answer_callback_query(call.id, "❌ Subscribe first!", show_alert=True)
        return
    bot.answer_callback_query(call.id)

    cid_short = call.data[len("stock_go|"):]
    full_cid = cid_short
    if cid_short not in COUNTRIES:
        for k in COUNTRIES:
            if k.startswith(cid_short):
                full_cid = k
                break

    country_info = COUNTRIES.get(full_cid)
    if not country_info:
        markup = get_country_buttons_all(user_id)
        txt = get_welcome_text(user_id)
        bot.send_message(call.message.chat.id, txt, parse_mode="HTML", reply_markup=markup)
        return

    platforms_list = country_info.get("platforms", [])
    plt = platforms_list[0] if platforms_list and platforms_list[0] != "General" else None
    if plt:
        USERS.setdefault(str(user_id), {})["platform"] = plt
        save_users()

    _assign_number(call.message, user_id, full_cid, lang)


def _build_all_countries_markup(user_id=None):
    """عرض كل الدول المضافة مباشرة بدون منصات"""
    lang = get_user_language(user_id) if user_id else "ar"
    markup = InlineKeyboardMarkup(row_width=2)
    btns = []
    btn_index = 0
    for cid, info in COUNTRIES.items():
        flag = info.get("flag", "🌍")
        dname = info.get("display_name", cid)
        count = info.get("numbers_count", 0)
        fname = info.get("file", "")
        if count == 0 and fname and os.path.exists(fname):
            try:
                with open(fname, "r", encoding="utf-8") as _f:
                    count = sum(1 for l in _f if l.strip())
            except: pass
        if count == 0 and not fname:
            continue
        flag_eid = extract_tg_emoji_id(flag)
        color = get_country_btn_color(cid)
        if not color:
            color = "success" if btn_index % 2 == 0 else "primary"
        btn_index += 1
        btn_text = f" {dname}" if flag_eid else f"{extract_plain_emoji(flag)} {dname}"
        try:
            kw = {"callback_data": f"select_country_{cid}"}
            if flag_eid: kw["icon_custom_emoji_id"] = flag_eid
            if color in ("success", "primary", "danger"): kw["style"] = color
            btns.append(InlineKeyboardButton(btn_text, **kw))
        except:
            btns.append(InlineKeyboardButton(f"{extract_plain_emoji(flag)} {dname}", callback_data=f"select_country_{cid}"))
    if not btns:
        return None
    for i in range(0, len(btns), 2):
        markup.add(*btns[i:i+2])
    return markup


@bot.callback_query_handler(func=lambda call: call.data == "choose_country")
def choose_country_callback(call):
    user_id = call.from_user.id
    lang = get_user_language(user_id)
    channels = check_subscription(user_id)
    if channels:
        bot.answer_callback_query(call.id, "❌ Subscribe first!", show_alert=True)
        return
    bot.answer_callback_query(call.id)

    # لو المستخدم عنده منصة محفوظة → عرض دول تلك المنصة فقط
    current_platform = USERS.get(str(user_id), {}).get("platform", "")
    if current_platform and current_platform != "General":
        # بناء أزرار الدول الخاصة بالمنصة مباشرة من COUNTRIES (بدون الاعتماد على platforms.json)
        markup = InlineKeyboardMarkup(row_width=2)
        plt_btns = []
        btn_index = 0
        for cid, info in COUNTRIES.items():
            if current_platform not in info.get("platforms", []):
                continue
            flag = info.get("flag", "🌍")
            dname = info.get("display_name", cid)
            count = info.get("numbers_count", 0)
            fname = info.get("file", "")
            if count == 0 and fname and os.path.exists(fname):
                try:
                    with open(fname, "r", encoding="utf-8") as _f:
                        count = sum(1 for l in _f if l.strip())
                except: pass
            if count == 0 and not fname:
                continue
            flag_eid = extract_tg_emoji_id(flag)
            color = get_country_btn_color(cid)
            if not color:
                color = "success" if btn_index % 2 == 0 else "primary"
            btn_index += 1
            btn_text = f" {dname}" if flag_eid else f"{extract_plain_emoji(flag)} {dname}"
            try:
                _cb = f"plt_assign_{current_platform}|{cid}"
                if len(_cb.encode()) > 64:
                    _cb = f"pla|{current_platform[:10]}|{cid[:10]}"
                kw = {"callback_data": _cb}
                if flag_eid: kw["icon_custom_emoji_id"] = flag_eid
                if color in ("success", "primary", "danger"): kw["style"] = color
                plt_btns.append(InlineKeyboardButton(btn_text, **kw))
            except:
                _cb = f"plt_assign_{current_platform}|{cid}"
                if len(_cb.encode()) > 64:
                    _cb = f"pla|{current_platform[:10]}|{cid[:10]}"
                plt_btns.append(InlineKeyboardButton(f"{extract_plain_emoji(flag)} {dname}", callback_data=_cb))

        if plt_btns:
            for i in range(0, len(plt_btns), 2):
                markup.add(*plt_btns[i:i+2])
            back_txt = tr(user_id, "back_srv")
            try:
                markup.add(InlineKeyboardButton(back_txt, callback_data="back_to_countries",
                                                icon_custom_emoji_id="5321334093126842469", **_xc_style("back_services")))
            except:
                markup.add(InlineKeyboardButton(back_txt, callback_data="back_to_countries"))
            txt = f"🌍 <b>{tr(user_id, 'cty_for')} {current_platform}</b>"
            _rt = (f"<tg-emoji emoji-id='5204382305455467942'>🌍</tg-emoji> "
                   f"<b>{tr(user_id, 'cty_for')}</b> {platform_label_html(current_platform)}")
            if send_rich_menu(call.message.chat.id, _rt, markup, call.message):
                return
            try: bot.edit_message_text(txt, call.message.chat.id, call.message.message_id, parse_mode="HTML", reply_markup=markup)
            except: bot.send_message(call.message.chat.id, txt, parse_mode="HTML", reply_markup=markup)
            return

    # لو مفيش منصة محفوظة أو مفيش دول للمنصة → عرض كل الدول
    markup = _build_all_countries_markup(user_id)
    txt = f"🌍 <b>{tr(user_id, 'cty_all')}</b>"
    if markup and send_rich_menu(call.message.chat.id, txt, markup, call.message):
        return
    if markup:
        try: bot.edit_message_text(txt, call.message.chat.id, call.message.message_id, parse_mode="HTML", reply_markup=markup)
        except: bot.send_message(call.message.chat.id, txt, parse_mode="HTML", reply_markup=markup)
    else:
        bot.answer_callback_query(call.id, ml(user_id, "no_countries"), show_alert=True)


@bot.callback_query_handler(func=lambda call: call.data == "main_platforms_menu")
def main_platforms_menu_callback(call):
    """القائمة الرئيسية - تعرض المنصات أولاً، ولو مفيش منصات تعرض الدول مباشرة"""
    user_id = call.from_user.id
    lang = get_user_language(user_id)
    channels = check_subscription(user_id)
    if channels:
        bot.answer_callback_query(call.id, "❌ Subscribe first!", show_alert=True)
        return
    bot.answer_callback_query(call.id)

    # عرض المنصات (أو الدول لو مفيش منصات)
    if not send_platform_menu(call.message.chat.id, user_id, call.message):
        bot.answer_callback_query(call.id, ml(user_id, "no_countries"), show_alert=True)


@bot.callback_query_handler(func=lambda call: call.data.startswith("platform_"))
def select_platform_callback(call):
    user_id = call.from_user.id

    bot.answer_callback_query(call.id)

    channels = check_subscription(user_id)

    if channels:
        bot.answer_callback_query(call.id, ml(user_id, "subscribe_first"), show_alert=True)
        return

    parts = call.data.split("_", 2)
    if len(parts) < 3:
        bot.answer_callback_query(call.id, "❌ Invalid selection!", show_alert=True)
        return
    
    country_name = parts[1]
    platform = parts[2]
    
    if country_name not in COUNTRIES:
        matched_cid = None
        for cid in COUNTRIES:
            if cid[:8] == country_name or cid == country_name:
                matched_cid = cid
                break
        if matched_cid:
            country_name = matched_cid
        else:
            bot.answer_callback_query(call.id, ml(user_id, "country_not_found"), show_alert=True)
            return
    
    country_info = COUNTRIES[country_name]
    selected_number = get_random_number(country_name)
    
    if not selected_number:
        bot.answer_callback_query(call.id, ml(user_id, "no_numbers"), show_alert=True)
        return
    
    USERS[str(user_id)] = {
        "selected_number": selected_number,
        "selected_country": country_name,
        "country": country_name,
        "platform": platform,
        "joined": str(datetime.now()),
        "activations": USERS.get(str(user_id), {}).get("activations", 0),
        "language": USERS.get(str(user_id), {}).get("language", "ar")
    }
    save_users()
    
    country_flag = country_info.get("flag", "🌍")
    display_number = f'+{selected_number.lstrip("+")}'
    user_lang = get_user_language(user_id)
    localized_country_name, _, _ = detect_country_from_number(country_info.get("code", ""), user_id)
    
    if user_lang == "ar":
        msg_text = (
            f"<tg-emoji emoji-id='5972010570340112281'>😀</tg-emoji> <b>تم اختيار الرقم بنجاح!</b>\n\n"
            f"<tg-emoji emoji-id='5224450179368767019'>🌎</tg-emoji> <b>الدولة:</b> {country_flag} {localized_country_name}\n"
            f"<tg-emoji emoji-id='5782668844061430712'>🗣</tg-emoji> <b>المنصة:</b> {platform_label_html(platform)}\n"
            f"<tg-emoji emoji-id='5453965363286925977'>📞</tg-emoji> <b>الرقم:</b> <code>{display_number}</code>\n\n"
            f"<tg-emoji emoji-id='5458603043203327669'>😀</tg-emoji> <b>ستستلم الرسائل تلقائياً عند وصولها</b>"
        )
    else:
        msg_text = (
            f"<tg-emoji emoji-id='5972010570340112281'>😀</tg-emoji> <b>Number selected successfully!</b>\n\n"
            f"<tg-emoji emoji-id='5224450179368767019'>🌎</tg-emoji> <b>Country:</b> {country_flag} {localized_country_name}\n"
            f"<tg-emoji emoji-id='5782668844061430712'>🗣</tg-emoji> <b>Platform:</b> {platform_label_html(platform)}\n"
            f"<tg-emoji emoji-id='5453965363286925977'>📞</tg-emoji> <b>Number:</b> <code>{display_number}</code>\n\n"
            f"<tg-emoji emoji-id='5458603043203327669'>😀</tg-emoji> <b>You will receive messages automatically when they arrive</b>"
        )
    
    bot.edit_message_text(
        msg_text,
        call.message.chat.id,
        call.message.message_id,
        parse_mode="HTML",
        reply_markup=create_message_buttons(user_id)
    )


def process_country_code_logic(msg, user_id, country_code, state):
    
    country_code = str(country_code).replace('+', '').strip()
    
   
    import phonenumbers
    from phonenumbers import COUNTRY_CODE_TO_REGION_CODE
    
    
    potential_code = ""
    for i in range(min(len(country_code), 4), 0, -1):
        prefix = country_code[:i]
        if int(prefix) in COUNTRY_CODE_TO_REGION_CODE:
            potential_code = prefix
            break
            
    if potential_code:
        country_code = potential_code

    if not country_code.isdigit():
        bot.reply_to(msg, "❌ رمز الدولة يجب أن يحتوي على أرقام فقط!")
        return

    temp_file = state.get("temp_file")
    if not temp_file or not os.path.exists(temp_file):
        bot.reply_to(msg, "❌ لم يتم العثور على الملف! يرجى البدء من جديد.")
        if user_id in user_states: del user_states[user_id]
        return

    try:
        with open(temp_file, "r", encoding="utf-8", errors="ignore") as f:
            lines = f.readlines()
    except Exception as e:
        bot.reply_to(msg, f"❌ خطأ في قراءة الملف: {e}")
        return

    cleaned_numbers = []
    total_lines = 0
    rejected_lines = 0

    for line in lines:
        line = line.strip()
        if not line:
            continue
        total_lines += 1
        first_part = line.split()[0] if line.split() else line
        digits_only = ''.join(c for c in first_part if c.isdigit())

        if digits_only.startswith(country_code) and len(digits_only) >= 8:
            cleaned_numbers.append(digits_only)
        else:
            rejected_lines += 1

    num_cleaned = len(cleaned_numbers)

    if num_cleaned == 0:
        bot.reply_to(
            msg,
            f"❌ <b>لم يتم العثور على أي أرقام تبدأ برمز الدولة {country_code}!</b>\n\n"
            f"📊 إجمالي الأسطر المعالجة: {total_lines}\n"
            f"❌ أرقام مرفوضة: {rejected_lines}\n\n"
            f"<i>تأكد من جودة الملف</i>",
            parse_mode="HTML"
        )
        if os.path.exists(temp_file):
            os.remove(temp_file)
        if user_id in user_states: del user_states[user_id]
        return

    cleanup_old_numbers_files(country_code)
    
    cleaned_filename = f"numbers_{country_code}_{uuid.uuid4().hex[:8]}.txt"
    with open(cleaned_filename, "w", encoding="utf-8") as f:
        for num in cleaned_numbers:
            f.write(num + "\n")

    if os.path.exists(temp_file):
        os.remove(temp_file)

    user_states[user_id] = {
        "action": "na_add_country_name",
        "numbers_file": cleaned_filename,
        "country_code": country_code,
        "num_cleaned": num_cleaned,
        "total_lines": total_lines,
        "rejected_lines": rejected_lines
    }

    bot.reply_to(
        msg,
        f"✅ <b>File processed successfully!</b>\n\n"
        f"📊 Total lines: <b>{total_lines}</b>\n"
        f"✅ Accepted numbers: <b>{num_cleaned}</b>\n"
        f"🔢 Detected country code: <b>+{country_code}</b>\n\n"
        f"🔍 <b>Detecting country automatically...</b>",
        parse_mode="HTML"
    )

   
    country_name, flag, region_code = detect_country_from_number(country_code, user_id)
    
    
    lang = get_user_language(user_id)
    if lang == "ar":
       
        country_name_ar = geocoder.description_for_number(phonenumbers.parse("+" + country_code + "0000000"), "ar")
        if country_name_ar:
            country_name = country_name_ar

    # يسأل عن الاسم الذي سيظهر به الزر
    user_states[user_id] = {
        "action": "na_add_country_display_name",
        "numbers_file": cleaned_filename,
        "country_code": country_code,
        "country_name": country_name,  # الاسم التلقائي
        "num_cleaned": num_cleaned,
        "original_file_name": state.get("original_file_name", ""),
    }
    
    markup = InlineKeyboardMarkup(row_width=1)
    markup.add(InlineKeyboardButton(f"✅ Use auto-detected name: {country_name}", callback_data="na_use_auto_name"))
    markup.add(InlineKeyboardButton("❌ إلغاء", callback_data="admin"))
    
    bot.send_message(
        msg.chat.id,
        f"✅ <b>تم معالجة الأرقام بنجاح!</b>\n\n"
        f"🌍 الدولة المكتشفة: <b>{flag} {country_name} (+{country_code})</b>\n"
        f"📊 عدد الأرقام: <b>{num_cleaned}</b>\n\n"
        "📝 <b>Send the name to show on the button:</b>\n"
        "<i>Example: Egypt | Egypt WS | Pakistan 2</i>\n"
        "<i>Optional: add count like Egypt [5000]</i>",
        parse_mode="HTML",
        reply_markup=markup
    )
    return


# ═══════════════════════════════════════════════════
# دالة مساعدة لعرض الدول المتاحة
# ═══════════════════════════════════════════════════


@bot.callback_query_handler(func=lambda call: call.data.startswith("avail_country_"))
def avail_country_cb(call):
    bot.answer_callback_query(call.id)


def _send_refer_and_earn(chat_id, user_id):
    """Refer & Earn button - new design"""
    if str(user_id) not in USERS:
        USERS[str(user_id)] = {"selected_country": None, "selected_number": None,
                               "language": "en", "activations": 0,
                               "join_date": datetime.now().strftime("%Y-%m-%d")}
        save_users()
    REFERRALS_data = load_referrals()
    ref_data = REFERRALS_data.get(str(user_id), {})
    settings = load_referral_settings()
    per_ref = settings.get("referral_bonus", 0.005)
    friends = len(ref_data.get("referrals", []))
    earned  = ref_data.get("total_earned", 0.0)
    balance = ref_data.get("balance", 0.0)
    lang = get_user_language(user_id)
    try:
        bot_info = bot.get_me()
        bot_username = bot_info.username
    except:
        bot_username = 'ELFAR_3ON_SMS_BOT'
    ref_link = f"https://t.me/{bot_username}?start=ref_{user_id}"
    share_url = f"https://t.me/share/url?url={ref_link}&text=Join%20and%20earn!"
    if lang == "ar":
        txt = (
            f"<tg-emoji emoji-id='5372926953978341366'>👥</tg-emoji> <b>الإحالة والربح</b>\n\n"
            f"<tg-emoji emoji-id='4958689671950369798'>🔗</tg-emoji> <b>رابط الإحالة الخاص بك:</b>\n"
            f"<code>{ref_link}</code>\n\n"
            f"<tg-emoji emoji-id='5373001317042101552'>📈</tg-emoji> <b>إجمالي الإحالات:</b> <code>{friends}</code>\n"
            f"<tg-emoji emoji-id='5393087483221123948'>💵</tg-emoji> <b>أرباح الإحالات:</b> <code>{earned:.3f}$</code>\n"
            f"<tg-emoji emoji-id='5298954496016138169'>➕</tg-emoji> <b>لكل إحالة:</b> <code>{per_ref:.3f}$</code>\n\n"
            f"<tg-emoji emoji-id='4967518033061872209'>💳</tg-emoji> <b>رصيدك الحالي:</b> <code>{balance:.3f}$</code>"
        )
        share_btn_txt = " مشاركة الرابط"
    else:
        txt = (
            f"<tg-emoji emoji-id='5372926953978341366'>👥</tg-emoji> <b>Refer &amp; Earn</b>\n\n"
            f"<tg-emoji emoji-id='4958689671950369798'>🔗</tg-emoji> <b>Your referral link:</b>\n"
            f"<code>{ref_link}</code>\n\n"
            f"<tg-emoji emoji-id='5373001317042101552'>📈</tg-emoji> <b>Total referrals:</b> <code>{friends}</code>\n"
            f"<tg-emoji emoji-id='5393087483221123948'>💵</tg-emoji> <b>Referral earnings:</b> <code>{earned:.3f}$</code>\n"
            f"<tg-emoji emoji-id='5298954496016138169'>➕</tg-emoji> <b>Per referral:</b> <code>{per_ref:.3f}$</code>\n\n"
            f"<tg-emoji emoji-id='4967518033061872209'>💳</tg-emoji> <b>Your current balance:</b> <code>{balance:.3f}$</code>"
        )
        share_btn_txt = " Share Link"
    markup = InlineKeyboardMarkup(row_width=1)
    try:
        markup.add(InlineKeyboardButton(share_btn_txt, url=share_url, icon_custom_emoji_id="5372926953978341366"))
    except:
        markup.add(InlineKeyboardButton("👥 " + share_btn_txt.strip(), url=share_url))
    bot.send_message(chat_id, txt, parse_mode="HTML", reply_markup=markup)


def _send_withdraw_new(chat_id, user_id):
    return _withdraw_menu_send(chat_id, user_id)
    """Withdraw button"""
    REFERRALS_data = load_referrals()
    ref_data = REFERRALS_data.get(str(user_id), {})
    settings = load_referral_settings()
    balance = ref_data.get("balance", 0.0)
    min_w = settings.get("min_withdrawal", 0.5)
    lang = get_user_language(user_id)
    if lang == "ar":
        txt = f"❌ الحد الأدنى للسحب: <code>${min_w:.2f}</code>"
    else:
        txt = f"❌ Min withdrawal: <code>${min_w:.2f}</code>"
    if balance >= min_w:
        markup = InlineKeyboardMarkup(row_width=1)
        try:
            markup.add(InlineKeyboardButton(" Request Withdrawal", callback_data="withdraw_balance", icon_custom_emoji_id="5472030678633684592", style="success"))
        except:
            markup.add(InlineKeyboardButton("💵 Request Withdrawal", callback_data="withdraw_balance"))
        bot.send_message(chat_id, txt, parse_mode="HTML", reply_markup=markup)
    else:
        bot.send_message(chat_id, txt, parse_mode="HTML")


def _send_balance_and_stat(chat_id, user_id):
    """Balance and Stat button - bilingual"""
    REFERRALS_data = load_referrals()
    ref_data = REFERRALS_data.get(str(user_id), {})
    settings = load_referral_settings()
    friends = len(ref_data.get("referrals", []))
    active  = ref_data.get("active_referrals", 0)
    pending = max(friends - active, 0)
    earned  = ref_data.get("total_earned", 0.0)
    activation_earnings = ref_data.get("activation_earnings", 0.0)
    per_ref = settings.get("referral_bonus", 0.005)
    lang = get_user_language(user_id)
    if lang == "ar":
        txt = (
            f"<tg-emoji emoji-id='5188540541922480562'>❓</tg-emoji> <b>الرصيد والإحصاء:</b>\n"
            f"▸ الإحالات: {friends}\n"
            f"▸ الإحالات المدفوعة: {active}\n"
            f"▸ الربح من تفعيل الأرقام: ${activation_earnings:.4f}\n"
            f"▸ إجمالي الأرباح: ${earned:.2f}\n"
            f"━━━ <tg-emoji emoji-id='5334882760735598374'>📝</tg-emoji> قواعد نظام الرصيد ━━━\n"
            f"▸ شارك رابط الإحالة الخاص بك\n"
            f"▸ يجب أن ينضم المستخدمون عبر رابطك\n"
            f"▸ تحصل على ${per_ref:.3f} فور انضمام كل مستخدم عبر رابطك\n"
            f"▸ تُضاف المكافآت تلقائياً"
        )
    else:
        txt = (
            f"<tg-emoji emoji-id='5188540541922480562'>❓</tg-emoji> <b>Balance and Stat:</b>\n"
            f"▸ Referrals: {friends}\n"
            f"▸ Paid Referrals: {active}\n"
            f"▸ Number activation profit: ${activation_earnings:.4f}\n"
            f"▸ Earned Total: ${earned:.2f}\n"
            f"━━━ <tg-emoji emoji-id='5334882760735598374'>📝</tg-emoji> System Rules balance ━━━\n"
            f"▸ Share your referral link\n"
            f"▸ Users must join via your link\n"
            f"▸ You receive ${per_ref:.3f} instantly when each user joins via your link\n"
            f"▸ Rewards added automatically"
        )
    bot.send_message(chat_id, txt, parse_mode="HTML")


def _send_help_msg(chat_id, user_id):
    """Help button"""
    lang = get_user_language(user_id)
    settings = load_referral_settings()
    min_w = settings.get("min_withdrawal", 0.5)
    per_ref = settings.get("referral_bonus", 0.005)
    if lang == "ar":
        txt = (
            "<tg-emoji emoji-id='5188540541922480562'>❓</tg-emoji> <b>مركز المساعدة</b>\n\n"
            "━━━  <tg-emoji emoji-id='5411604122321302582'>📞</tg-emoji> احصل على رقم ━━━\n"
            "• اضغط <b>احصل على رقم</b>\n"
            "• اختر الدولة والمنصة\n"
            "• انتظر كود التحقق تلقائياً\n\n"
            "━━━ <tg-emoji emoji-id='5255981634527704754'>💵</tg-emoji> نظام الربح ━━━\n"
            "• ادعُ أصدقاءك عبر رابط الإحالة\n"
            f"• عند دخولهم من رابطك تربح ${per_ref:.3f} فوراً\n\n"
            "━━━ <tg-emoji emoji-id='6086980694460861135'>💸</tg-emoji> السحب ━━━\n"
            f"• الحد الأدنى: ${min_w:.2f}\n"
            "• اضغط <b>سحب الرصيد</b> لطلب السحب\n\n"
            "━━━ <tg-emoji emoji-id='6188045471118790922'>🌍</tg-emoji> تغيير اللغة ━━━\n"
            "• استخدم أمر /lang\n\n"
            "━━━ <tg-emoji emoji-id='5431577498364158238'>📊</tg-emoji> الإحصاءات ━━━\n"
            "• اضغط <b>الرصيد والإحصاء</b> لعرض التقارير\n\n"
            f"<tg-emoji emoji-id='5210851750268903236'>📞</tg-emoji> للدعم راسل: @{SUPPORT_USERNAME}"
        )
    else:
        txt = (
            "<tg-emoji emoji-id='5188540541922480562'>❓</tg-emoji> <b>Help Center</b>\n\n"
            "━━━  <tg-emoji emoji-id='5411604122321302582'>📞</tg-emoji> Get a Number ━━━\n"
            "• Tap <b>Get Number</b>\n"
            "• Choose country &amp; platform\n"
            "• Wait for OTP code automatically\n\n"
            "━━━ <tg-emoji emoji-id='5255981634527704754'>💵</tg-emoji> Earning System ━━━\n"
            "• Invite friends via your referral link\n"
            f"• You earn ${per_ref:.3f} instantly when each user joins via your referral link\n\n"
            "━━━ <tg-emoji emoji-id='6086980694460861135'>💸</tg-emoji> Withdrawal ━━━\n"
            f"• Minimum: ${min_w:.2f}\n"
            "• Tap <b>Withdraw</b> to request\n\n"
            "━━━ <tg-emoji emoji-id='6188045471118790922'>🌍</tg-emoji> Change Language ━━━\n"
            "• Use /lang command\n\n"
            "━━━ <tg-emoji emoji-id='5431577498364158238'>📊</tg-emoji> Stats ━━━\n"
            "• Tap <b>Balance and Stat</b> for reports\n\n"
            f"<tg-emoji emoji-id='5210851750268903236'>📞</tg-emoji> For support, contact: @{SUPPORT_USERNAME}"
        )
    bot.send_message(chat_id, txt, parse_mode="HTML", reply_markup=_support_markup())


# ═══════════════════════════════════════════════════
# /refer command
# ═══════════════════════════════════════════════════


@bot.callback_query_handler(func=lambda call: call.data.startswith("send_prefix_"))
def send_prefix_callback(call):
    user_id = call.from_user.id
    bot_uid = get_user_bot_id(user_id)
    bot.answer_callback_query(
        call.id,
        f"Prefix ID:\n{bot_uid}",
        show_alert=True
    )

@bot.callback_query_handler(func=lambda call: call.data.startswith("withdraw_req_"))
def withdraw_req_callback(call):
    requester_id = call.from_user.id
    try:
        requested_user_id = int(call.data.replace("withdraw_req_", "", 1))
    except (TypeError, ValueError):
        bot.answer_callback_query(call.id, "❌ طلب السحب غير صالح.", show_alert=True)
        return
    if requested_user_id != requester_id:
        bot.answer_callback_query(call.id, "❌ لا يمكنك طلب سحب من حساب مستخدم آخر.", show_alert=True)
        return
    bot.answer_callback_query(call.id)
    # Use the existing wallet form so requests are saved for the admin panel.
    withdraw_balance_callback(call)

# ═══════════════════════════════════════════════════
# /withdraw command
# ═══════════════════════════════════════════════════

# /support command removed from sidebar - button in keyboard triggers _send_support_msg directly


# ═══════════════════════════════════════════════════
# pick_num callback
# ═══════════════════════════════════════════════════
@bot.callback_query_handler(func=lambda call: call.data.startswith("pick_num_"))
def pick_num_callback(call):
    user_id = call.from_user.id
    num = call.data.replace("pick_num_", "")
    if str(user_id) not in USERS:
        bot.answer_callback_query(call.id, "❌ No session!", show_alert=True)
        return
    USERS[str(user_id)]["selected_number"] = num
    USERS[str(user_id)]["last_seen"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    save_users()
    dn = f"+{num.lstrip('+ ')}"
    bot.answer_callback_query(call.id, f"✅ Selected: {dn}", show_alert=False)
    display_numbers = USERS[str(user_id)].get("display_numbers", [num])
    cid = USERS[str(user_id)].get("selected_country", "")
    info = COUNTRIES.get(cid, {})
    flag = info.get("flag", "🌍")
    flag_eid_a = extract_tg_emoji_id(flag)
    plain_flag_a = extract_plain_emoji(flag)
    flag_display_a = f"<tg-emoji emoji-id='{flag_eid_a}'>{plain_flag_a}</tg-emoji>" if flag_eid_a else plain_flag_a
    loc = info.get("display_name", cid)
    lang_ns = get_user_language(user_id)
    if lang_ns == "ar":
        txt = f"{flag_display_a} <b>{loc} — تم اختيار الرقم!</b>\n\n⏳ <b>في انتظار كود التحقق..</b>\n<i>اضغط على أي رقم لنسخه</i>"
    elif lang_ns == "ru":
        txt = f"{flag_display_a} <b>{loc} — Номер выбран!</b>\n\n⏳ <b>Ожидание OTP..</b>\n<i>Нажмите на любой номер, чтобы скопировать</i>"
    elif lang_ns == "bn":
        txt = f"{flag_display_a} <b>{loc} — নম্বর নির্বাচিত!</b>\n\n⏳ <b>OTP-এর জন্য অপেক্ষা করছি..</b>\n<i>কপি করতে যেকোনো নম্বর ট্যাপ করুন</i>"
    else:
        txt = f"{flag_display_a} <b>{loc} — Number Selected!</b>\n\n⏳ <b>Waiting For OTP..</b>\n<i>Tap any number to copy / select</i>"
    mu = InlineKeyboardMarkup(row_width=1)
    for n in display_numbers:
        dn2 = f"+{n.lstrip('+').lstrip()}"
        try:
            mu.add(InlineKeyboardButton(
                text=f" {dn2}",
                copy_text=CopyTextButton(text=dn2),
                icon_custom_emoji_id=flag_eid_a if flag_eid_a else "5406809207947142040"
            ))
        except:
            mu.add(InlineKeyboardButton(f"{plain_flag_a} {dn2}", callback_data=f"pick_num_{n}"))

    # تغيير الرقم — أحمر
    _cn_txt2 = "تغيير الرقم 🔄" if lang_ns == "ar" else "Change Number 🔄"
    try:
        mu.add(InlineKeyboardButton(
            text=_cn_txt2,
            callback_data=f"direct_reroll_{cid}",
            icon_custom_emoji_id="5258420634785947640",
            style="danger"
        ))
    except:
        mu.add(InlineKeyboardButton(_cn_txt2, callback_data=f"direct_reroll_{cid}"))

    # تغيير الدولة — أزرق
    _cc_txt2 = "تغيير الدولة 🌍" if lang_ns == "ar" else "Change Country 🌍"
    try:
        mu.add(InlineKeyboardButton(
            text=_cc_txt2,
            callback_data="back_to_countries",
            icon_custom_emoji_id="5447410659077661506",
            style="primary"
        ))
    except:
        mu.add(InlineKeyboardButton(_cc_txt2, callback_data="back_to_countries"))

    # جروب البوت — أخضر
    _grp_txt2 = "جروب البوت 👥" if lang_ns == "ar" else "OTP Group 👥"
    try:
        mu.add(InlineKeyboardButton(
            text=_grp_txt2,
            url="https://t.me/+amGUHQ2ABNZmYjlk",
            icon_custom_emoji_id="5458603043203327669",
            style="success"
        ))
    except:
        mu.add(InlineKeyboardButton(_grp_txt2, url="https://t.me/+amGUHQ2ABNZmYjlk"))

    # القائمة الرئيسية — شفاف
    _mm_txt2 = "🔙 القائمة الرئيسية" if lang_ns == "ar" else "🔙 Main Menu"
    try:
        mu.add(InlineKeyboardButton(
            text=_mm_txt2,
            callback_data="back_to_main_user",
            icon_custom_emoji_id="5213358684024877471"
        ))
    except:
        mu.add(InlineKeyboardButton(_mm_txt2, callback_data="back_to_main_user"))
    try:
        bot.edit_message_text(txt, call.message.chat.id, call.message.message_id, parse_mode="HTML", reply_markup=mu)
    except:
        pass


# ═══════════════════════════════════════════════════
# ReplyKeyboard text button handlers
# ═══════════════════════════════════════════════════
# ═══════════════════════════════════════════════════════════════════════
#  ⌨️ أزرار الكيبورد القديم: اللي لسه عنده الكيبورد القديم ويدوس زرار منه
#   → البوت يبعتله الكيبورد الجديد (8 أزرار) وينفذ الطلب على طول
#   (مطابقة كاملة للاسم بس، ومش وهو بيكتب حاجة للبوت)
# ═══════════════════════════════════════════════════════════════════════
LEGACY_KB_LABELS = {
    # احصل على رقم
    "Get Number": "get", "Get Numbers": "get", "Take Number": "get", "Take a number": "get",
    "Get a number": "get", "الحصول على رقم": "get", "احصل على أرقام": "get",
    "Countries": "get", "Available Country": "get", "الدول المتاحة": "get",
    # الإحالة
    "Refer and earn": "refer", "Refer & Earn": "refer", "Referral": "refer", "شارك واربح": "refer",
    "রেফার করে আয়": "refer", "ریفر کریں اور کمائیں": "refer",
    # السحب
    "Withdraw": "withdraw", "سحب الرصيد": "withdraw", "টাকা তুলুন": "withdraw", "رقم نکالیں": "withdraw",
    # الرصيد
    "Balance and Stat": "balance", "الرصيد والإحصاء": "balance", "Balance": "balance", "الرصيد": "balance",
    "My Balance": "balance", "Wallet": "balance", "المحفظة": "balance", "My Account": "balance",
    "حسابي": "balance", "Statistics": "balance", "الإحصائيات": "balance", "Status": "balance",
    "My Rewards": "balance", "ব্যালেন্স ও পরিসংখ্যান": "balance", "بیلنس اور اعداد و شمار": "balance",
    "ওয়ালেট": "balance", "والیٹ": "balance", "আমার অ্যাকাউন্ট": "balance", "میرا اکاؤنٹ": "balance",
    # حركة المرور
    "Live Traffic": "live", "লাইভ ট্রাফিক": "live", "لائیو ٹریفک": "live",
    # المساعدة والدعم
    "Help": "help", "مساعدة": "help", "Help Support": "help", "المساعدة والدعم": "help",
    "সাহায্য": "help", "مدد": "help", "Support": "support",
    # 2FA والبادئة
    "Get 2FA": "twofa", "احصل على 2FA": "twofa",
    "Prefix": "prefix", "بحث بالبادئة": "prefix", "প্রিফিক্স": "prefix", "پری فکس": "prefix",
}

@bot.message_handler(func=lambda m: m.chat.type == "private" and m.text
                     and m.text.strip() in LEGACY_KB_LABELS and m.from_user.id not in user_states)
def legacy_keyboard_handler(msg):
    try:   # ابعت الكيبورد الجديد
        bot.send_message(msg.chat.id, "⌨️", reply_markup=get_main_reply_keyboard(msg.from_user.id))
    except Exception:
        pass
    _kb_action_router(msg, LEGACY_KB_LABELS.get(msg.text.strip()))


# ═══════ Admin Reply Keyboard Handler ═══════

@bot.message_handler(func=lambda msg: msg.chat.type == "private" and msg.text and msg.text.strip() == "🦅 Admin Panel 🦅")
def admin_panel_reply_btn(msg):
    user_id = msg.from_user.id
    if not is_admin(user_id):
        return
    bot.send_message(
        msg.chat.id,
        "🎛 <b>لوحة الإدارة</b>\n\nاختر الإجراء المطلوب:",
        parse_mode="HTML",
        reply_markup=get_admin_menu()
    )

@bot.message_handler(func=lambda msg: msg.chat.type == "private" and msg.text and msg.text.strip() == "🏠 العودة للقائمة الرئيسية")
def admin_back_to_main_btn(msg):
    user_id = msg.from_user.id
    if not is_admin(user_id):
        return
    lang = get_user_language(user_id)
    user_obj = msg.from_user
    welcome_msg = get_mody_welcome_msg(user_obj, get_lang4(user_id))
    bot.send_message(msg.chat.id, welcome_msg, parse_mode="HTML", reply_markup=get_main_reply_keyboard(user_id))

@bot.message_handler(func=lambda msg: msg.chat.type == "private" and msg.text and msg.text.strip() in [
    "⚙️ إعدادات المواقع", "👥 إدارة الحسابات", "➕ إضافة دولة", "➖ حذف دولة",
    "📋 قائمة الدول", "📢 إضافة قناة", "🗑 حذف قناة", "📊 قائمة القنوات",
    "📱 إدارة الجروبات", "🖼 صور الاشتراك", "✏️ تعديل رسالة الاشتراك", "🔘 اسم زر الاشتراك",
    "📈 الإحصائيات", "📣 إذاعة", "🔧 إضافة مشرف", "🗑 حذف مشرف",
    "🚫 حظر مستخدم", "✅ إلغاء حظر", "📝 رسائل الترحيب", "🔗 روابط الأزرار",
    "🔘 أزرار OTP", "📱 إضافة منصة", "🗑 حذف منصة", "⚙️ إعدادات المنصات",
    "🎨 ألوان الدول", "📐 أماكن الأزرار", "🔙 شكل زر الرجوع", "🎨 ألوان الكيبورد",
    "📥 إنشاء نسخة احتياطية", "📤 استعادة نسخة احتياطية", "⏱ وقت حذف الكود", "💰 إعدادات الإحالة", "🆕 شكل رسالة الجروب", "🎨 تلوين رسالة الجروب",
])
def admin_reply_keyboard_router(msg):
    user_id = msg.from_user.id
    if not is_admin(user_id):
        return
    text = msg.text.strip()
    chat_id = msg.chat.id

    # map زر → callback_data
    _route = {
        "⚙️ إعدادات المواقع":        "admin_sites_menu",
        "👥 إدارة الحسابات":         "admin_accounts_menu",
        "➕ إضافة دولة":              "admin_add_country",
        "➖ حذف دولة":                "admin_remove_country",
        "📋 قائمة الدول":             "admin_list_countries",
        "📢 إضافة قناة":              "admin_add_channel",
        "🗑 حذف قناة":                "admin_remove_channel",
        "📊 قائمة القنوات":           "admin_list_channels",
        "📱 إدارة الجروبات":          "admin_groups_menu",
        "🖼 صور الاشتراك":            "admin_set_sub_image",
        "✏️ تعديل رسالة الاشتراك":   "admin_edit_sub_msg",
        "🔘 اسم زر الاشتراك":         "admin_edit_sub_btn",
        "📈 الإحصائيات":              "admin_statistics",
        "📣 إذاعة":                   "admin_broadcast_menu",
        "🔧 إضافة مشرف":              "admin_add_admin",
        "🗑 حذف مشرف":               "admin_remove_admin",
        "🚫 حظر مستخدم":              "admin_ban_user",
        "✅ إلغاء حظر":               "admin_unban_user",
        "📝 رسائل الترحيب":           "admin_welcome_messages",
        "🔗 روابط الأزرار":           "admin_button_links",
        "🔘 أزرار OTP":               "admin_otp_buttons",
        "📱 إضافة منصة":              "admin_add_platform",
        "🗑 حذف منصة":               "admin_del_platform",
        "⚙️ إعدادات المنصات":        "admin_platform_settings",
        "🎨 ألوان الدول":             "admin_country_colors",
        "📐 أماكن الأزرار":           "admin_btn_layout",
        "🔙 شكل زر الرجوع":           "admin_back_btn_settings",
        "🎨 ألوان الكيبورد":          "admin_keyboard_colors",
        "📥 إنشاء نسخة احتياطية":    "admin_create_backup",
        "📤 استعادة نسخة احتياطية":  "admin_restore_backup",
        "⏱ وقت حذف الكود":           "admin_group_delete_delay",
        "💰 إعدادات الإحالة":         "admin_referral_settings",
        "🆕 شكل رسالة الجروب":        "admin_group_style",
        "🎨 تلوين رسالة الجروب":      "admin_group_colors",
    }
    cb = _route.get(text)
    if not cb:
        return

    # نرسل رسالة placeholder ثم نحاكي callback
    sent = bot.send_message(chat_id, "⏳")
    try:
        bot.delete_message(chat_id, sent.message_id)
    except:
        pass

    # نبعت inline message وننفذ الأمر عليها
    placeholder = bot.send_message(chat_id, "🦅 <b>Admin Panel</b>", parse_mode="HTML")

    class FakeCall:
        class FakeMsg:
            def __init__(self, cid, mid):
                self.chat = type("C", (), {"id": cid})()
                self.message_id = mid
        class FakeUser:
            def __init__(self, uid):
                self.id = uid
        def __init__(self, uid, cid, mid, data):
            self.from_user = self.FakeUser(uid)
            self.message   = self.FakeMsg(cid, mid)
            self.data      = data
            self.id        = "fake"

    fake = FakeCall(user_id, chat_id, placeholder.message_id, cb)

    # استدعاء الـ handlers المناسبة مباشرة
    _admin_cb_dispatch(fake, cb)


def _admin_cb_dispatch(fake, cb):
    """توجيه الـ fake callback للـ handler الصحيح"""
    import telebot
    try:
        for handler in bot.callback_query_handlers:
            func = handler.get("filters", {}).get("func")
            if func:
                try:
                    if func(fake):
                        handler["function"](fake)
                        return
                except:
                    continue
    except Exception as e:
        try:
            bot.send_message(fake.message.chat.id, f"❌ Error: {e}")
        except:
            pass


def _add_globe_reaction(chat_id, message_id):
    """إضافة تفاعل الكوكب 🌍 على رسالة اختيار اللغة"""
    try:
        import requests as _req
        _req.post(
            f"https://api.telegram.org/bot{BOT_TOKEN}/setMessageReaction",
            json={
                "chat_id": chat_id,
                "message_id": message_id,
                "reaction": [{"type": "custom_emoji", "custom_emoji_id": "5447410659077661506"}],
                "is_big": False
            }
        )
    except:
        pass

def _send_language_selector(chat_id, user_id):
    """عرض اختيار اللغة - عربي / إنجليزي / بنغالي / أردو"""
    send_language_picker(chat_id)


SUPPORT_USERNAME = "f_o_u3"   # 👨‍💻 يوزر الدعم (من غير @)

def _support_markup():
    mk = InlineKeyboardMarkup()
    try:
        mk.add(InlineKeyboardButton("Contact Support", url=f"https://t.me/{SUPPORT_USERNAME}",
                                    icon_custom_emoji_id="5287598387737147554", style="success"))
    except Exception:
        mk.add(InlineKeyboardButton("👨‍💻 Contact Support", url=f"https://t.me/{SUPPORT_USERNAME}"))
    return mk

def _send_support_msg(chat_id):
    text = (
        "═══《 <tg-emoji emoji-id='5287598387737147554'>👨‍💻</tg-emoji> SUPPORT CENTER 》═══\n\n"
        "<tg-emoji emoji-id='4981190601887188725'>🔴</tg-emoji><b> Need help? We're here for you</b>\n\n"
        f"<tg-emoji emoji-id='4981190601887188725'>🔴</tg-emoji> <b>Contact:</b> @{SUPPORT_USERNAME}\n\n"
        "<tg-emoji emoji-id='4981190601887188725'>🔴</tg-emoji> <b>For any issues or questions, feel free to reach out anytime </b>"
        "<b><tg-emoji emoji-id='5443038326535759644'>💬</tg-emoji></b>"
    )
    try:
        bot.send_message(chat_id, text, parse_mode="HTML", reply_markup=_support_markup())
    except Exception:
        bot.send_message(chat_id, _strip_custom_emoji(text), parse_mode="HTML", reply_markup=_support_markup())


def _build_live_traffic_text(user_id=None):
    """بناء نص Live Traffic بالعربي أو الانجليزي حسب لغة المستخدم"""
    lang = get_user_language(user_id) if user_id else "en"
    total, results_pct, country_pcts, top_country, top_platform = get_live_traffic_stats(minutes=60)

    now_str = datetime.now().strftime("%H:%M:%S")
    num_emojis = [
        "<tg-emoji emoji-id='6010326763861710490'>1️⃣</tg-emoji>",
        "<tg-emoji emoji-id='6010474107009766823'>2️⃣</tg-emoji>",
        "<tg-emoji emoji-id='6010323074484803109'>3️⃣</tg-emoji>",
        "<tg-emoji emoji-id='6010250708580832207'>4️⃣</tg-emoji>",
        "<tg-emoji emoji-id='6008340663609858968'>5️⃣</tg-emoji>",
        "<tg-emoji emoji-id='6008314305395562677'>6️⃣</tg-emoji>",
        "<tg-emoji emoji-id='6008144065776850595'>7️⃣</tg-emoji>",
        "<tg-emoji emoji-id='6007807516434502720'>8️⃣</tg-emoji>",
        "<tg-emoji emoji-id='6010526058934180583'>9️⃣</tg-emoji>",
        "<tg-emoji emoji-id='6010274537059390092'>🔟</tg-emoji>",
        "<tg-emoji emoji-id='6010190098002351326'>1️⃣1️⃣</tg-emoji>",
        "<tg-emoji emoji-id='6010568476031194227'>1️⃣2️⃣</tg-emoji>",
        "<tg-emoji emoji-id='6010209781837469655'>1️⃣3️⃣</tg-emoji>",
        "<tg-emoji emoji-id='6010475764867143917'>1️⃣4️⃣</tg-emoji>",
    ]

    PLATFORM_ICONS = {
        "WhatsApp":   "<tg-emoji emoji-id='5233354831984353090'>📱</tg-emoji>",
        "Facebook":   "<tg-emoji emoji-id='5323261730283863478'>📱</tg-emoji>",
        "Telegram":   "<tg-emoji emoji-id='5330237710655306682'>📱</tg-emoji>",
        "Twitter":    "<tg-emoji emoji-id='5393608179286297620'>📱</tg-emoji>",
        "TikTok":     "<tg-emoji emoji-id='5327982530702359565'>📱</tg-emoji>",
        "Instagram":  "<tg-emoji emoji-id='6055534429978238683'>📱</tg-emoji>",
        "Imo":        "<tg-emoji emoji-id='6300798614725727117'>📱</tg-emoji>",
        "IMO":        "<tg-emoji emoji-id='6300798614725727117'>📱</tg-emoji>",
        "Snapchat":   "<tg-emoji emoji-id='5330248916224983855'>📱</tg-emoji>",
        "Google":     "<tg-emoji emoji-id='5359758030198031389'>📱</tg-emoji>",
        "YouTube":    "<tg-emoji emoji-id='5334681713316479679'>📱</tg-emoji>",
        "Apple":      "<tg-emoji emoji-id='6269378983335303174'>📱</tg-emoji>",
        "Amazon":     "<tg-emoji emoji-id='5346056560537779652'>📱</tg-emoji>",
        "PayPal":     "<tg-emoji emoji-id='5364111181415996352'>📱</tg-emoji>",
        "Microsoft":  "<tg-emoji emoji-id='5370857634440170316'>📱</tg-emoji>",
        "Visa":       "<tg-emoji emoji-id='5364075889669718872'>📱</tg-emoji>",
        "Mastercard": "<tg-emoji emoji-id='5364036341610858181'>📱</tg-emoji>",
    }
    DEFAULT_ICON = "<tg-emoji emoji-id='5233354831984353090'>📱</tg-emoji>"

    def get_plt_icon(plt):
        return PLATFORM_ICONS.get(plt, DEFAULT_ICON)

    top_plt_icon = get_plt_icon(top_platform) if top_platform else DEFAULT_ICON

    if lang == "ar":
        lines = []
        results_pct_display = f"{results_pct:.0f}%" if total > 0 else "0%"
        lines.append("<tg-emoji emoji-id='6276077203876745608'>📈</tg-emoji> <b>الترافيك المباشر</b>\n")
        lines.append(f"<tg-emoji emoji-id='5413879192267805083'>🕒</tg-emoji> الفترة: آخر ساعة")
        lines.append(f"<tg-emoji emoji-id='6012782561737054888'>📊</tg-emoji> النتائج المرسلة: {results_pct_display}")
        if top_country:
            top_flag = get_country_flags(top_country)
            lines.append(f"<tg-emoji emoji-id='6206090539989734881'>🏆</tg-emoji> أعلى دولة: {top_flag} {top_country} {top_plt_icon}\n")
        else:
            lines.append(f"<tg-emoji emoji-id='6206090539989734881'>🏆</tg-emoji> أعلى دولة: —\n")
        lines.append("<tg-emoji emoji-id='5204382305455467942'>🌍</tg-emoji> أعلى الدول:")
        if country_pcts:
            for i, (cname, pct, plt) in enumerate(country_pcts[:10]):
                num_display = f"{i+1}."
                flag = get_country_flags(cname)
                lines.append(f"{num_display} {flag} {cname} — {pct}%")
        else:
            lines.append("<tg-emoji emoji-id='6269145070826426586'>📭</tg-emoji> لا توجد بيانات في آخر ساعة")
        refresh_btn_txt = " تحديث"
    else:
        lines = []
        results_pct_display = f"{results_pct:.0f}%" if total > 0 else "0%"
        lines.append("<tg-emoji emoji-id='6276077203876745608'>📈</tg-emoji> <b>Live Traffic</b>\n")
        lines.append(f"<tg-emoji emoji-id='5413879192267805083'>🕒</tg-emoji> Window: Last hour")
        lines.append(f"<tg-emoji emoji-id='6012782561737054888'>📊</tg-emoji> Results Sent: {results_pct_display}")
        if top_country:
            top_flag = get_country_flags(top_country)
            lines.append(f"<tg-emoji emoji-id='6206090539989734881'>🏆</tg-emoji> Top Country: {top_flag} {top_country} {top_plt_icon}\n")
        else:
            lines.append(f"<tg-emoji emoji-id='6206090539989734881'>🏆</tg-emoji> Top Country: —\n")
        lines.append("<tg-emoji emoji-id='5204382305455467942'>🌍</tg-emoji> Top Countries:")
        if country_pcts:
            for i, (cname, pct, plt) in enumerate(country_pcts[:10]):
                num_display = f"{i+1}."
                flag = get_country_flags(cname)
                lines.append(f"{num_display} {flag} {cname} — {pct}%")
        else:
            lines.append("<tg-emoji emoji-id='6269145070826426586'>📭</tg-emoji> No data in the last hour")
        refresh_btn_txt = " Refresh"

    return "\n".join(lines), refresh_btn_txt


# ═══════════════════════════════════════════════════════════════════════
#  📈 حركة المرور المباشر (الشكل الجديد - جدول، آخر ساعة)
#   276 Codes
#   | Country              | Traffic     |
#   | 🇾🇪 Yemen 📘          | 🟠 High 42.4% |
#   | 🇪🇬 Egypt 🟢 ↗ (لينك) | 🟠 High 30.4% |
#   Tap a country to take a number
#   [ Refresh ]
# ═══════════════════════════════════════════════════════════════════════
LIVE_TRAFFIC_MINUTES = 60
LIVE_TRAFFIC_HIGH_PCT = 10.0     # من 10% وطالع = High
LIVE_TRAFFIC_MED_PCT = 5.0       # من 5% لـ 10% = Medium

def _traffic_find_cid(country, plt):
    """دور على الدولة في دول البوت (والأفضل اللي عليها نفس المنصة)"""
    cl = str(country or "").lower().strip()
    if not cl or cl == "unknown":
        return None
    best = None
    for cid, info in COUNTRIES.items():
        dn = str(info.get("display_name", cid)).lower()
        if cl in dn or dn.split(" ")[0] == cl.split(" ")[0]:
            if plt and plt in info.get("platforms", []):
                return cid
            best = best or cid
    return best

def _build_live_traffic_rich(user_id=None, custom=True, quote=True):
    L = get_lang4(user_id) if user_id else "en"   # عربي / إنجليزي / بنغالي / أردو
    total, _r, country_pcts, _tc, _tp = get_live_traffic_stats(minutes=LIVE_TRAFFIC_MINUTES)
    strip = (lambda s: s) if custom else (lambda s: re.sub(r"<tg-emoji[^>]*>(.*?)</tg-emoji>", r"\1", str(s)))

    title = tr(L, "lt_title")
    codes = tr(L, "lt_codes", n=total)
    out = (strip("<tg-emoji emoji-id='6276077203876745608'>📈</tg-emoji>") + f" <b>{title}</b><br/>"
           f"<b>{codes}</b>")

    if not country_pcts:
        out += "<br/>" + strip("<tg-emoji emoji-id='6269145070826426586'>📭</tg-emoji>") + " " + tr(L, "lt_none")
        return out

    rows = ""
    for cname, pct, plt in country_pcts[:15]:
        flag = strip(get_country_flags(cname) or "🌍")
        peid = platform_emoji_id(plt) if plt and plt != "Unknown" else None
        picon = (" " + (_ce(peid, "📱") if custom else "📱")) if peid else ""
        name_html = f"{flag} {html.escape(str(cname))}{picon}"
        cid = _traffic_find_cid(cname, plt)
        if cid:
            try:
                info = COUNTRIES.get(cid, {})
                link = stock_deep_link(cid, plt if plt in info.get("platforms", []) else None)
                name_html = f'<a href="{html.escape(link, quote=True)}">{name_html}</a>'
            except Exception:
                pass
        if pct >= LIVE_TRAFFIC_HIGH_PCT:
            lvl = strip("<tg-emoji emoji-id='5332336747072208845'>🔥</tg-emoji>") + f" {tr(L, 'lt_high')} {pct}%"
        elif pct >= LIVE_TRAFFIC_MED_PCT:
            lvl = strip("<tg-emoji emoji-id='6276077203876745608'>📈</tg-emoji>") + f" {tr(L, 'lt_med')} {pct}%"
        else:
            lvl = strip("<tg-emoji emoji-id='4981190601887188725'>🔴</tg-emoji>") + f" {tr(L, 'lt_low')} {pct}%"
        rows += f"<tr><td>{name_html}</td><td align=\"right\">{lvl}</td></tr>"

    h1, h2 = tr(L, "lt_country"), tr(L, "lt_traffic")
    table = f"<table bordered><tr><th align=\"center\">{h1}</th><th align=\"center\">{h2}</th></tr>{rows}</table>"
    if quote:
        table = f"<blockquote>{table}</blockquote>"   # اقتباس حوالين الجدول
    out += table + tr(L, "lt_tap")
    return out

def _live_traffic_markup(user_id=None):
    mk = InlineKeyboardMarkup()
    txt = tr(user_id or "en", "refresh")
    try:
        mk.add(InlineKeyboardButton(txt, callback_data="live_traffic_refresh", **_xc_style("traffic_refresh")))
    except Exception:
        mk.add(InlineKeyboardButton(txt, callback_data="live_traffic_refresh"))
    return mk

def _send_live_traffic_rich(chat_id, user_id=None, old_msg=None):
    """True لو الشكل الجديد اتبعت (لو old_msg موجودة → تتعدل مكانها)"""
    # بالترتيب: اقتباس + مميز ← اقتباس + عادي ← من غير اقتباس + مميز ← من غير اقتباس + عادي
    for quote, custom in ((True, True), (True, False), (False, True), (False, False)):
        try:
            _mk = _live_traffic_markup(user_id)
            _show_rich_in_place(chat_id, _build_live_traffic_rich(user_id, custom, quote)
                                + markup_to_rich_html(_mk, custom), None, old_msg)
            return True
        except Exception as e:
            print(f"⚠️ Live traffic rich (quote={quote}, custom={custom}) فشل: {e}")
    return False


def _send_live_traffic(chat_id, user_id=None):
    """إرسال رسالة Live Traffic"""
    if _send_live_traffic_rich(chat_id, user_id):
        return
    text, refresh_btn_txt = _build_live_traffic_text(user_id)

    mu = InlineKeyboardMarkup()
    try:
        mu.add(InlineKeyboardButton(
            "Change",
            callback_data="live_traffic_refresh",
            icon_custom_emoji_id="5264727218734524899",
            style="primary"
        ))
    except:
        mu.add(InlineKeyboardButton("Change", callback_data="live_traffic_refresh"))

    bot.send_message(chat_id, text, parse_mode="HTML", reply_markup=mu)


@bot.callback_query_handler(func=lambda call: call.data == "live_traffic_refresh")
def live_traffic_refresh_cb(call):
    user_id = call.from_user.id
    if is_banned(user_id):
        bot.answer_callback_query(call.id)
        return
    lang = get_user_language(user_id)
    bot.answer_callback_query(call.id, "🔄 جاري التحديث..." if lang == "ar" else "🔄 Refreshing...")

    # الشكل الجديد: ابعت نسخة محدثة وامسح القديمة
    if _send_live_traffic_rich(call.message.chat.id, user_id, call.message):   # تحديث في نفس المكان
        return

    text, refresh_btn_txt = _build_live_traffic_text(user_id)

    mu = InlineKeyboardMarkup()
    try:
        mu.add(InlineKeyboardButton(
            "Change",
            callback_data="live_traffic_refresh",
            icon_custom_emoji_id="5264727218734524899",
            style="primary"
        ))
    except:
        mu.add(InlineKeyboardButton("Change", callback_data="live_traffic_refresh"))

    try:
        bot.edit_message_text(
            text, call.message.chat.id, call.message.message_id,
            parse_mode="HTML", reply_markup=mu
        )
    except Exception as e:
        pass


@bot.message_handler(content_types=["text", "document", "photo", "video", "audio", "voice", "sticker"])
def handle_messages(msg):
    user_id = msg.from_user.id
    
    if msg.chat.type != "private":
        return

    # تجاهل الأوامر - تُعالج بواسطة handlers الخاصة بها
    if msg.content_type == "text" and msg.text and msg.text.startswith("/"):
        return

    if user_id not in user_states and user_id not in broadcast_state:
        return

    state = user_states.get(user_id, {})
    action = state.get("action")

    
    # تحويل لـ handler المنصات لو الأدمن في وضع تعيين رسالة ترحيب
    if action in ("plt_welcome_msg", "plt_welcome_confirm_pending"):
        plt_welcome_text_handler(msg)
        return
    mode = state.get("mode")
    
    if mode == "add_numbers_admin":
        if msg.content_type != "text":
            bot.reply_to(msg, "❌ يرجى إرسال معرف رقمي!")
            return
        
        try:
            new_admin_id = int(msg.text.strip())
        except ValueError:
            bot.reply_to(msg, "❌ المعرف يجب أن يكون رقماً!")
            return
        
        if new_admin_id in NUMBERS_ADMINS:
            bot.reply_to(msg, "⚠️ هذا المستخدم أدمن أرقام بالفعل!")
        else:
            NUMBERS_ADMINS.append(new_admin_id)
            save_numbers_admins()
            bot.reply_to(msg, f"✅ تم إضافة <code>{new_admin_id}</code> كأدمن أرقام!", parse_mode="HTML")
        
        del user_states[user_id]
        return
    
    elif action == "na_add_country_edit_name_input":
        new_name = msg.text.strip()
        if not new_name:
            bot.reply_to(msg, "❌ يرجى إرسال اسم صالح!")
            return
        
        state["country_name"] = new_name
        
        lang = get_user_language(user_id)
        markup = InlineKeyboardMarkup(row_width=2)
        platforms = ["Facebook", "WhatsApp", "Telegram", "Instagram", "Twitter", "TikTok", "Discord", "Gmail"]
        for p in platforms:
            prefix = "✅ " if p in state.get("selected_platforms", []) else ""
            markup.add(InlineKeyboardButton(f"{prefix}{p}", callback_data=f"na_add_country_plt_{p}"))
        
        edit_name_text = "✏️ تعديل الاسم" if lang == "ar" else "✏️ Edit Name"
        confirm_text = "✅ إكمال" if lang == "ar" else "✅ Continue"
        
        markup.add(
            InlineKeyboardButton(edit_name_text, callback_data="na_add_country_edit_name"),
            InlineKeyboardButton(confirm_text, callback_data="na_add_country_finish")
        )
        
        bot.send_message(
            msg.chat.id,
            f"✅ تم تحديث الاسم إلى: <b>{new_name}</b>\n\n"
            f"📱 اختر المنصات التي تعمل عليها هذه الأرقام:",
            parse_mode="HTML",
            reply_markup=markup
        )
        state["action"] = "na_add_country_platforms"
        return

    elif action == "na_add_country_activation_price":
        if msg.content_type != "text" or not msg.text:
            bot.reply_to(msg, "❌ أرسل السعر كرقم، مثال: 0.01 أو 0.0001")
            return
        raw_price = msg.text.strip().replace("$", "").replace(",", ".")
        if not re.fullmatch(r"(?:\d+(?:\.\d{1,12})?|\.\d{1,12})", raw_price):
            bot.reply_to(msg, "❌ السعر غير صحيح. أرسل رقماً موجباً أو صفراً، مثال: 0.01")
            return
        activation_reward = float(raw_price)
        if activation_reward > 1000:
            bot.reply_to(msg, "❌ الحد الأقصى للسعر هو 1000 دولار لكل تفعيل.")
            return
        state["activation_reward"] = round(activation_reward, 8)
        state["action"] = "na_add_country_pick_platform"
        user_states[user_id] = state
        bot.reply_to(
            msg,
            f"✅ تم تحديد ربح التفعيل: <b>{format_activation_price(state['activation_reward'])}/OTP</b>\n\n"
            "الآن اختر المنصة أو السيرفر:",
            parse_mode="HTML"
        )
        _ask_platform_or_server(msg.chat.id, user_id, state)
        return

    elif action == "na_add_country_display_name":
        if msg.content_type != "text":
            bot.reply_to(msg, "❌ Send a text name!")
            return
        display_name = msg.text.strip()
        if not display_name or len(display_name) < 1:
            bot.reply_to(msg, "❌ Name is empty!")
            return
        # Check if admin included [count] in name
        count_match = re.search(r'\[(\d+)\]', display_name)
        if count_match:
            state["admin_count"] = int(count_match.group(1))
            display_name = display_name[:display_name.rfind('[')].strip()
        state["country_name"] = display_name
        state["action"] = "na_add_country_activation_price"
        user_states[user_id] = state
        bot.send_message(
            msg.chat.id,
            f"🌍 الدولة: <b>{html.escape(display_name)}</b>\n\n"
            "💵 أرسل ربحك عن كل تفعيل لهذه الدولة بالدولار.\n"
            "مثال: <code>0.01</code> أو <code>0.0001</code>.\n"
            "أرسل <code>0</code> إذا لا تريد إضافة ربح.",
            parse_mode="HTML"
        )
        return

    elif action == "na_add_country_paste":
        if msg.content_type != "text":
            bot.reply_to(msg, "❌ يرجى إرسال الأرقام كنص!")
            return
        
        text = msg.text.strip()
        numbers_raw = re.findall(r'\d+', text)
        
        if not numbers_raw:
            bot.reply_to(msg, "❌ لم يتم العثور على أرقام في النص المرسل!")
            return
        
        
        guessed_code = ""
        
        first_num_digits = "".join(filter(str.isdigit, numbers_raw[0])) if numbers_raw else ""
        
        if first_num_digits:
           
            for length in [3, 2, 1]:
                prefix = first_num_digits[:length]
               
                if prefix in ["966", "971", "965", "974", "973", "968", "212", "213", "216", "961", "962", "963", "964", "967", "249", "218", "222", "20", "7", "1", "44"]:
                    guessed_code = prefix
                    break
            if not guessed_code:
                guessed_code = first_num_digits[:2] 
        else:
            guessed_code = "218" 

        temp_filename = f"temp_{uuid.uuid4().hex[:8]}.txt"
        with open(temp_filename, "w", encoding="utf-8") as f:
            for num in numbers_raw:
                if len(num) >= 8:
                    f.write(num + "\n")
        
    
        state = {"temp_file": temp_filename, "paste_mode": True}
        process_country_code_logic(msg, user_id, guessed_code, state)
        return
    
    elif action == "na_add_country_file":
        if msg.content_type != "document":
            bot.reply_to(msg, "❌ يرجى إرسال ملف txt!")
            return

        try:
            file_info = bot.get_file(msg.document.file_id)
            if not file_info.file_path:
                bot.reply_to(msg, "❌ خطأ في تحميل الملف!")
                return
            downloaded_file = bot.download_file(file_info.file_path)
        except Exception as e:
            bot.reply_to(msg, f"❌ خطأ في تحميل الملف: {e}")
            return

        temp_filename = f"temp_{uuid.uuid4().hex[:8]}.txt"
        with open(temp_filename, "wb") as f:
            f.write(downloaded_file)

        
        try:
            with open(temp_filename, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read()
                
                all_numbers = re.findall(r'\d+', content)
                if all_numbers:
                   
                    likely_phones = [n for n in all_numbers if 8 <= len(n) <= 15]
                    if likely_phones:
                        
                        prefixes = {}
                        for num in likely_phones:
                           
                            for i in range(1, 4):
                                if len(num) > i:
                                    pref = num[:i]
                                    prefixes[pref] = prefixes.get(pref, 0) + 1
                        
                        
                        sorted_prefixes = sorted(prefixes.items(), key=lambda x: (x[1], len(x[0])), reverse=True)
                        guessed_code = sorted_prefixes[0][0] if sorted_prefixes else "20"
                    else:
                        guessed_code = "20"
                else:
                    guessed_code = "20"
        except Exception as e:
            print(f"Error guessing code: {e}")
            guessed_code = "20"

        state = {
            "temp_file": temp_filename,
            "original_file_name": getattr(msg.document, "file_name", "") or "",
        }
        process_country_code_logic(msg, user_id, guessed_code, state)
        return

    elif action == "na_add_country_code":
        country_code = msg.text.strip()
        process_country_code_logic(msg, user_id, country_code, state)
        return

    elif action == "na_add_country_name":
        country_name = msg.text.strip()
        numbers_file = state.get("numbers_file")
        country_code = state.get("country_code")
        num_cleaned = state.get("num_cleaned")

        user_states[user_id] = {
            "action": "na_add_country_activation_price",
            "numbers_file": numbers_file,
            "country_code": country_code,
            "country_name": country_name,
            "num_cleaned": num_cleaned,
            "original_file_name": state.get("original_file_name", ""),
            "selected_platforms": []
        }
        get_country_file_label_from_state(user_states[user_id])
        bot.reply_to(
            msg,
            f"🌍 الدولة: <b>{html.escape(country_name)}</b>\n\n"
            "💵 أرسل ربحك عن كل تفعيل لهذه الدولة بالدولار.\n"
            "مثال: <code>0.01</code> أو <code>0.0001</code>.",
            parse_mode="HTML"
        )
        return
    
    elif mode == "na_ban_user":
        if msg.content_type != "text":
            bot.reply_to(msg, "❌ يرجى إرسال معرف رقمي!")
            return
        
        try:
            ban_id = int(msg.text.strip())
        except ValueError:
            bot.reply_to(msg, "❌ المعرف يجب أن يكون رقماً!")
            return
        
        if ban_id in BANNED:
            bot.reply_to(msg, "⚠️ هذا المستخدم محظور بالفعل!")
        else:
            BANNED.append(ban_id)
            save_banned()
            bot.reply_to(msg, f"✅ تم حظر المستخدم <code>{ban_id}</code>!", parse_mode="HTML")
        
        del user_states[user_id]
        return
    
    elif mode == "na_unban_user":
        if msg.content_type != "text":
            bot.reply_to(msg, "❌ يرجى إرسال معرف رقمي!")
            return
        
        try:
            unban_id = int(msg.text.strip())
        except ValueError:
            bot.reply_to(msg, "❌ المعرف يجب أن يكون رقماً!")
            return
        
        if unban_id not in BANNED:
            bot.reply_to(msg, "⚠️ هذا المستخدم غير محظور!")
        else:
            BANNED.remove(unban_id)
            save_banned()
            bot.reply_to(msg, f"✅ تم إلغاء حظر المستخدم <code>{unban_id}</code>!", parse_mode="HTML")
        
        del user_states[user_id]
        return
    
    if user_id in broadcast_state:
        bc_mode = broadcast_state[user_id].get("mode")
        
        if bc_mode == "na_global_broadcast":
            success = 0
            failed = 0
            
            for uid in USERS.keys():
                try:
                    bot.copy_message(int(uid), msg.chat.id, msg.message_id)
                    success += 1
                except:
                    failed += 1
            
            bot.reply_to(msg, f"✅ تم إرسال الإذاعة الشاملة!\n\n📊 نجح: {success}\n❌ فشل: {failed}")
            del broadcast_state[user_id]
            return

    elif action == "na_add_country_file":
        if msg.content_type != "document":
            bot.reply_to(msg, "❌ يرجى إرسال ملف txt!")
            return

        try:
            file_info = bot.get_file(msg.document.file_id)
            if not file_info.file_path:
                bot.reply_to(msg, "❌ خطأ في تحميل الملف!")
                return
            downloaded_file = bot.download_file(file_info.file_path)
        except Exception as e:
            bot.reply_to(msg, f"❌ خطأ في تحميل الملف: {e}")
            return

        temp_filename = f"temp_{uuid.uuid4().hex[:8]}.txt"

        with open(temp_filename, "wb") as f:
            f.write(downloaded_file)

        user_states[user_id] = {
            "action": "na_add_country_code",
            "temp_file": temp_filename,
            "original_file_name": getattr(msg.document, "file_name", "") or "",
        }

        bot.reply_to(
            msg,
            "✅ <b>تم رفع الملف بنجاح!</b>\n\n"
            "📝 <b>الخطوة 2/4</b>\n\n"
            "أرسل رمز الدولة (مثال: 20 لمصر، 7 لروسيا، 966 للسعودية)\n\n"
            "<i>سيتم الاحتفاظ فقط بالأرقام التي تبدأ برمز الدولة هذا</i>",
            parse_mode="HTML"
        )
        return

    elif action == "na_add_country_name":
        country_name = msg.text.strip()
        numbers_file = state.get("numbers_file")
        country_code = state.get("country_code")
        num_cleaned = state.get("num_cleaned")

        user_states[user_id] = {
            "action": "na_add_country_server",
            "numbers_file": numbers_file,
            "country_code": country_code,
            "country_name": country_name,
            "num_cleaned": num_cleaned,
            "selected_platforms": []
        }
        
        markup = _build_server_markup("na_add_country_srv")

        bot.reply_to(
            msg,
            f"✅ <b>الخطوة 3/4 - اختيار السيرفر</b>\n\n"
            f"🌍 الدولة: <b>{country_name}</b>\n"
            f"🔢 رمز الدولة: <b>{country_code}</b>\n"
            f"📊 عدد الأرقام: <b>{num_cleaned}</b>\n\n"
            f"🖥️ <b>اختر السيرفر الذي تنتمي إليه هذه الأرقام:</b>",
            parse_mode="HTML",
            reply_markup=markup
        )
        return

    elif action == "remove_country":
        country_name = msg.text.strip()

        if country_name in COUNTRIES:
            country_data = COUNTRIES[country_name]
            numbers_file = country_data.get("file", "")
            
            if numbers_file and os.path.exists(numbers_file):
                try:
                    os.remove(numbers_file)
                    print(f"🗑️ تم حذف ملف الأرقام: {numbers_file}")
                except Exception as e:
                    print(f"⚠️ خطأ في حذف ملف الأرقام {numbers_file}: {e}")
            
            del COUNTRIES[country_name]
            save_countries()
            del user_states[user_id]
            
            file_status = f"\n📄 تم حذف ملف الأرقام: {numbers_file}" if numbers_file else ""
            bot.reply_to(msg, f"✅ تم حذف الدولة: {country_name}{file_status}")
        else:
            bot.reply_to(msg, f"❌ الدولة غير موجودة: {country_name}")

    elif action == "add_channel":
        try:
            channel_input = msg.text.strip()
            if channel_input.startswith("https://t.me/"):
                channel_username = "@" + channel_input.replace("https://t.me/", "")
            elif channel_input.startswith("@"):
                channel_username = channel_input
            elif channel_input.startswith("-") or channel_input.isdigit():
                channel_username = channel_input
            else:
                channel_username = "@" + channel_input

            try:
                chat = bot.get_chat(channel_username)
                channel_id = chat.id
                
                if chat.username:
                    channel_url = f"https://t.me/{chat.username}"
                else:
                    channel_url = f"https://t.me/c/{str(channel_id)[4:]}/1"

                user_states[user_id] = {
                    "action": "add_channel_name_ar",
                    "channel_id": channel_id,
                    "channel_username": channel_username,
                    "channel_url": channel_url
                }
                bot.reply_to(msg, "📝 أرسل الآن اسم القناة الذي سيظهر على الزر (باللغة العربية):")
            except Exception as e:
                bot.reply_to(msg, f"❌ خطأ في الوصول للقناة: {e}\n\nتأكد أن:\n• البوت مشرف في القناة\n• الرابط أو المعرف صحيح")
        except Exception as e:
            bot.reply_to(msg, f"❌ خطأ: {e}")

    elif action == "add_channel_name_ar":
        name_ar = msg.text.strip()
        state["name_ar"] = name_ar
        user_states[user_id]["action"] = "add_channel_name_en"
        bot.reply_to(msg, "📝 أرسل الآن اسم القناة الذي سيظهر على الزر (باللغة الإنجليزية):")

    elif action == "add_channel_name_en":
        name_en = msg.text.strip()
        channel_id = state.get("channel_id")
        channel_username = state.get("channel_username")
        channel_url = state.get("channel_url")
        name_ar = state.get("name_ar")

        CHANNELS.append({
            "name": name_en, 
            "name_ar": name_ar,
            "name_en": name_en,
            "id": channel_id,
            "username": channel_username,
            "url": channel_url
        })
        save_channels()
        del user_states[user_id]

        bot.reply_to(
            msg,
            f"✅ <b>تم إضافة القناة بنجاح!</b>\n\n"
            f"📢 الاسم (عربي): {name_ar}\n"
            f"📢 الاسم (إنجليزي): {name_en}\n"
            f"🔗 المعرف: {channel_username}\n"
            f"🆔 ID: <code>{channel_id}</code>",
            parse_mode="HTML"
        )

    elif action == "remove_channel":
        try:
            index = int(msg.text.strip()) - 1

            if 0 <= index < len(CHANNELS):
                removed = CHANNELS.pop(index)
                save_channels()
                del user_states[user_id]
                bot.reply_to(msg, f"✅ تم حذف القناة: {removed['name']}")
            else:
                bot.reply_to(msg, "❌ رقم غير صحيح!")
        except ValueError:
            bot.reply_to(msg, "❌ يرجى إرسال رقم صحيح!")

    elif action == "add_admin":
        if user_id != MAIN_ADMIN_ID:
            bot.reply_to(msg, "❌ عذراً، المالك فقط يمكنه إضافة مشرفين!")
            return
        try:
            new_admin_id = int(msg.text.strip())

            if new_admin_id in ADMINS:
                bot.reply_to(msg, "⚠️ هذا المستخدم مشرف بالفعل!")
                return

            ADMINS.append(new_admin_id)
            save_admins()
            del user_states[user_id]
            bot.reply_to(msg, f"✅ تم إضافة المشرف بنجاح!\n\nID: <code>{new_admin_id}</code>", parse_mode="HTML")
        except ValueError:
            bot.reply_to(msg, "❌ ID غير صحيح!")

    elif action == "remove_admin":
        if user_id != MAIN_ADMIN_ID:
            bot.reply_to(msg, "❌ عذراً، المالك فقط يمكنه حذف مشرفين!")
            return
        try:
            target_id = int(msg.text.strip())
            if target_id == MAIN_ADMIN_ID:
                bot.reply_to(msg, "❌ لا يمكن حذف المشرف الأساسي (المالك)!")
                return
            
            if target_id in ADMINS:
                ADMINS.remove(target_id)
                save_admins()
                del user_states[user_id]
                bot.reply_to(msg, f"✅ تم حذف المشرف بنجاح!\n\nID: <code>{target_id}</code>", parse_mode="HTML")
            else:
                bot.reply_to(msg, "❌ هذا المستخدم ليس مشرفاً!")
        except ValueError:
            bot.reply_to(msg, "❌ ID غير صحيح!")

    elif action == "ban_user":
        try:
            ban_user_id = int(msg.text.strip())

            if ban_user_id in ADMINS:
                bot.reply_to(msg, "❌ لا يمكن حظر المشرفين!")
                return

            if ban_user_id in BANNED:
                bot.reply_to(msg, "⚠️ هذا المستخدم محظور بالفعل!")
                return

            BANNED.append(ban_user_id)
            save_banned()
            del user_states[user_id]
            bot.reply_to(msg, f"✅ تم حظر المستخدم!\n\nID: <code>{ban_user_id}</code>", parse_mode="HTML")
        except ValueError:
            bot.reply_to(msg, "❌ ID غير صحيح!")

    elif action == "unban_user":
        try:
            unban_user_id = int(msg.text.strip())

            if unban_user_id in BANNED:
                BANNED.remove(unban_user_id)
                save_banned()
                del user_states[user_id]
                bot.reply_to(msg, f"✅ تم إلغاء حظر المستخدم!\n\nID: <code>{unban_user_id}</code>", parse_mode="HTML")
            else:
                bot.reply_to(msg, "❌ هذا المستخدم غير محظور!")
        except ValueError:
            bot.reply_to(msg, "❌ ID غير صحيح!")

    elif action == "set_otp_group":
        global OTP_GROUP
        try:
            group_id = int(msg.text.strip())
            OTP_GROUP = group_id
            save_otp_group()
            del user_states[user_id]
            bot.reply_to(msg, f"✅ تم تعيين مجموعة OTP!\n\nID: <code>{group_id}</code>", parse_mode="HTML")
        except ValueError:
            bot.reply_to(msg, "❌ ID غير صحيح!")
    
    elif action == "edit_code_bonus":
        try:
            new_value = float(msg.text.strip())
            if new_value <= 0 or new_value > 10:
                bot.reply_to(msg, "❌ القيمة يجب أن تكون بين 0.01 و 10!")
                return
            settings = load_referral_settings()
            settings["code_bonus"] = new_value
            save_referral_settings(settings)
            del user_states[user_id]
            bot.reply_to(msg, f"✅ تم تحديث بونص الكود إلى <b>${new_value}</b>", parse_mode="HTML")
        except ValueError:
            bot.reply_to(msg, "❌ يرجى إدخال رقم صحيح!")
    
    elif action == "edit_referral_bonus":
        try:
            new_value = float(msg.text.strip())
            if new_value <= 0 or new_value > 100:
                bot.reply_to(msg, "❌ القيمة يجب أن تكون بين 0.01 و 100!")
                return
            settings = load_referral_settings()
            settings["referral_bonus"] = new_value
            # المستوى الأول هو المستخدم من أول إحالة؛ اجعل تعديل الربح
            # الأساسي ينعكس فعليًا على الإحالات الجديدة.
            tiers = get_referral_tiers(settings)
            first_tier = next((tier for tier in tiers if tier["min_referrals"] == 1), None)
            if first_tier is None:
                tiers.insert(0, {"min_referrals": 1, "bonus": new_value})
            else:
                first_tier["bonus"] = new_value
            settings["referral_tiers"] = tiers
            save_referral_settings(settings)
            del user_states[user_id]
            bot.reply_to(msg, f"✅ تم تحديث بونص الإحالة إلى <b>${new_value}</b>", parse_mode="HTML")
        except ValueError:
            bot.reply_to(msg, "❌ يرجى إدخال رقم صحيح!")
    
    elif action == "edit_referral_tiers":
        try:
            tiers = []
            for part in msg.text.strip().split(","):
                minimum_text, bonus_text = part.strip().split(":", 1)
                minimum = int(minimum_text.strip())
                bonus = float(bonus_text.strip())
                if minimum < 1 or bonus < 0 or not math.isfinite(bonus):
                    raise ValueError
                tiers.append({"min_referrals": minimum, "bonus": bonus})
            tiers.sort(key=lambda tier: tier["min_referrals"])
            if not tiers or tiers[0]["min_referrals"] != 1:
                bot.reply_to(msg, "❌ يجب أن يبدأ أول مستوى من 1.")
                return
            if len({tier["min_referrals"] for tier in tiers}) != len(tiers):
                bot.reply_to(msg, "❌ لا يمكن تكرار بداية نفس المستوى.")
                return
            settings = load_referral_settings()
            settings["referral_tiers"] = tiers
            settings["referral_bonus"] = tiers[0]["bonus"]
            save_referral_settings(settings)
            del user_states[user_id]
            formatted = ", ".join(
                f"{tier['min_referrals']}→${tier['bonus']:.3f}" for tier in tiers
            )
            bot.reply_to(msg, f"✅ تم تحديث مستويات الإحالة:\n<code>{formatted}</code>", parse_mode="HTML")
        except (ValueError, TypeError):
            bot.reply_to(msg, "❌ الصيغة غير صحيحة. استخدم مثالاً مثل:\n<code>1:0.005, 11:0.007, 51:0.010</code>", parse_mode="HTML")

    elif action == "edit_codes_required":
        try:
            new_value = int(msg.text.strip())
            if new_value < 1 or new_value > 100:
                bot.reply_to(msg, "❌ العدد يجب أن يكون بين 1 و 100!")
                return
            settings = load_referral_settings()
            settings["codes_required_for_referral"] = new_value
            save_referral_settings(settings)
            del user_states[user_id]
            bot.reply_to(msg, f"✅ تم تحديث عدد الأكواد المطلوبة إلى <b>{new_value}</b>", parse_mode="HTML")
        except ValueError:
            bot.reply_to(msg, "❌ يرجى إدخال رقم صحيح!")
    
    elif action == "edit_min_withdrawal":
        try:
            new_value = float(msg.text.strip())
            if new_value <= 0 or new_value > 1000:
                bot.reply_to(msg, "❌ القيمة يجب أن تكون بين 0.01 و 1000!")
                return
            settings = load_referral_settings()
            settings["min_withdrawal"] = new_value
            save_referral_settings(settings)
            del user_states[user_id]
            bot.reply_to(msg, f"✅ تم تحديث الحد الأدنى للسحب إلى <b>${new_value}</b>", parse_mode="HTML")
        except ValueError:
            bot.reply_to(msg, "❌ يرجى إدخال رقم صحيح!")
    
    elif action == "admin_add_balance":
        try:
            parts = msg.text.strip().split()
            if len(parts) != 2:
                bot.reply_to(msg, "❌ الصيغة غير صحيحة! استخدم: USER_ID AMOUNT")
                return
            target_user_id = int(parts[0])
            amount = float(parts[1])
            if amount <= 0 or amount > 10000:
                bot.reply_to(msg, "❌ المبلغ يجب أن يكون بين 0.01 و 10000!")
                return
            
            referrals_data = load_referrals()
            target_key = str(target_user_id)
            if target_key not in referrals_data:
                referrals_data[target_key] = {
                    "referred_by": None,
                    "referrals": [],
                    "active_referrals": 0,
                    "codes_received": 0,
                    "balance": 0.0,
                    "total_earned": 0.0
                }
            
            old_balance = referrals_data[target_key].get("balance", 0.0)
            referrals_data[target_key]["balance"] = old_balance + amount
            referrals_data[target_key]["total_earned"] = referrals_data[target_key].get("total_earned", 0.0) + amount
            save_referrals(referrals_data)
            del user_states[user_id]
            
            new_balance = referrals_data[target_key]["balance"]
            bot.reply_to(msg, f"✅ <b>تم إضافة الرصيد بنجاح!</b>\n\n👤 المستخدم: <code>{target_user_id}</code>\n💰 المبلغ المضاف: <b>${amount:.2f}</b>\n💵 الرصيد السابق: <b>${old_balance:.2f}</b>\n💵 الرصيد الجديد: <b>${new_balance:.2f}</b>", parse_mode="HTML")
            
            try:
                target_lang = get_user_language(target_user_id)
                if target_lang == "ar":
                    notify_msg = f"💰 <b>تم إضافة رصيد!</b>\n\nتم إضافة <b>${amount:.2f}</b> إلى رصيدك بواسطة الأدمن.\n💵 رصيدك الحالي: <b>${new_balance:.2f}</b>"
                else:
                    notify_msg = f"💰 <b>Balance Added!</b>\n\n<b>${amount:.2f}</b> has been added to your balance by admin.\n💵 Your current balance: <b>${new_balance:.2f}</b>"
                bot.send_message(target_user_id, notify_msg, parse_mode="HTML")
            except:
                pass
        except ValueError:
            bot.reply_to(msg, "❌ الصيغة غير صحيحة! استخدم: USER_ID AMOUNT\n\nمثال: 123456789 5.00")
    
    elif action == "admin_subtract_balance":
        try:
            parts = msg.text.strip().split()
            if len(parts) != 2:
                bot.reply_to(msg, "❌ الصيغة غير صحيحة! استخدم: USER_ID AMOUNT")
                return
            target_user_id = int(parts[0])
            amount = float(parts[1])
            if amount <= 0 or amount > 10000:
                bot.reply_to(msg, "❌ المبلغ يجب أن يكون بين 0.01 و 10000!")
                return
            
            referrals_data = load_referrals()
            target_key = str(target_user_id)
            if target_key not in referrals_data:
                bot.reply_to(msg, "❌ المستخدم غير موجود في نظام الإحالات!")
                del user_states[user_id]
                return
            
            old_balance = referrals_data[target_key].get("balance", 0.0)
            if amount > old_balance:
                bot.reply_to(msg, f"❌ رصيد المستخدم غير كافي!\n💵 رصيده الحالي: ${old_balance:.2f}")
                return
            
            referrals_data[target_key]["balance"] = old_balance - amount
            save_referrals(referrals_data)
            del user_states[user_id]
            
            new_balance = referrals_data[target_key]["balance"]
            bot.reply_to(msg, f"✅ <b>تم خصم الرصيد بنجاح!</b>\n\n👤 المستخدم: <code>{target_user_id}</code>\n💰 المبلغ المخصوم: <b>${amount:.2f}</b>\n💵 الرصيد السابق: <b>${old_balance:.2f}</b>\n💵 الرصيد الجديد: <b>${new_balance:.2f}</b>", parse_mode="HTML")
            
            try:
                target_lang = get_user_language(target_user_id)
                if target_lang == "ar":
                    notify_msg = f"⚠️ <b>تم خصم رصيد!</b>\n\nتم خصم <b>${amount:.2f}</b> من رصيدك بواسطة الأدمن.\n💵 رصيدك الحالي: <b>${new_balance:.2f}</b>"
                else:
                    notify_msg = f"⚠️ <b>Balance Deducted!</b>\n\n<b>${amount:.2f}</b> has been deducted from your balance by admin.\n💵 Your current balance: <b>${new_balance:.2f}</b>"
                bot.send_message(target_user_id, notify_msg, parse_mode="HTML")
            except:
                pass
        except ValueError:
            bot.reply_to(msg, "❌ الصيغة غير صحيحة! استخدم: USER_ID AMOUNT\n\nمثال: 123456789 5.00")
    
    elif action == "edit_main_welcome":
        # Accept message with tg-emoji entities
        if msg.content_type == "text":
            # Try to get HTML text including entities
            new_msg = msg.html_text if hasattr(msg, 'html_text') and msg.html_text else msg.text
        else:
            new_msg = msg.text or ""
        if not new_msg or len(new_msg.strip()) < 1:
            bot.reply_to(msg, "❌ الرسالة فارغة!")
            return
        
        markup = InlineKeyboardMarkup(row_width=1)
        markup.add(InlineKeyboardButton("✅ تأكيد تعيين رسالة الترحيب", callback_data="confirm_main_welcome"))
        markup.add(InlineKeyboardButton("❌ إلغاء", callback_data="admin"))
        user_states[user_id]["pending_welcome"] = new_msg
        user_states[user_id]["action"] = "confirm_main_welcome"
        bot.reply_to(msg, "✅ هذه الرسالة ستظهر فوق الخدمات — تأكيد؟", reply_markup=markup)
        return

    elif action == "edit_welcome_ar":
        new_message = msg.text.strip() if msg.text else ""
        if len(new_message) < 2:
            bot.reply_to(msg, "❌ الرسالة قصيرة جداً!")
            return
        messages = load_welcome_messages()
        messages["ar"] = new_message
        save_welcome_messages(messages)
        del user_states[user_id]
        bot.reply_to(msg, "✅ تم تحديث رسالة الترحيب العربية!")
    
    elif action == "edit_welcome_en":
        new_message = msg.text.strip() if msg.text else ""
        if len(new_message) < 2:
            bot.reply_to(msg, "❌ Message is too short!")
            return
        messages = load_welcome_messages()
        messages["en"] = new_message
        save_welcome_messages(messages)
        del user_states[user_id]
        bot.reply_to(msg, "✅ English welcome message updated!")
    
    elif action and action.startswith("edit_button_link_"):
        link_key = action.replace("edit_button_link_", "")
        new_link = msg.text.strip()
        if not new_link.startswith("https://"):
            bot.reply_to(msg, "❌ الرابط يجب أن يبدأ بـ https://\n❌ Link must start with https://")
            return
        links = load_button_links()
        links[link_key] = new_link
        save_button_links(links)
        del user_states[user_id]
        bot.reply_to(msg, f"✅ تم تحديث الرابط بنجاح!\n✅ Link updated successfully!\n\n🔗 {new_link}")
    
    elif action == "otp_btn_add_name":
        btn_name = msg.text.strip()
        if len(btn_name) < 1:
            bot.reply_to(msg, "❌ اسم الزر قصير جداً!")
            return
        user_states[user_id] = {"action": "otp_btn_add_url", "btn_name": btn_name}
        bot.reply_to(msg, f"✅ اسم الزر: <b>{btn_name}</b>\n\nالآن أرسل رابط الزر:\n(مثال: https://t.me/YourChannel)", parse_mode="HTML")
    
    elif action == "otp_btn_add_url":
        btn_url = msg.text.strip()
        if not btn_url.startswith("https://"):
            bot.reply_to(msg, "❌ الرابط يجب أن يبدأ بـ https://")
            return
        btn_name = state.get("btn_name", "Button")
        otp_buttons = load_otp_buttons()
        otp_buttons.append({"name": btn_name, "url": btn_url})
        save_otp_buttons(otp_buttons)
        del user_states[user_id]
        bot.reply_to(msg, f"✅ تم إضافة الزر بنجاح!\n\n📝 الاسم: <b>{btn_name}</b>\n🔗 الرابط: {btn_url}", parse_mode="HTML")
    
    elif action == "otp_btn_edit_name":
        btn_idx = state.get("btn_idx", 0)
        new_name = msg.text.strip()
        if len(new_name) < 1:
            bot.reply_to(msg, "❌ اسم الزر قصير جداً!")
            return
        otp_buttons = load_otp_buttons()
        if btn_idx < len(otp_buttons):
            otp_buttons[btn_idx]["name"] = new_name
            save_otp_buttons(otp_buttons)
            del user_states[user_id]
            bot.reply_to(msg, f"✅ تم تحديث اسم الزر إلى: <b>{new_name}</b>", parse_mode="HTML")
        else:
            bot.reply_to(msg, "❌ الزر غير موجود!")
            del user_states[user_id]
    
    elif action == "otp_btn_edit_url":
        btn_idx = state.get("btn_idx", 0)
        new_url = msg.text.strip()
        if not new_url.startswith("https://"):
            bot.reply_to(msg, "❌ الرابط يجب أن يبدأ بـ https://")
            return
        otp_buttons = load_otp_buttons()
        if btn_idx < len(otp_buttons):
            otp_buttons[btn_idx]["url"] = new_url
            save_otp_buttons(otp_buttons)
            del user_states[user_id]
            bot.reply_to(msg, f"✅ تم تحديث رابط الزر إلى:\n🔗 {new_url}", parse_mode="HTML")
        else:
            bot.reply_to(msg, "❌ الزر غير موجود!")
            del user_states[user_id]
    
    elif action == "withdraw_amount":
        lang = get_user_language(user_id)
        raw = (msg.text or "").strip() if msg.content_type == "text" else ""
        for _a, _b in zip("٠١٢٣٤٥٦٧٨٩", "0123456789"):
            raw = raw.replace(_a, _b)
        raw = raw.replace("٫", ".").replace(",", ".").replace("٬", "").replace("$", "").replace(" ", "")
        try:
            amount_in = round(float(raw), 4)
            if not math.isfinite(amount_in):
                raise ValueError
        except Exception:
            bot.reply_to(msg, "❌ ابعت المبلغ أرقام بس، مثال: 2.5" if lang == "ar" else "❌ Send the amount as a number, e.g. 2.5",
                         reply_markup=_wd_cancel_markup(lang))
            return
        balance_in = get_user_referral_data(user_id).get("balance", 0.0)
        min_in = float(load_referral_settings().get("min_withdrawal", 0.5))
        if balance_in < min_in:
            bot.reply_to(msg, f"❌ رصيدك أقل من الحد الأدنى (${min_in:.2f})" if lang == "ar" else f"❌ Your balance is below the minimum (${min_in:.2f})")
            del user_states[user_id]
            return
        if amount_in < min_in:
            bot.reply_to(msg, f"❌ أقل مبلغ للسحب ${min_in:.2f}" if lang == "ar" else f"❌ Minimum withdrawal is ${min_in:.2f}",
                         reply_markup=_wd_cancel_markup(lang))
            return
        if amount_in > balance_in + 1e-9:
            bot.reply_to(msg, f"❌ المبلغ أكبر من رصيدك (${balance_in:.4f})" if lang == "ar" else f"❌ Amount is higher than your balance (${balance_in:.4f})",
                         reply_markup=_wd_cancel_markup(lang))
            return
        _m = load_withdrawal_methods().get(state.get("method_key"), {})
        _prompt = _m.get(f"details_{lang}", _m.get("details_en", "Account details"))
        user_states[user_id] = {"action": "withdraw_details", "method": state.get("method"),
                                "method_key": state.get("method_key"), "amount": amount_in}
        if lang == "ar":
            txt = (f"💵 المبلغ: <b>${amount_in:.2f}</b>\n"
                   f"💳 الوسيلة: <b>{html.escape(str(state.get('method')))}</b>\n\n"
                   f"📝 أرسل <b>{html.escape(_prompt)}</b> الخاص بك:")
        else:
            txt = (f"💵 Amount: <b>${amount_in:.2f}</b>\n"
                   f"💳 Method: <b>{html.escape(str(state.get('method')))}</b>\n\n"
                   f"📝 Send your <b>{html.escape(_prompt)}</b>:")
        bot.send_message(msg.chat.id, txt, parse_mode="HTML", reply_markup=_wd_cancel_markup(lang))
        return

    elif action == "withdraw_details":
        method = state.get("method", "Unknown")
        method_key = state.get("method_key", "unknown")
        details = msg.text.strip() if msg.content_type == "text" and msg.text else ""
        lang = get_user_language(user_id)
        
        if len(details) < 5:
            msg_text = "❌ التفاصيل غير صحيحة!" if lang == "ar" else "❌ Invalid details!"
            bot.reply_to(msg, msg_text)
            return
        
        referral_data = get_user_referral_data(user_id)
        balance = referral_data.get("balance", 0.0)
        settings = load_referral_settings()
        min_withdrawal = settings.get("min_withdrawal", 0.5)
        
        amount = state.get("amount")
        amount = round(float(amount), 4) if amount is not None else balance
        if amount < min_withdrawal or amount > balance + 1e-9:
            msg_text = f"❌ رصيدك غير كافي! الحد الأدنى: ${min_withdrawal}" if lang == "ar" else f"❌ Insufficient balance! Minimum: ${min_withdrawal}"
            bot.reply_to(msg, msg_text)
            del user_states[user_id]
            return
        
        global REFERRALS
        REFERRALS = load_referrals()
        REFERRALS[str(user_id)]["balance"] = max(0.0, round(balance - amount, 8))
        save_referrals(REFERRALS)
        
        request_id = str(uuid.uuid4())[:8]
        request_username = getattr(msg.from_user, "username", None) or ""
        request_full_name = " ".join(
            part for part in (
                getattr(msg.from_user, "first_name", "") or "",
                getattr(msg.from_user, "last_name", "") or ""
            ) if part
        ) or "غير متاح"
        details_html = html.escape(details)
        method_html = html.escape(str(method))
        withdrawal_request = {
            "id": request_id,
            "user_id": user_id,
            "username": request_username,
            "full_name": request_full_name,
            "amount": amount,
            "method": method,
            "method_key": method_key,
            "details": details,
            "date": datetime.now().strftime('%Y-%m-%d %H:%M'),
            "status": "pending"
        }
        
        requests_list = load_withdrawal_requests()
        requests_list.append(withdrawal_request)
        save_withdrawal_requests(requests_list)
        
        del user_states[user_id]
        
        if lang == "ar":
            bot.reply_to(
                msg,
                f"✅ <b>تم إرسال طلب السحب!</b>\n\n"
                f"🆔 رقم الطلب: <code>{request_id}</code>\n"
                f"💵 المبلغ: <b>${amount:.2f}</b>\n"
                f"📝 الطريقة: {method_html}\n"
                f"📋 التفاصيل: <code>{details_html}</code>\n\n"
                f"<tg-emoji emoji-id='6113844439292054570'>⏳</tg-emoji> <b>الحالة:</b> قيد المعالجة\n"
                f"سيتم إشعارك عند الموافقة أو الرفض.",
                parse_mode="HTML"
            )
        else:
            bot.reply_to(
                msg,
                f"✅ <b>Withdrawal request submitted!</b>\n\n"
                f"🆔 Request ID: <code>{request_id}</code>\n"
                f"💵 Amount: <b>${amount:.2f}</b>\n"
                f"📝 Method: {method_html}\n"
                f"📋 Details: <code>{details_html}</code>\n\n"
                f"<tg-emoji emoji-id='6113844439292054570'>⏳</tg-emoji> <b>Status:</b> Processing\n"
                f"You will be notified when approved or rejected.",
                parse_mode="HTML"
            )
        
        admin_markup = InlineKeyboardMarkup(row_width=2)
        admin_markup.add(
            InlineKeyboardButton("✅ تأكيد الدفع", callback_data=f"wd_approve_{request_id}"),
            InlineKeyboardButton("❌ رفض", callback_data=f"wd_reject_{request_id}")
        )
        
        user_data_for_admin = USERS.get(str(user_id), {})
        user_referral_for_admin = get_user_referral_data(user_id)
        
        admin_join_date = user_data_for_admin.get("join_date", "غير محدد")
        admin_total_codes = user_referral_for_admin.get("codes_received", 0)   # الأكواد اللي وصلته فعلاً
        admin_total_referrals = len(user_referral_for_admin.get("referrals", []))
        admin_active_referrals = user_referral_for_admin.get("active_referrals", 0)
        admin_total_earned = user_referral_for_admin.get("total_earned", 0.0)
        username_html = html.escape(request_username.lstrip("@") or "غير متاح")
        full_name_html = html.escape(request_full_name)
        
        admin_notification = (
            f"📋 <b>طلب سحب جديد!</b>\n\n"
            f"🆔 رقم الطلب: <code>{request_id}</code>\n"
            f"━━━━━━━━━━━━━━━━\n"
            f"👤 <b>بيانات المستخدم:</b>\n"
            f"├ 🆔 ID: <code>{user_id}</code>\n"
            f"├ الاسم: {full_name_html}\n"
            f"├ يوزر الحساب: @{username_html}\n"
            f"├ 📅 تاريخ الانضمام: {admin_join_date}\n"
            f"├ 📊 إجمالي الأكواد: {admin_total_codes}\n"
            f"├ 👥 إجمالي الإحالات: {admin_total_referrals}\n"
            f"├ ✅ إحالات نشطة: {admin_active_referrals}\n"
            f"└ 💰 إجمالي الأرباح: ${admin_total_earned:.2f}\n\n"
            f"━━━━━━━━━━━━━━━━\n"
            f"💳 <b>تفاصيل السحب:</b>\n"
            f"├ 💵 المبلغ: <b>${amount:.2f}</b>\n"
            f"├ 📝 الطريقة: {method_html}\n"
            f"└ 📋 المحفظة / التفاصيل: <code>{details_html}</code>\n\n"
            f"⏳ الحالة: قيد الانتظار"
        )
        
        _wd_sent = 0
        for admin_id in ADMINS:
            try:
                bot.send_message(
                    admin_id,
                    admin_notification,
                    parse_mode="HTML",
                    reply_markup=admin_markup
                )
                _wd_sent += 1
            except Exception as _ae:
                print(f"⚠️ إشعار طلب السحب {request_id} للأدمن {admin_id} فشل: {_ae}")
        if not _wd_sent:
            print(f"❌ طلب السحب {request_id} اتحفظ بس ماوصلش إشعار لأي أدمن (شوف لوحة الإدارة ← طلبات السحب)")
    

    elif action == "set_sub_image":
        url = msg.text.strip() if msg.content_type == "text" else ""
        # Check if it's a valid image URL
        valid_exts = [".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp"]
        if not url.startswith("https://") or not any(e in url.lower() for e in valid_exts + ["image", "photo", "img", "pic"]):
            bot.reply_to(msg, "❌ الرابط غير صحيح! يجب أن يبدأ بـ https:// ويكون رابط صورة صحيح.")
            return
        # Test if image loads
        try:
            test_msg = bot.send_photo(msg.chat.id, url, caption="✅ <b>تم التحقق من الصورة!</b>\n\nالصورة ستظهر مع رسالة الاشتراك الإجباري.", parse_mode="HTML")
            save_subscription_image({"image_url": url})
            del user_states[user_id]
        except Exception as e:
            bot.reply_to(msg, f"❌ فشل تحميل الصورة: {e}\n\nتأكد من صحة الرابط.")
        return

    elif action == "set_sub_msg_text":
        # Accept any message content type including ones with special telegram reactions
        new_msg_text = msg.html_text if hasattr(msg, 'html_text') and msg.html_text else (msg.text or "")
        if not new_msg_text or len(new_msg_text) < 5:
            bot.reply_to(msg, "❌ الرسالة قصيرة جداً!")
            return
        
        markup = InlineKeyboardMarkup(row_width=1)
        markup.add(InlineKeyboardButton("✅ تأكيد تعيين الرسالة", callback_data="confirm_sub_msg"))
        markup.add(InlineKeyboardButton("❌ إلغاء", callback_data="admin"))
        
        user_states[user_id]["pending_sub_msg"] = new_msg_text
        user_states[user_id]["action"] = "confirm_sub_msg"
        
        bot.reply_to(msg, "📋 هذه هي الرسالة الجديدة — تأكيد التعيين؟", reply_markup=markup)
        return

    elif action == "set_sub_btn_text":
        new_btn_text = msg.text.strip() if msg.content_type == "text" else ""
        if not new_btn_text or len(new_btn_text) < 1:
            bot.reply_to(msg, "❌ الاسم قصير جداً!")
            return
        settings = load_subscription_settings()
        settings["button_text"] = new_btn_text
        save_subscription_settings(settings)
        del user_states[user_id]
        bot.reply_to(msg, f"✅ <b>تم تغيير اسم الزر إلى:</b> {new_btn_text}", parse_mode="HTML")
        return

    elif action == "set_otp_message_template":
        new_template = (
            msg.html_text if hasattr(msg, "html_text") and msg.html_text
            else (msg.text or "")
        )
        if not new_template.strip() or len(new_template) > 4000:
            bot.reply_to(msg, "❌ النص فارغ أو أطول من الحد المسموح (4000 حرف).")
            return
        settings = load_bot_settings()
        settings["otp_extra_template"] = new_template
        save_bot_settings(settings)
        del user_states[user_id]
        bot.reply_to(
            msg,
            "✅ تم حفظ النص الإضافي.\n"
            "فعّل زر <b>الإضافة مفعلة</b> من إعدادات رسالة الكود حتى يظهر للمستخدمين.",
            parse_mode="HTML"
        )
        return

    elif action == "change_site_api_token":
        site_key = state.get("site_key")
        account_id = state.get("account_id")
        new_token = msg.text.strip()
        if not new_token:
            bot.reply_to(msg, "❌ الرابط لا يمكن أن يكون فارغاً!")
            return
        account_found = False
        token_field = "api_token"   # IVASMS بتقرا الـ Token من api_token
        for account in get_site_accounts(site_key):
            if account.get("id") == account_id:
                account[token_field] = new_token
                account_found = True
                break
        if account_found:
            save_settings(SETTINGS)
            del user_states[user_id]
            bot.reply_to(
                msg,
                f"✅ <b>تم تحديث API Token - {SETTINGS[site_key]['name']}</b>\n\n"
                f"🔐 تم حفظ المفتاح وبدء استخدامه في الدورة القادمة.",
                parse_mode="HTML",
            )
        else:
            bot.reply_to(msg, "❌ الحساب غير موجود!")

    elif action == "change_site_username":
        site_key = state.get("site_key")
        account_id = state.get("account_id")
        new_username = msg.text.strip()
        
        accounts = get_site_accounts(site_key)
        account_found = False
        
        for idx, acc in enumerate(accounts):
            if acc.get("id") == account_id:
                accounts[idx]["username"] = new_username
                account_found = True
                
                break
        
        if account_found:
            SETTINGS[site_key]["accounts"] = accounts
            save_settings(SETTINGS)
            
            del user_states[user_id]
            site_name = SETTINGS[site_key]["name"]
            bot.reply_to(
                msg,
                f"✅ <b>تم تحديث اليوزر - {site_name}</b>\n\n"
                f"👤 اليوزر الجديد: <code>{new_username}</code>",
                parse_mode="HTML"
            )
        else:
            bot.reply_to(msg, "❌ الحساب غير موجود!")
    
    elif action == "change_site_password":
        site_key = state.get("site_key")
        account_id = state.get("account_id")
        new_password = msg.text.strip()
        
        accounts = get_site_accounts(site_key)
        account_found = False
        
        for idx, acc in enumerate(accounts):
            if acc.get("id") == account_id:
                accounts[idx]["password"] = new_password
                account_found = True
                
                break
        
        if account_found:
            SETTINGS[site_key]["accounts"] = accounts
            save_settings(SETTINGS)
            
            del user_states[user_id]
            site_name = SETTINGS[site_key]["name"]
            bot.reply_to(
                msg,
                f"✅ <b>تم تحديث الباسورد - {site_name}</b>\n\n"
                f"🔑 تم حفظ كلمة المرور الجديدة",
                parse_mode="HTML"
            )
        else:
            bot.reply_to(msg, "❌ الحساب غير موجود!")
    
    elif action == "add_account_username":
        site_key = state.get("site_key")
        site_name = SETTINGS[site_key]["name"]
        new_username = msg.text.strip()
        
        if not new_username:
            bot.reply_to(msg, "❌ اسم المستخدم لا يمكن أن يكون فارغاً!")
            return
        
        if False:
            user_states[user_id] = {
                "action": "add_account_password",
                "site_key": site_key,
                "username": new_username
            }
            bot.reply_to(
                msg,
                f"➕ <b>إضافة حساب جديد - {site_name}</b>\n\n"
                f"✅ اليوزر: <code>{new_username}</code>\n\n"
                f"📝 الخطوة 2/3: أرسل كلمة المرور (Password):",
                parse_mode="HTML"
            )
        else:
            user_states[user_id] = {
                "action": "add_account_password",
                "site_key": site_key,
                "username": new_username
            }
            bot.reply_to(
                msg,
                f"➕ <b>إضافة حساب جديد - {site_name}</b>\n\n"
                f"✅ اليوزر: <code>{new_username}</code>\n\n"
                f"📝 الخطوة 2/2: أرسل كلمة المرور (Password):",
                parse_mode="HTML"
            )
    
    elif action == "add_account_password":
        site_key = state.get("site_key")
        site_name = SETTINGS[site_key]["name"]
        username = state.get("username")
        password = msg.text.strip()
        
        if not password:
            bot.reply_to(msg, "❌ كلمة المرور لا يمكن أن تكون فارغة!")
            return
        
        if SETTINGS.get(site_key, {}).get("api_mode"):   # IVASMS → محتاجة API Token
            user_states[user_id] = {
                "action": "add_account_api_key",
                "site_key": site_key,
                "username": username,
                "password": password
            }
            bot.reply_to(
                msg,
                f"➕ <b>إضافة حساب جديد - {site_name}</b>\n\n"
                f"✅ اليوزر: <code>{username}</code>\n"
                f"✅ الباسورد: <code>{password}</code>\n\n"
                f"📝 الخطوة 3/3: أرسل مفتاح API (API Key)\n"
                f"<i>أو أرسل - للتخطي</i>:",
                parse_mode="HTML"
            )
            return
        
        new_account = add_account(site_key, username, password)
        
        if new_account:
            del user_states[user_id]
            
            if SETTINGS[site_key]["enabled"]:
                thread = Thread(target=start_monitoring_for_account, args=(site_key, new_account), daemon=True)
                thread.start()
                print(f"🚀 بدء مراقبة فورية للحساب الجديد: {username} ({site_name})")
                
                bot.reply_to(
                    msg,
                    f"✅ <b>تم إضافة الحساب بنجاح - {site_name}</b>\n\n"
                    f"👤 اليوزر: <code>{username}</code>\n"
                    f"🔑 الباسورد: <code>{password}</code>\n"
                    f"🆔 ID: <code>{new_account['id'][:8]}...</code>\n\n"
                    f"🚀 <b>تم بدء المراقبة فوراً!</b>",
                    parse_mode="HTML"
                )
            else:
                bot.reply_to(
                    msg,
                    f"✅ <b>تم إضافة الحساب بنجاح - {site_name}</b>\n\n"
                    f"👤 اليوزر: <code>{username}</code>\n"
                    f"🔑 الباسورد: <code>{password}</code>\n"
                    f"🆔 ID: <code>{new_account['id'][:8]}...</code>\n\n"
                    f"⚠️ الموقع غير مفعل حالياً",
                    parse_mode="HTML"
                )
        else:
            bot.reply_to(msg, "❌ فشل إضافة الحساب!")
    
    elif action == "add_account_api_key":
        site_key = state.get("site_key")
        site_name = SETTINGS[site_key]["name"]
        username = state.get("username")
        password = state.get("password")
        api_key = msg.text.strip()
        
        if not api_key:
            bot.reply_to(msg, "❌ مفتاح API لا يمكن أن يكون فارغاً!")
            return
        
        new_account = add_account(site_key, username, password)
        
        if new_account:
            token_field = "api_token"   # IVASMS بتقرا الـ Token من api_token
            for idx, acc in enumerate(SETTINGS[site_key]["accounts"]):
                if acc["id"] == new_account["id"]:
                    SETTINGS[site_key]["accounts"][idx][token_field] = api_key
                    save_settings(SETTINGS)
                    break
            
            del user_states[user_id]
            
            if SETTINGS[site_key]["enabled"]:
                new_account[token_field] = api_key
                thread = Thread(target=start_monitoring_for_account, args=(site_key, new_account), daemon=True)
                thread.start()
                print(f"🚀 بدء مراقبة فورية للحساب الجديد: {username} ({site_name})")
                
                bot.reply_to(
                    msg,
                    f"✅ <b>تم إضافة الحساب بنجاح - {site_name}</b>\n\n"
                    f"👤 اليوزر: <code>{username}</code>\n"
                    f"🔑 الباسورد: <code>{password}</code>\n"
                    f"🔐 مفتاح API: <code>{api_key[:10]}...</code>\n"
                    f"🆔 ID: <code>{new_account['id'][:8]}...</code>\n\n"
                    f"🚀 <b>تم بدء المراقبة فوراً!</b>",
                    parse_mode="HTML"
                )
            else:
                bot.reply_to(
                    msg,
                    f"✅ <b>تم إضافة الحساب بنجاح - {site_name}</b>\n\n"
                    f"👤 اليوزر: <code>{username}</code>\n"
                    f"🔑 الباسورد: <code>{password}</code>\n"
                    f"🔐 مفتاح API: <code>{api_key[:10]}...</code>\n"
                    f"🆔 ID: <code>{new_account['id'][:8]}...</code>\n\n"
                    f"⚠️ الموقع غير مفعل حالياً",
                    parse_mode="HTML"
                )
        else:
            bot.reply_to(msg, "❌ فشل إضافة الحساب!")
    
    elif action == "change_site_interval":
        site_key = state.get("site_key")
        
        try:
            new_interval = int(msg.text.strip())
            
            if new_interval < 1 or new_interval > 300:
                bot.reply_to(msg, "❌ الفترة يجب أن تكون بين 1 و 300 ثانية!")
                return
            
            SETTINGS[site_key]["check_interval"] = new_interval
            save_settings(SETTINGS)
            
            
            del user_states[user_id]
            site_name = SETTINGS[site_key]["name"]
            bot.reply_to(
                msg,
                f"✅ <b>تم تحديث فترة البحث - {site_name}</b>\n\n"
                f"⏱ الفترة الجديدة: {new_interval} ثانية\n\n"
                f"⚠️ سيتم تطبيق التغيير في الدورة القادمة",
                parse_mode="HTML"
            )
        except ValueError:
            bot.reply_to(msg, "❌ يرجى إدخال رقم صحيح!")
    
    elif action == "change_site_timeout":
        site_key = state.get("site_key")
        
        try:
            new_timeout = int(msg.text.strip())
            
            if new_timeout < 5 or new_timeout > 300:
                bot.reply_to(msg, "❌ وقت الانتظار يجب أن يكون بين 5 و 300 ثانية!")
                return
            
            SETTINGS[site_key]["timeout"] = new_timeout
            save_settings(SETTINGS)
            
            
            del user_states[user_id]
            site_name = SETTINGS[site_key]["name"]
            bot.reply_to(
                msg,
                f"✅ <b>تم تحديث وقت الانتظار - {site_name}</b>\n\n"
                f"⏳ الوقت الجديد: {new_timeout} ثانية",
                parse_mode="HTML"
            )
        except ValueError:
            bot.reply_to(msg, "❌ يرجى إدخال رقم صحيح!")
    
    elif action == "add_group":
        try:
            group_id = int(msg.text.strip())
            
            try:
                chat = bot.get_chat(group_id)
                admins = bot.get_chat_administrators(group_id)
                
                bot_is_admin = False
                for admin in admins:
                    if admin.user.id == bot.get_me().id:
                        bot_is_admin = True
                        break
                
                if not bot_is_admin:
                    bot.reply_to(msg, "❌ البوت ليس admin في هذا الجروب!")
                    return
                
                if group_id in GROUPS:
                    bot.reply_to(msg, "⚠️ هذا الجروب مضاف بالفعل!")
                    return
                
                GROUPS.append(group_id)
                save_groups()
                del user_states[user_id]
                
                bot.reply_to(
                    msg,
                    f"✅ <b>تم إضافة الجروب بنجاح!</b>\n\n"
                    f"📱 الاسم: <b>{chat.title}</b>\n"
                    f"🆔 ID: <code>{group_id}</code>",
                    parse_mode="HTML"
                )
            except Exception as e:
                bot.reply_to(msg, f"❌ خطأ: {e}\n\nتأكد أن:\n• البوت admin في الجروب\n• ID الجروب صحيح")
        except ValueError:
            bot.reply_to(msg, "❌ ID غير صحيح!")
    
    elif action == "remove_group":
        try:
            group_id = int(msg.text.strip())
            
            if group_id in GROUPS:
                GROUPS.remove(group_id)
                save_groups()
                del user_states[user_id]
                bot.reply_to(msg, f"✅ تم حذف الجروب!\n\nID: <code>{group_id}</code>", parse_mode="HTML")
            else:
                bot.reply_to(msg, "❌ الجروب غير موجود!")
        except ValueError:
            bot.reply_to(msg, "❌ ID غير صحيح!")
    
    elif user_id in broadcast_state:
        state = broadcast_state[user_id]
        broadcast_type = state.get("type")
        step = state.get("step")
        
        if step != "waiting_message":
            return
        
        saved_msg = {
            "content_type": msg.content_type,
            "chat_id": msg.chat.id,
            "message_id": msg.message_id
        }
        
        if msg.content_type == "text":
            saved_msg["text"] = msg.text
            saved_msg["has_entities"] = bool(msg.entities)
        elif msg.content_type == "photo":
            saved_msg["file_id"] = msg.photo[-1].file_id
            saved_msg["caption"] = msg.caption
        elif msg.content_type == "video":
            saved_msg["file_id"] = msg.video.file_id
            saved_msg["caption"] = msg.caption
        elif msg.content_type == "document":
            saved_msg["file_id"] = msg.document.file_id
            saved_msg["caption"] = msg.caption
        elif msg.content_type == "audio":
            saved_msg["file_id"] = msg.audio.file_id
            saved_msg["caption"] = msg.caption
        elif msg.content_type == "voice":
            saved_msg["file_id"] = msg.voice.file_id
            saved_msg["caption"] = msg.caption
        elif msg.content_type == "sticker":
            saved_msg["file_id"] = msg.sticker.file_id
        
        broadcast_state[user_id]["message"] = saved_msg
        broadcast_state[user_id]["step"] = "confirm"
        
        if broadcast_type == "forward":
            broadcast_label = "📤 إعادة توجيه للمستخدمين"
        else:
            broadcast_label = "📣 مستخدمي البوت الرئيسي"
        
        markup = InlineKeyboardMarkup(row_width=2)
        markup.add(
            InlineKeyboardButton("✅ تأكيد الإرسال", callback_data="confirm_broadcast"),
            InlineKeyboardButton(" إلغاء", callback_data="cancel_broadcast", icon_custom_emoji_id="5321334093126842469")
        )
        
        bot.reply_to(
            msg,
            f"📣 <b>تأكيد الإذاعة</b>\n\n"
            f"📍 الوجهة: {broadcast_label}\n"
            f"📝 نوع الرسالة: {msg.content_type}\n\n"
            f"⚠️ هل أنت متأكد من إرسال هذه الرسالة؟",
            parse_mode="HTML",
            reply_markup=markup
        )
    

def generate_user_bot_id(user_id):
    import hashlib
    seed = hashlib.md5(str(user_id).encode()).hexdigest()
    chars = "ABCDEFGHJKLMNPQRSTUVWXYZabcdefghjkmnpqrstuvwxyz23456789"
    part1 = chars[int(seed[0:2], 16) % len(chars)].upper()
    num   = int(seed[2:5], 16) % 900 + 100
    part2 = chars[int(seed[5:7], 16) % len(chars)].lower()
    num2  = int(seed[7], 16)
    return f"{part1}{num}{part2}{num2}"

def get_user_bot_id(user_id):
    uid_str = str(user_id)
    if uid_str in USERS:
        if "bot_uid" not in USERS[uid_str]:
            USERS[uid_str]["bot_uid"] = generate_user_bot_id(user_id)
            save_users()
        return USERS[uid_str]["bot_uid"]
    return generate_user_bot_id(user_id)

def normalize_number(number):

    if not number:
        return ""

    cleaned = re.sub(r'\D', '', str(number))
    return cleaned


def send_otp_to_user(number, otp_message, full_number, group_message=None, otp_code=None, sms_text=None, service_name=None):
    normalized_incoming = normalize_number(number)
    dedup_key = f"{normalized_incoming}:{otp_code}"

    # منع الكود المكرر للمستخدم
    user_dedup = getattr(send_otp_to_user, "_user_sent_keys", set())
    if dedup_key in user_dedup:
        print(f"⚠️ Duplicate user OTP skipped: {dedup_key}")
        # نبعته للجروب فقط
        _send_to_groups_only(number, sms_text, service_name, otp_code, group_message, dedup_key)
        return []
    user_dedup.add(dedup_key)
    if len(user_dedup) > 1000:
        user_dedup.clear()
    send_otp_to_user._user_sent_keys = user_dedup

    sent_to_users = []
    users_copy = dict(USERS)
    for user_id_str, user_data in users_copy.items():
        selected_num = user_data.get("selected_number")
        all_selected = user_data.get("selected_numbers", [])
        
        nums_to_check = []
        if selected_num:
            nums_to_check.append(selected_num)
        for n in all_selected:
            if n and n not in nums_to_check:
                nums_to_check.append(n)
        
        if not nums_to_check:
            continue

        matched = False
        matched_number = None
        for chk in nums_to_check:
            n_chk = normalize_number(chk)
            if (normalized_incoming == n_chk or
                normalized_incoming.endswith(n_chk) or
                n_chk.endswith(normalized_incoming) or
                full_number == chk):
                matched = True
                matched_number = chk
                break

        # Fix: if matched block must be OUTSIDE the inner for loop
        if matched:
            # ✅ تسجيل الرقم كـ "محروق" فور استقبال كود له
            try:
                mark_number_burned(matched_number or number)
            except Exception as _be:
                print(f"⚠️ خطأ في تسجيل الرقم المحروق: {_be}")
            try:
                user_lang = USERS.get(user_id_str, {}).get("language", "en")
                bot_uid = USERS.get(user_id_str, {}).get("bot_uid", get_user_bot_id(int(user_id_str)))
                user_lang_val = USERS.get(user_id_str, {}).get("language", "en")

                # اربط مكافأة التفعيل بسعر الدولة التي اختارها المستخدم.
                _selected_country_id = user_data.get("selected_country") or user_data.get("country")
                _selected_country_info = COUNTRIES.get(_selected_country_id, {}) if _selected_country_id else {}
                _reward_val = get_country_activation_reward(_selected_country_info)

                # جلب رصيد المستخدم الحالي (قبل الإضافة) + إضافة الـ reward
                try:
                    _ref_data = load_referrals()
                    _u_key = str(user_id_str)
                    _old_balance = _ref_data.get(_u_key, {}).get("balance", 0.0)
                    _new_balance = _old_balance + _reward_val
                except Exception:
                    _new_balance = _reward_val

                # Build user message
                user_msg = format_otp_message_v2(
                    number, sms_text or "", service_name or "[📱]",
                    otp_code, is_group=False, bot_uid=bot_uid, user_lang=user_lang_val,
                    reward=_reward_val, balance=_new_balance
                )
                user_msg = add_optional_otp_extra(
                    user_msg, number, otp_code, sms_text, service_name
                )
                # المكافأة + الرصيد + باقي على السحب (للشكل القديم الاحتياطي)
                try:
                    user_msg += (
                        f"\n\n<tg-emoji emoji-id='5273806972871787310'>✅</tg-emoji> <b>Added:</b> {_money(_reward_val)}"
                        f"\n<tg-emoji emoji-id='5409048419211682843'>💵</tg-emoji> <b>Balance:</b> {_money(_new_balance)}"
                        f"\n<tg-emoji emoji-id='5472250091332993630'>💳</tg-emoji> <b>{_wd_label(user_lang_val)}:</b> "
                        f"{_wd_value(_new_balance, user_lang_val)}"
                    )
                except Exception:
                    pass

                # بناء زرار النسخ
                copy_markup = None
                if otp_code and str(otp_code).strip() not in ("N/A", "----", "", "None"):
                    otp_clean = str(otp_code).replace("-", "").replace(" ", "")
                    mid = len(otp_clean) // 2
                    otp_display = f"{otp_clean[:mid]}-{otp_clean[mid:]}" if mid > 0 else otp_clean
                    copy_markup = InlineKeyboardMarkup(row_width=1)
                    # جلب أزرار القناة والبانل
                    _otp_btns = load_otp_buttons()
                    _ch_name = _otp_btns[0]["name"] if len(_otp_btns) > 0 else "CHANNEL"
                    _ch_url  = _otp_btns[0]["url"]  if len(_otp_btns) > 0 else "https://t.me/+amGUHQ2ABNZmYjlk"
                    _pn_name = _otp_btns[1]["name"] if len(_otp_btns) > 1 else "PANEL"
                    _pn_url  = _otp_btns[1]["url"]  if len(_otp_btns) > 1 else "https://t.me/ELFAR_3ON_SMS_BOT"
                    try:
                        # زر نسخ الكود - أزرق (primary)
                        copy_markup.add(InlineKeyboardButton(
                            text=f"🔑 {otp_display}",
                            copy_text=CopyTextButton(text=otp_clean),
                            icon_custom_emoji_id="5208575460551710333",
                            style="primary"
                        ))
                    except:
                        copy_markup.add(InlineKeyboardButton(
                            text=f"🔑 {otp_display}",
                            callback_data=f"copy_{otp_clean}"
                        ))
                    # صف ثاني: زر البوت (أخضر) + زر القناة (أحمر)
                    try:
                        copy_markup.row(
                            InlineKeyboardButton(
                                text=_pn_name,
                                url=_pn_url,
                                icon_custom_emoji_id="5861680977994060034",
                                style="success"
                            ),
                            InlineKeyboardButton(
                                text=_ch_name,
                                url=_ch_url,
                                icon_custom_emoji_id="5936067938955039275",
                                style="danger"
                            )
                        )
                    except:
                        copy_markup.add(InlineKeyboardButton(text=_pn_name, url=_pn_url))
                        copy_markup.add(InlineKeyboardButton(text=_ch_name, url=_ch_url))

                # 🆕 الشكل الجديد (Rich) — ولو فشل يرجع للشكل القديم
                _rich_ok = False
                try:
                    send_user_otp_rich(
                        int(user_id_str), number, sms_text or "", service_name or "[📱]",
                        otp_code, _reward_val, _new_balance, user_lang_val
                    )
                    _rich_ok = True
                except Exception as _rich_err:
                    print(f"⚠️ رسالة المستخدم الجديدة فشلت ({_rich_err}) → الشكل القديم")
                if not _rich_ok:
                    # رسالة واحدة: الرقم + المبلغ + زرار النسخ تحتها مباشرة
                    bot.send_message(
                        int(user_id_str),
                        user_msg,
                        parse_mode="HTML",
                        reply_markup=copy_markup
                    )
                sent_to_users.append(user_id_str)
                
                if user_id_str in USERS:
                    USERS[user_id_str]["reserved_at"] = time.time()   # وصله كود → المدة تبدأ من جديد
                    USERS[user_id_str]["activations"] = USERS[user_id_str].get("activations", 0) + 1
                    # Store OTP in history
                    hist = USERS[user_id_str].get("otp_history", [])
                    if otp_code and otp_code != "N/A":
                        hist.append(f"{otp_code} | +{str(number)[:8]}.. | {datetime.now().strftime('%H:%M')}")
                        USERS[user_id_str]["otp_history"] = hist[-50:]
                    save_users()
                
                # Delete matched number from file permanently
                if matched_number:
                    cid = user_data.get("selected_country","")
                    if cid:
                        remove_single_number_from_file(cid, matched_number)
                        if user_id_str in USERS:
                            disp = [x for x in USERS[user_id_str].get("display_numbers",[]) if x != matched_number]
                            USERS[user_id_str]["display_numbers"] = disp
                            sel_nums = [x for x in USERS[user_id_str].get("selected_numbers",[]) if x != matched_number]
                            USERS[user_id_str]["selected_numbers"] = sel_nums
                            if USERS[user_id_str].get("selected_number") == matched_number:
                                USERS[user_id_str]["selected_number"] = sel_nums[0] if sel_nums else None
                            save_users()

                try:
                    add_code_bonus(int(user_id_str), activation_reward=_reward_val)
                except Exception as bonus_err:
                    print(f"⚠️ Bonus error {user_id_str}: {bonus_err}")
            except Exception as e:
                print(f"❌ Send error {user_id_str}: {str(e)}")

    update_statistics()
    
    # ── تسجيل في Live Traffic ────────────────────────────────────────────────
    try:
        _country_for_traffic = None
        try:
            import phonenumbers as _pn
            _parsed = _pn.parse("+" + str(number).lstrip("+"))
            from phonenumbers import geocoder as _pgeo
            _country_for_traffic = _pgeo.description_for_number(_parsed, "en") or "Unknown"
        except Exception:
            _country_for_traffic = "Unknown"
        _platform_for_traffic = "Unknown"
        if sent_to_users:
            _platform_for_traffic = USERS.get(sent_to_users[0], {}).get("platform", "Unknown") or "Unknown"
        log_live_traffic(number, _country_for_traffic, _platform_for_traffic)
    except Exception as _lt_err:
        print(f"⚠️ live traffic log error: {_lt_err}")
    # ────────────────────────────────────────────────────────────────────────
    
    # Find uid of matched user for group message
    matched_uid = ""
    matched_tg_id = ""
    if sent_to_users:
        matched_uid = USERS.get(sent_to_users[0], {}).get("bot_uid", "")
        if not matched_uid:
            try:
                matched_uid = get_user_bot_id(int(sent_to_users[0]))
            except:
                matched_uid = generate_user_bot_id(abs(hash(str(number))) % (10**9))
        matched_tg_id = sent_to_users[0]
    elif number:
        # كود وصل من غير مستخدم → prefix مخمن من الرقم
        matched_uid = generate_user_bot_id(abs(hash(str(number))) % (10**9))

    # Group message with deduplication
    otp_user_lang = None
    if sent_to_users:
        otp_user_lang = USERS.get(sent_to_users[0], {}).get("language", "en")

    _mv_num = None
    _grp_otp = otp_code
    if group_message:
        msg_to_group = group_message
    elif sms_text is not None and service_name is not None:
        _grp_r = format_otp_message_v2(number, sms_text, service_name, otp_code, is_group=True, bot_uid=matched_uid, tg_user_id=matched_tg_id)
        if isinstance(_grp_r, tuple) and len(_grp_r) == 3:
            msg_to_group, _mv_num, _grp_otp = _grp_r
        elif isinstance(_grp_r, tuple):
            msg_to_group, _mv_num = _grp_r
        else:
            msg_to_group = _grp_r
    else:
        _grp_r = format_otp_message_v2(number, "", "[📱]", otp_code, is_group=True, bot_uid=matched_uid, tg_user_id=matched_tg_id)
        if isinstance(_grp_r, tuple) and len(_grp_r) == 3:
            msg_to_group, _mv_num, _grp_otp = _grp_r
        elif isinstance(_grp_r, tuple):
            msg_to_group, _mv_num = _grp_r
        else:
            msg_to_group = _grp_r
    
    group_keyboard = create_group_otp_keyboard(otp_code=_grp_otp, mv_number=_mv_num)
    sent_groups = set()
    
    # Check if we already sent this exact code to group recently (dedup)
    recent_group_keys = getattr(send_otp_to_user, "_recent_group_keys", set())
    if dedup_key in recent_group_keys:
        print(f"⚠️ Duplicate group message skipped: {dedup_key}")
        return sent_to_users
    recent_group_keys.add(dedup_key)
    # Keep set small
    if len(recent_group_keys) > 500:
        recent_group_keys.clear()
    send_otp_to_user._recent_group_keys = recent_group_keys
    
    if OTP_GROUP and OTP_GROUP not in sent_groups:
        try:
            _send_group_otp(OTP_GROUP, msg_to_group, group_keyboard, number, sms_text, service_name, otp_code)
            sent_groups.add(OTP_GROUP)
        except Exception as e:
            print(f"❌ Group send error: {str(e)}")
    
    if not GROUPS and os.path.exists(GROUPS_FILE):
        try:
            with open(GROUPS_FILE, "r") as f:
                loaded_groups = json.load(f)
                for g in loaded_groups:
                    if g not in GROUPS:
                        GROUPS.append(g)
        except:
            pass

    for gid in list(GROUPS):
        if gid not in sent_groups:
            try:
                _send_group_otp(gid, msg_to_group, group_keyboard, number, sms_text, service_name, otp_code)
                sent_groups.add(gid)
            except Exception as e:
                print(f"❌ Group {gid} send error: {str(e)}")
    
    return sent_to_users


def _send_to_groups_only(number, sms_text, service_name, otp_code, group_message=None, dedup_key=""):
    """إرسال للجروب فقط"""
    # نستخدم نفس set اللي بتستخدمه send_otp_to_user لمنع الإرسال المزدوج
    recent = getattr(send_otp_to_user, "_recent_group_keys", set())
    if dedup_key in recent:
        return
    recent.add(dedup_key)
    if len(recent) > 500:
        recent.clear()
    send_otp_to_user._recent_group_keys = recent

    # دور على صاحب الرقم عشان تجيب Prefix بتاعه
    normalized_inc = normalize_number(number)
    owner_uid = ""
    for uid_str, udata in dict(USERS).items():
        nums = []
        if udata.get("selected_number"):
            nums.append(udata["selected_number"])
        nums += udata.get("selected_numbers", [])
        for n in nums:
            if normalize_number(n) == normalized_inc or normalized_inc.endswith(normalize_number(n)) or normalize_number(n).endswith(normalized_inc):
                owner_uid = udata.get("bot_uid", get_user_bot_id(int(uid_str)))
                break
        if owner_uid:
            break
    # لو مفيش صاحب → prefix مخمن من الرقم
    if not owner_uid:
        owner_uid = generate_user_bot_id(abs(hash(str(number))) % (10**9))

    _mv_num2 = None
    _grp_otp2 = otp_code
    if group_message:
        msg_to_group = group_message
    else:
        _grp_r2 = format_otp_message_v2(number, sms_text or "", service_name or "[📱]", otp_code, is_group=True, bot_uid=owner_uid)
        if isinstance(_grp_r2, tuple) and len(_grp_r2) == 3:
            msg_to_group, _mv_num2, _grp_otp2 = _grp_r2
        elif isinstance(_grp_r2, tuple):
            msg_to_group, _mv_num2 = _grp_r2
        else:
            msg_to_group = _grp_r2
    group_keyboard = create_group_otp_keyboard(otp_code=_grp_otp2, mv_number=_mv_num2)
    sent_groups = set()
    if OTP_GROUP and OTP_GROUP not in sent_groups:
        try:
            _send_group_otp(OTP_GROUP, msg_to_group, group_keyboard, number, sms_text, service_name, otp_code)
            sent_groups.add(OTP_GROUP)
        except Exception as e:
            print(f"❌ Group send error: {e}")
    for gid in list(GROUPS):
        if gid not in sent_groups:
            try:
                _send_group_otp(gid, msg_to_group, group_keyboard, number, sms_text, service_name, otp_code)
                sent_groups.add(gid)
            except Exception as e:
                print(f"❌ Group send error {gid}: {e}")


def print_monitoring_box(site_name, username, status_icon, status_text):
    box_width = 45
    box = f"\n╔{'═' * box_width}\n  📍 {site_name}  •  👤 {username}\n  {status_icon} {status_text}\n╚{'═' * box_width}"
    print(box)


def start_monitoring_for_account(site_key, account):
    """البوت شغال على لوحة IVASMS بس (عن طريق API)"""
    if site_key not in ONLY_PANELS:
        print(f"⚠️ لوحة مش مدعومة: {site_key}")
        return
    sms_loop_for_api_account(site_key, account)


# getnumber handler is defined earlier at line 5111

@bot.callback_query_handler(func=lambda call: call.data.startswith("direct_country_"))
def direct_country_callback(call):
    user_id = call.from_user.id
    lang = get_user_language(user_id)
    channels = check_subscription(user_id)

    if channels:
        bot.answer_callback_query(call.id, "❌ Subscribe first!", show_alert=True)
        return
    cid = call.data.replace("direct_country_","")
    info = COUNTRIES.get(cid,{})
    if not info:
        bot.answer_callback_query(call.id, "❌ Not found!", show_alert=True)
        return
    platforms = info.get("platforms",[])
    if len(platforms) > 1:
        SVC = {"WhatsApp":"5138693920284214322","Facebook":"5323261730283863478","Telegram":"5136828508613379215","Instagram":"6055534429978238683","Twitter":"5330337435500951363","TikTok":"5327982530702359565","Discord":"5325612636467903082","Gmail":"5303416490295304868","Apple":"5947405256752107961"}
        flag = info.get("flag","🌍")
        mu = InlineKeyboardMarkup(row_width=2)
        for p in platforms:
            eid = SVC.get(p,"5138693920284214322")
            try: mu.add(InlineKeyboardButton(f" {p}", callback_data=f"cplt_{cid}|{p}", icon_custom_emoji_id=eid))
            except: mu.add(InlineKeyboardButton(f"📱 {p}", callback_data=f"cplt_{cid}|{p}"))
        try: mu.add(make_back_button("Back", "back_to_countries"))
        except: mu.add(InlineKeyboardButton("◀", callback_data="back_to_countries"))
        title = f"📱 {flag} Выберите сервис:" if lang=="ru" else f"📱 {flag} Choose platform:"
        bot.answer_callback_query(call.id)
        try: bot.edit_message_text(title, call.message.chat.id, call.message.message_id, parse_mode="HTML", reply_markup=mu)
        except: bot.send_message(call.message.chat.id, title, parse_mode="HTML", reply_markup=mu)
        return
    bot.answer_callback_query(call.id)
    # حفظ المنصة الأولى للدولة في بيانات المستخدم
    if platforms:
        plt = platforms[0] if platforms[0] != "General" else None
        if plt:
            USERS.setdefault(str(user_id), {})["platform"] = plt
            save_users()
    _assign_number(call.message, user_id, cid, lang)

@bot.callback_query_handler(func=lambda call: call.data.startswith("cplt_"))
def country_platform_callback(call):
    user_id = call.from_user.id
    lang = get_user_language(user_id)
    raw = call.data[5:]  # يشيل "cplt_"
    plt_name = None
    if "|" in raw:
        cid = raw.split("|", 1)[0]   # format جديد: cplt_{cid}|{platform}
        plt_name = raw.split("|", 1)[1]
    else:
        cid = raw.rsplit("_", 1)[0]  # format قديم للتوافق
    # حفظ المنصة في بيانات المستخدم
    if plt_name:
        USERS.setdefault(str(user_id), {})["platform"] = plt_name
        save_users()
    bot.answer_callback_query(call.id)
    _assign_number(call.message, user_id, cid, lang)


@bot.callback_query_handler(func=lambda call: call.data.startswith("show_plt_countries_"))
def show_plt_countries_callback(call):
    user_id = call.from_user.id
    channels = check_subscription(user_id)
    if channels:
        bot.answer_callback_query(call.id, "❌ Subscribe first!", show_alert=True)
        return
    plt_name = call.data.replace("show_plt_countries_", "")
    lang = get_user_language(user_id)

    # بناء أزرار الدول لهذه المنصة — دولة واحدة في كل صف
    markup = InlineKeyboardMarkup(row_width=1)
    plt_btns = []
    btn_index = 0
    for cid, info in COUNTRIES.items():
        if plt_name not in info.get("platforms", []):
            continue
        flag = info.get("flag", "🌍")
        dname = info.get("display_name", cid)
        code = info.get("code", "")
        count = info.get("numbers_count", 0)
        fname = info.get("file", "")
        if count == 0 and fname and os.path.exists(fname):
            try:
                with open(fname, "r", encoding="utf-8") as _f:
                    count = sum(1 for l in _f if l.strip())
            except: pass
        if count == 0 and not fname:
            continue  # إخفاء الدول الفارغة
        flag_eid = extract_tg_emoji_id(flag)
        color = get_country_btn_color(cid)
        # لو مفيش color محدد، تبادل بين أخضر وأزرق تلقائياً
        if not color:
            color = "success" if btn_index % 2 == 0 else "primary"
        btn_index += 1
        label = (
            f"{dname} - ({count}) - | "
            f"{format_activation_price(get_country_activation_reward(info))}/OTP"
        )
        btn_text = f" {label}" if flag_eid else f"{extract_plain_emoji(flag)} {label}"
        try:
            _cb = f"plt_assign_{plt_name}|{cid}"
            if len(_cb.encode()) > 64:
                _cb = f"pla|{plt_name[:10]}|{cid[:10]}"
            kw = {"callback_data": _cb}
            if flag_eid: kw["icon_custom_emoji_id"] = flag_eid
            if color in ("success", "primary", "danger"): kw["style"] = color
            plt_btns.append(InlineKeyboardButton(btn_text, **kw))
        except:
            _cb = f"plt_assign_{plt_name}|{cid}"
            if len(_cb.encode()) > 64:
                _cb = f"pla|{plt_name[:10]}|{cid[:10]}"
            plt_btns.append(InlineKeyboardButton(f"{extract_plain_emoji(flag)} {label}", callback_data=_cb))

    if not plt_btns:
        bot.answer_callback_query(call.id, "❌ No numbers available for this platform!", show_alert=True)
        return

    # إضافة كل دولة في صف مستقل بشكل صريح
    for button in plt_btns:
        markup.add(button)

    # زر رجوع للمنصات
    back_txt = tr(user_id, "back_srv")
    try:
        markup.add(InlineKeyboardButton(back_txt, callback_data="back_to_countries",
                                        icon_custom_emoji_id="5321334093126842469", **_xc_style("back_services")))
    except:
        markup.add(InlineKeyboardButton(back_txt, callback_data="back_to_countries"))

    # Header: "اختر الدولة لـ WhatsApp" / "Choose country for WhatsApp"
    _plt_emoji_ids = {
        "whatsapp":  "5138693920284214322",
        "facebook":  "5323261730283863478",
        "telegram":  "5136828508613379215",
        "instagram": "6055534429978238683",
        "twitter":   "5330337435500951363",
        "tiktok":    "5327982530702359565",
        "discord":   "5325612636467903082",
        "gmail":     "5303416490295304868",
        "imo":       "6300798614725727117",
        "apple":     "5947405256752107961",
        "snapchat":  "5373026167722876724",
        "viber":     "5282843764451195532",
    }
    _header_eid = _plt_emoji_ids.get(plt_name.lower(), "5138693920284214322")
    txt = f"<b>{tr(user_id, 'cty_for')}</b> {platform_label_html(plt_name)}"

    bot.answer_callback_query(call.id)

    # 🆕 الشكل الجديد: العنوان + أزرار الدول جوه الرسالة
    _globe = "<tg-emoji emoji-id='5204382305455467942'>🌍</tg-emoji>"
    if send_rich_menu(call.message.chat.id, f"{_globe} {txt}", markup, call.message):
        return

    try:
        bot.edit_message_text(
            txt,
            call.message.chat.id,
            call.message.message_id,
            parse_mode="HTML",
            reply_markup=markup
        )
    except:
        bot.send_message(
            call.message.chat.id,
            txt,
            parse_mode="HTML",
            reply_markup=markup
        )

@bot.callback_query_handler(func=lambda call: call.data.startswith("plt_assign_") or call.data.startswith("pla|"))
def plt_assign_callback(call):
    """Handle country selection from platform screen — saves platform before assigning number"""
    user_id = call.from_user.id
    lang = get_user_language(user_id)
    channels = check_subscription(user_id)
    if channels:
        bot.answer_callback_query(call.id, "❌ Subscribe first!", show_alert=True)
        return

    # دعم الـ format القصير pla|plt_short|cid_short
    if call.data.startswith("pla|"):
        parts = call.data.split("|")
        if len(parts) < 3:
            bot.answer_callback_query(call.id, "❌ Invalid selection!", show_alert=True)
            return
        plt_short, cid_short = parts[1], parts[2]
        # إيجاد المنصة الكاملة
        platforms = load_platforms()
        plt_name = next((p for p in platforms if p[:10] == plt_short), plt_short)
        # إيجاد الـ cid الكامل
        cid = next((c for c in COUNTRIES if c[:10] == cid_short), cid_short)
    else:
        # format الأصلي: plt_assign_{plt_name}|{cid}
        raw = call.data[len("plt_assign_"):]
        if "|" not in raw:
            bot.answer_callback_query(call.id, "❌ Invalid selection!", show_alert=True)
            return
        plt_name, cid = raw.split("|", 1)

    if cid not in COUNTRIES:
        bot.answer_callback_query(call.id, ml(user_id, "country_not_found"), show_alert=True)
        return
    # حفظ المنصة في بيانات المستخدم قبل إعطاء الرقم
    USERS.setdefault(str(user_id), {})
    USERS[str(user_id)]["platform"] = plt_name
    save_users()
    bot.answer_callback_query(call.id)
    _assign_number(call.message, user_id, cid, lang)

@bot.callback_query_handler(func=lambda call: call.data == "back_to_countries")
def back_to_countries_cb(call):
    user_id = call.from_user.id
    lang = get_user_language(user_id)
    bot.answer_callback_query(call.id)

    # دايماً ارجع لقائمة المنصات الرئيسية
    if not send_platform_menu(call.message.chat.id, user_id, call.message):
        bot.answer_callback_query(call.id, "❌ No countries available!", show_alert=True)

@bot.callback_query_handler(func=lambda call: call.data == "back_to_platforms")
def back_to_platforms_cb(call):
    """الرجوع لقائمة المنصات"""
    user_id = call.from_user.id
    bot.answer_callback_query(call.id)
    if not send_platform_menu(call.message.chat.id, user_id, call.message):
        bot.send_message(call.message.chat.id, get_welcome_text(user_id), parse_mode="HTML", reply_markup=get_main_reply_keyboard(user_id))

# قاموس لتتبع آخر وقت تغيير الرقم لكل مستخدم (غير مستخدم)

@bot.callback_query_handler(func=lambda call: call.data.startswith("direct_reroll_"))
def direct_reroll_cb(call):
    user_id = call.from_user.id
    lang = get_user_language(user_id)
    cid = call.data.replace("direct_reroll_","")
    bot.answer_callback_query(call.id)
    _assign_number(call.message, user_id, cid, lang)

def _na_plt_picker_markup(selected):
    platforms = list(load_platforms().keys())
    markup = InlineKeyboardMarkup(row_width=2)
    btns = []
    for i, name in enumerate(platforms):
        on = name in selected
        label = ("✅ " if on else "") + name
        kw = {"callback_data": f"na_tog_plt_{i}"}
        eid = platform_emoji_id(name)
        if eid:
            kw["icon_custom_emoji_id"] = eid
        if on:
            kw["style"] = "success"
        try:
            btns.append(InlineKeyboardButton(label, **kw))
        except Exception:
            btns.append(InlineKeyboardButton(label, callback_data=f"na_tog_plt_{i}"))
    for i in range(0, len(btns), 2):
        markup.row(*btns[i:i + 2])
    try:
        markup.add(InlineKeyboardButton("☑️ اختيار الكل", callback_data="na_plt_all"))
        markup.add(InlineKeyboardButton(f"✅ متابعة ({len(selected)})", callback_data="na_plt_done", style="success"))
        markup.add(InlineKeyboardButton("❌ إلغاء", callback_data="admin", style="danger"))
    except Exception:
        markup.add(InlineKeyboardButton(f"✅ متابعة ({len(selected)})", callback_data="na_plt_done"))
        markup.add(InlineKeyboardButton("❌ إلغاء", callback_data="admin"))
    return markup

def _na_refresh_picker(call, selected):
    try:
        bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id,
                                      reply_markup=_na_plt_picker_markup(selected))
    except Exception:
        pass

@bot.callback_query_handler(func=lambda call: call.data.startswith("na_tog_plt_"))
def na_tog_plt_callback(call):
    user_id = call.from_user.id
    if not is_admin(user_id):
        return
    if user_id not in user_states:
        bot.answer_callback_query(call.id, "❌ Session expired!", show_alert=True)
        return
    names = list(load_platforms().keys())
    try:
        name = names[int(call.data.replace("na_tog_plt_", ""))]
    except Exception:
        bot.answer_callback_query(call.id, "❌ المنصة مش موجودة", show_alert=True)
        return
    sel = list(user_states[user_id].get("na_selected_plts") or [])
    if name in sel:
        sel.remove(name)
    else:
        sel.append(name)
    user_states[user_id]["na_selected_plts"] = sel
    bot.answer_callback_query(call.id)
    _na_refresh_picker(call, sel)

@bot.callback_query_handler(func=lambda call: call.data == "na_plt_all")
def na_plt_all_callback(call):
    user_id = call.from_user.id
    if not is_admin(user_id):
        return
    if user_id not in user_states:
        bot.answer_callback_query(call.id, "❌ Session expired!", show_alert=True)
        return
    names = list(load_platforms().keys())
    cur = list(user_states[user_id].get("na_selected_plts") or [])
    sel = [] if len(cur) == len(names) else names
    user_states[user_id]["na_selected_plts"] = sel
    bot.answer_callback_query(call.id)
    _na_refresh_picker(call, sel)

@bot.callback_query_handler(func=lambda call: call.data == "na_plt_done")
def na_plt_done_callback(call):
    user_id = call.from_user.id
    if not is_admin(user_id):
        return
    if user_id not in user_states:
        bot.answer_callback_query(call.id, "❌ Session expired!", show_alert=True)
        return
    sel = list(user_states[user_id].get("na_selected_plts") or [])
    if not sel:
        bot.answer_callback_query(call.id, "❌ اختار منصة واحدة على الأقل", show_alert=True)
        return
    user_states[user_id]["selected_platform"] = sel[0]
    user_states[user_id]["action"] = "na_add_country_server"
    bot.answer_callback_query(call.id)
    markup = _build_server_markup("na_add_country_srv")
    txt = f"✅ المنصات: <b>{html.escape(', '.join(sel))}</b>\n\n🖥️ <b>اختر السيرفر:</b>"
    try:
        bot.edit_message_text(txt, call.message.chat.id, call.message.message_id, parse_mode="HTML", reply_markup=markup)
    except Exception:
        bot.send_message(call.message.chat.id, txt, parse_mode="HTML", reply_markup=markup)

def _ask_platform_or_server(chat_id, user_id, state):
    """After country name: ask which platform (or server if no platforms)"""
    import json as _j
    platforms = load_platforms()
    country_name = get_country_file_label_from_state(state)
    num_cleaned = state.get("num_cleaned", 0)
    
    if platforms:
        # اختيار أكتر من منصة (تفعيل/إلغاء بالضغط) ثم متابعة
        user_states[user_id]["na_selected_plts"] = []
        bot.send_message(chat_id,
            f"✅ الاسم: <b>{country_name}</b> | الأرقام: <b>{num_cleaned}</b>\n\n"
            f"📱 <b>اختر المنصات اللي الدولة دي هتشتغل عليها</b> (تقدر تختار أكتر من منصة):\n"
            f"<i>دوس على المنصة لتفعيلها أو إلغائها، وبعدين اضغط متابعة</i>",
            parse_mode="HTML", reply_markup=_na_plt_picker_markup([]))
    else:
        # لو مفيش منصات → يسأل عن السيرفر مباشرة
        markup = _build_server_markup("na_add_country_srv")
        bot.send_message(chat_id,
            f"✅ الاسم: <b>{country_name}</b> | الأرقام: <b>{num_cleaned}</b>\n\n"
            f"🖥️ <b>اختر السيرفر:</b>\n<i>لو عايز تضيف منصات أضفها أولاً من لوحة الأدمن</i>",
            parse_mode="HTML", reply_markup=markup)
        user_states[user_id]["action"] = "na_add_country_server"

def _build_server_markup(prefix):
    """Build the server picker from every panel currently configured in SETTINGS."""
    markup = InlineKeyboardMarkup(row_width=2)
    buttons = []
    for site_key, site_config in SETTINGS.items():
        if not isinstance(site_config, dict):
            continue
        callback_data = f"{prefix}_{site_key}"
        # Telegram limits callback_data to 64 UTF-8 bytes.
        if len(callback_data.encode("utf-8")) > 64:
            continue
        site_name = str(site_config.get("name") or site_key).strip()
        buttons.append(
            InlineKeyboardButton(
                f"📡 {site_name[:42]}",
                callback_data=callback_data
            )
        )
    for index in range(0, len(buttons), 2):
        markup.add(*buttons[index:index + 2])
    markup.add(InlineKeyboardButton("❌ إلغاء", callback_data="admin"))
    return markup


def _assign_number(msg_obj, user_id, cid, lang):
    info = COUNTRIES.get(cid, {})
    flag = info.get("flag", "🌍")
    cc   = info.get("code", "")
    fname = info.get("file", "")

    # تحميل الأرقام من الملف
    all_nums = []
    if fname and os.path.exists(fname):
        try:
            with open(fname, "r", encoding="utf-8") as fh:
                all_nums = [l.strip() for l in fh if l.strip()]
        except: pass

    if not all_nums:
        bot.send_message(msg_obj.chat.id, "❌ No numbers available!")
        return

    # استبعاد الأرقام القديمة عند تغيير الرقم لنفس الدولة
    old_display = USERS.get(str(user_id), {}).get("display_numbers", [])
    old_cid     = USERS.get(str(user_id), {}).get("selected_country", "")
    if old_display and old_cid == cid:
        old_set  = set(str(n).strip() for n in old_display)
        all_nums = [n for n in all_nums if n not in old_set]

    # اختيار 4 أرقام
    pick_count = min(4, len(all_nums))
    if pick_count == 0:
        bot.send_message(msg_obj.chat.id, "❌ No numbers available!")
        return

    display_numbers = random.sample(all_nums, pick_count)
    selected = display_numbers[0]

    USERS.setdefault(str(user_id), {})
    # حفظ المنصة: لو مش محفوظة مسبقاً، خذها من بيانات الدولة
    current_platform = USERS[str(user_id)].get("platform", "")
    country_platforms = info.get("platforms", [])
    if not current_platform and country_platforms:
        current_platform = country_platforms[0]
    USERS[str(user_id)].update({
        "selected_country": cid,
        "selected_number":  selected,
        "selected_numbers": display_numbers,
        "display_numbers":  display_numbers,
        "flag": flag,
        "platform": current_platform,
        "reserved_at": time.time(),   # ⏰ بداية مدة الحجز
    })
    cu = USERS[str(user_id)].get("countries_used", [])
    if cid not in cu: cu.append(cid)
    USERS[str(user_id)]["countries_used"]    = cu
    USERS[str(user_id)]["last_seen"]         = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    USERS[str(user_id)]["activations"]       = USERS[str(user_id)].get("activations", 0) + 1
    USERS[str(user_id)]["numbers_received"]  = USERS[str(user_id)].get("numbers_received", 0) + pick_count
    save_users()

    lang_a      = get_user_language(user_id)
    links       = load_button_links()
    flag_eid_a  = extract_tg_emoji_id(flag)
    plain_flag_a = extract_plain_emoji(flag)

    # ══════════════════════════════════════════════
    # ترجمات حسب اللغة
    # ══════════════════════════════════════════════
    # اسم الدولة: نستخدم display_name بدل cid لتجنب ظهور _86abe4 وما شابهه
    _country_name_display = info.get("display_name", cid)

    if lang_a == "ar":
        header = (
            f"{flag} <b>{_country_name_display} Number Assigned:</b>\n"
            f"╭───────────────╮\n"
            f"│    <tg-emoji emoji-id='5451732530048802485'>⏳</tg-emoji> <b>في انتظار الكود...</b>\n"
            f"╰───────────────╯"
        )
        cn_text   = "تغيير الرقم"
        cc_text   = "تغيير الدولة"
        otp_text  = "جروب OTP"
    elif lang_a == "bn":
        header = (
            f"{flag} <b>{_country_name_display} Number Assigned:</b>\n"
            f"╭───────────────╮\n"
            f"│    <tg-emoji emoji-id='5451732530048802485'>⏳</tg-emoji> <b>OTP-এর জন্য অপেক্ষা করছি...</b>\n"
            f"╰───────────────╯"
        )
        cn_text   = "নম্বর পরিবর্তন"
        cc_text   = "দেশ পরিবর্তন"
        otp_text  = "OTP গ্রুপ"
    elif lang_a == "id":
        header = (
            f"{flag} <b>{_country_name_display} Number Assigned:</b>\n"
            f"╭───────────────╮\n"
            f"│    <tg-emoji emoji-id='5451732530048802485'>⏳</tg-emoji> <b>Menunggu OTP...</b>\n"
            f"╰───────────────╯"
        )
        cn_text   = "Ganti Nomor"
        cc_text   = "Ganti Negara"
        otp_text  = "Grup OTP"
    elif lang_a == "hi":
        header = (
            f"{flag} <b>{_country_name_display} Number Assigned:</b>\n"
            f"╭───────────────╮\n"
            f"│    <tg-emoji emoji-id='5451732530048802485'>⏳</tg-emoji> <b>OTP का इंतज़ार है...</b>\n"
            f"╰───────────────╯"
        )
        cn_text   = "नंबर बदलें"
        cc_text   = "देश बदलें"
        otp_text  = "OTP ग्रुप"
    elif lang_a == "ur":
        header = (
            f"{flag} <b>{_country_name_display} Number Assigned:</b>\n"
            f"╭───────────────╮\n"
            f"│    <tg-emoji emoji-id='5451732530048802485'>⏳</tg-emoji> <b>OTP کا انتظار ہے...</b>\n"
            f"╰───────────────╯"
        )
        cn_text   = "نمبر تبدیل کریں"
        cc_text   = "ملک تبدیل کریں"
        otp_text  = "OTP گروپ"
    elif lang_a == "es":
        header = (
            f"{flag} <b>{_country_name_display} Number Assigned:</b>\n"
            f"╭───────────────╮\n"
            f"│    <tg-emoji emoji-id='5451732530048802485'>⏳</tg-emoji> <b>Esperando OTP...</b>\n"
            f"╰───────────────╯"
        )
        cn_text   = "Cambiar Número"
        cc_text   = "Cambiar País"
        otp_text  = "Grupo OTP"
    else:
        header = (
            f"{flag} <b>{_country_name_display} Number Assigned:</b>\n"
            f"╭───────────────╮\n"
            f"│    <tg-emoji emoji-id='5451732530048802485'>⏳</tg-emoji> <b>Waiting for OTP...</b>\n"
            f"╰───────────────╯"
        )
        cn_text   = "Change Number"
        cc_text   = "Change Country"
        otp_text  = "OTP Group"

    # 🆕 الشكل الجديد (Rich) — لو فشل نكمل بالقديم تحت
    if send_numbers_menu(msg_obj, user_id, cid, display_numbers, lang_a):
        return

    mu = InlineKeyboardMarkup(row_width=1)

    # ══════════════════════════════════════════════
    # أيقونة المنصة المختارة للأزرار
    # ══════════════════════════════════════════════
    PLATFORM_ICON_IDS = {
        "WhatsApp":  "5138693920284214322",
        "Facebook":  "5323261730283863478",
        "Telegram":  "5136828508613379215",
        "Instagram": "6055534429978238683",
        "Twitter":   "5330337435500951363",
        "TikTok":    "5327982530702359565",
        "Discord":   "5325612636467903082",
        "Gmail":     "5303416490295304868",
    }
    user_platform = USERS.get(str(user_id), {}).get("platform", "")
    copy_btn_icon = PLATFORM_ICON_IDS.get(user_platform, flag_eid_a if flag_eid_a else "5323261730283863478")

    # ══════════════════════════════════════════════
    # أزرار الأرقام — نسخ — بأيقونة المنصة — لون أزرق
    # ══════════════════════════════════════════════
    for num in display_numbers:
        dn = f"+{num.lstrip('+').lstrip()}"
        try:
            mu.add(InlineKeyboardButton(
                text=f" {dn}",
                copy_text=CopyTextButton(text=dn),
                icon_custom_emoji_id=copy_btn_icon,
                style="primary"
            ))
        except:
            mu.add(InlineKeyboardButton(f"{plain_flag_a} {dn}", callback_data=f"pick_num_{num}"))

    # تغيير الرقم — أحمر | تغيير الدولة — أخضر — في صف واحد
    try:
        mu.row(
            InlineKeyboardButton(
                text=cn_text,
                callback_data=f"direct_reroll_{cid}",
                icon_custom_emoji_id="6006071074041632583",
                style="danger"
            ),
            InlineKeyboardButton(
                text=cc_text,
                callback_data="back_to_countries",
                icon_custom_emoji_id="5447410659077661506",
                style="success"
            )
        )
    except:
        mu.add(InlineKeyboardButton(cn_text, callback_data=f"direct_reroll_{cid}"))
        mu.add(InlineKeyboardButton(cc_text, callback_data="back_to_countries"))

    # جروب OTP — أزرق — صف لوحده
    try:
        mu.add(InlineKeyboardButton(
            text=otp_text,
            url="https://t.me/+amGUHQ2ABNZmYjlk",
            icon_custom_emoji_id="5458603043203327669",
            style="primary"
        ))
    except:
        mu.add(InlineKeyboardButton(otp_text, url="https://t.me/+amGUHQ2ABNZmYjlk"))

    try:
        bot.edit_message_text(header, msg_obj.chat.id, msg_obj.message_id, parse_mode="HTML", reply_markup=mu)
    except:
        bot.send_message(msg_obj.chat.id, header, parse_mode="HTML", reply_markup=mu)

# ════ Admin: ألوان + أماكن + منصات ════
@bot.callback_query_handler(func=lambda call: call.data == "admin_country_colors")
def admin_colors_cb(call):
    if not is_admin(call.from_user.id): return
    mu = InlineKeyboardMarkup(row_width=2)
    try:
        mu.add(
            InlineKeyboardButton("🌍 ألوان الدول", callback_data="admin_color_countries"),
            InlineKeyboardButton("📱 ألوان المنصات", callback_data="admin_color_platforms")
        )
        mu.add(make_back_button("رجوع للوحة", "admin"))
    except:
        mu.add(InlineKeyboardButton("🌍 دول", callback_data="admin_color_countries"))
        mu.add(InlineKeyboardButton("📱 منصات", callback_data="admin_color_platforms"))
    bot.answer_callback_query(call.id)
    bot.send_message(call.message.chat.id, "🎨 <b>هتلون أيه؟</b>", parse_mode="HTML", reply_markup=mu)

@bot.callback_query_handler(func=lambda call: call.data == "admin_color_countries")
def admin_color_countries_cb(call):
    if not is_admin(call.from_user.id): return
    mu = InlineKeyboardMarkup(row_width=3)
    try:
        mu.add(InlineKeyboardButton("🟢 أخضر",callback_data="colact_success"), InlineKeyboardButton("🔴 أحمر",callback_data="colact_danger"), InlineKeyboardButton("🔵 أزرق",callback_data="colact_primary"))
        mu.add(InlineKeyboardButton("⬜ شفاف",callback_data="colact_none"))
        mu.add(make_back_button("رجوع", "admin_country_colors"))
    except: mu.add(InlineKeyboardButton("🎨 اختر",callback_data="colact_success"))
    bot.answer_callback_query(call.id)
    bot.send_message(call.message.chat.id,"🎨 <b>اختر لون أزرار الدول:</b>",parse_mode="HTML",reply_markup=mu)

@bot.callback_query_handler(func=lambda call: call.data == "admin_color_platforms")
def admin_color_platforms_cb(call):
    if not is_admin(call.from_user.id): return
    # أولاً: اختار المنصة اللي عايز تلونها
    platforms = load_platforms()
    if not platforms:
        bot.answer_callback_query(call.id, "❌ لا توجد منصات مضافة!", show_alert=True)
        return
    mu = InlineKeyboardMarkup(row_width=2)
    for pname in platforms.keys():
        mu.add(InlineKeyboardButton(f"📱 {pname}", callback_data=f"plt_pick_color_{pname}"))
    mu.add(InlineKeyboardButton("🌐 تلوين الكل", callback_data="plt_color_all"))
    try: mu.add(make_back_button("رجوع", "admin_country_colors"))
    except: mu.add(InlineKeyboardButton("◀",callback_data="admin_country_colors"))
    bot.answer_callback_query(call.id)
    bot.send_message(call.message.chat.id,"🎨 <b>اختر المنصة التي تريد تلوينها:</b>",parse_mode="HTML",reply_markup=mu)

@bot.callback_query_handler(func=lambda call: call.data.startswith("plt_pick_color_"))
def plt_pick_color_name_cb(call):
    if not is_admin(call.from_user.id): return
    pname = call.data.replace("plt_pick_color_", "")
    mu = InlineKeyboardMarkup(row_width=3)
    try:
        mu.add(InlineKeyboardButton("🟢 أخضر",callback_data=f"plt_color_one_{pname}_success"),
               InlineKeyboardButton("🔴 أحمر",callback_data=f"plt_color_one_{pname}_danger"),
               InlineKeyboardButton("🔵 أزرق",callback_data=f"plt_color_one_{pname}_primary"))
        mu.add(InlineKeyboardButton("⬜ شفاف",callback_data=f"plt_color_one_{pname}_none"))
    except: pass
    try: mu.add(make_back_button("رجوع", "admin_color_platforms"))
    except: mu.add(InlineKeyboardButton("◀",callback_data="admin_color_platforms"))
    bot.answer_callback_query(call.id)
    bot.send_message(call.message.chat.id,f"🎨 <b>اختر لون زر المنصة: {pname}</b>",parse_mode="HTML",reply_markup=mu)

@bot.callback_query_handler(func=lambda call: call.data.startswith("plt_color_one_"))
def plt_color_one_cb(call):
    if not is_admin(call.from_user.id): return
    # format: plt_color_one_<pname>_<color>
    data = call.data.replace("plt_color_one_", "")
    # color is last part after last _
    parts = data.rsplit("_", 1)
    if len(parts) < 2:
        bot.answer_callback_query(call.id, "❌ خطأ!", show_alert=True)
        return
    pname, color = parts[0], parts[1]
    s = load_bot_settings()
    s.setdefault("platform_colors", {})[pname] = color
    save_bot_settings(s)
    names = {"success":"أخضر","danger":"أحمر","primary":"أزرق","none":"شفاف"}
    bot.answer_callback_query(call.id, f"✅ تم تلوين {pname}: {names.get(color,color)}", show_alert=True)

@bot.callback_query_handler(func=lambda call: call.data == "plt_color_all")
def plt_color_all_cb(call):
    if not is_admin(call.from_user.id): return
    mu = InlineKeyboardMarkup(row_width=3)
    try:
        mu.add(InlineKeyboardButton("🟢 أخضر",callback_data="plt_color_success"),
               InlineKeyboardButton("🔴 أحمر",callback_data="plt_color_danger"),
               InlineKeyboardButton("🔵 أزرق",callback_data="plt_color_primary"))
        mu.add(InlineKeyboardButton("⬜ شفاف",callback_data="plt_color_none"))
        mu.add(make_back_button("رجوع", "admin_color_platforms"))
    except: mu.add(InlineKeyboardButton("🎨 اختر",callback_data="plt_color_success"))
    bot.answer_callback_query(call.id)
    bot.send_message(call.message.chat.id,"🎨 <b>اختر لون كل أزرار المنصات:</b>",parse_mode="HTML",reply_markup=mu)

@bot.callback_query_handler(func=lambda call: call.data.startswith("plt_color_"))
def plt_color_cb(call):
    if not is_admin(call.from_user.id): return
    color = call.data.replace("plt_color_", "")
    s = load_bot_settings()
    s["platform_btn_color"] = color
    save_bot_settings(s)
    names={"success":"أخضر","danger":"أحمر","primary":"أزرق","none":"شفاف"}
    bot.answer_callback_query(call.id, f"✅ لون المنصات: {names.get(color,color)}", show_alert=True)

@bot.callback_query_handler(func=lambda call: call.data.startswith("colact_"))
def colact_cb(call):
    if not is_admin(call.from_user.id): return
    color = call.data[7:]
    mu = InlineKeyboardMarkup(row_width=2)
    mu.add(InlineKeyboardButton("🌍 Color All", callback_data=f"colall_{color}"))
    for cid, info in COUNTRIES.items():
        flag = info.get("flag", "🌍")
        name = info.get("display_name", cid)
        plain_flag = extract_plain_emoji(flag)
        eid = extract_tg_emoji_id(flag)
        btn_text = f" {name}" if eid else f"{plain_flag} {name}"
        try:
            kw = {"callback_data": f"colone_{cid}_{color}"}
            if eid: kw["icon_custom_emoji_id"] = eid
            mu.add(InlineKeyboardButton(btn_text, **kw))
        except:
            mu.add(InlineKeyboardButton(f"{plain_flag} {name}", callback_data=f"colone_{cid}_{color}"))
    try: mu.add(make_back_button("Back", "admin_country_colors"))
    except: mu.add(InlineKeyboardButton("◀", callback_data="admin_country_colors"))
    names = {"success": "Green", "danger": "Red", "primary": "Blue", "none": "Transparent"}
    bot.answer_callback_query(call.id)
    bot.send_message(call.message.chat.id, f"🎨 Color: <b>{names.get(color, color)}</b>\nChoose a country to color or all:", parse_mode="HTML", reply_markup=mu)

@bot.callback_query_handler(func=lambda call: call.data.startswith("colall_"))
def colall_cb(call):
    if not is_admin(call.from_user.id): return
    color = call.data[7:]
    s = load_bot_settings(); s["country_btn_color"]=color; s["country_colors"]={}; save_bot_settings(s)
    bot.answer_callback_query(call.id,"✅ تم تلوين الكل!",show_alert=True)

@bot.callback_query_handler(func=lambda call: call.data.startswith("colone_"))
def colone_cb(call):
    if not is_admin(call.from_user.id): return
    parts = call.data[7:].rsplit("_",1); cid,color=parts[0],parts[1]
    s = load_bot_settings(); s.setdefault("country_colors",{})[cid]=color; save_bot_settings(s)
    bot.answer_callback_query(call.id,"✅ تم!",show_alert=True)

@bot.callback_query_handler(func=lambda call: call.data == "admin_btn_layout")
def admin_layout_cb(call):
    if not is_admin(call.from_user.id): return
    mu = InlineKeyboardMarkup(row_width=2)
    try:
        mu.add(
            InlineKeyboardButton("📱 أزرار المنصات", callback_data="layout_platforms"),
            InlineKeyboardButton("🌍 أزرار الدول", callback_data="layout_countries")
        )
        mu.add(make_back_button("رجوع للوحة", "admin"))
    except:
        mu.add(InlineKeyboardButton("📱 منصات", callback_data="layout_platforms"))
        mu.add(InlineKeyboardButton("🌍 دول", callback_data="layout_countries"))
    bot.answer_callback_query(call.id)
    bot.send_message(call.message.chat.id,
        "📐 <b>أماكن الأزرار</b>\n\nاختر نوع الأزرار:",
        parse_mode="HTML", reply_markup=mu)

@bot.callback_query_handler(func=lambda call: call.data == "layout_platforms")
def layout_platforms_cb(call):
    if not is_admin(call.from_user.id): return
    mu = InlineKeyboardMarkup(row_width=1)
    s = load_bot_settings()
    cur = s.get("platform_btn_layout", "single")
    for name, val in [("تحت بعض (زر واحد)", "single"), ("يمين شمال (زرين)", "double"), ("ثلاثة في الصف", "triple")]:
        check = "✅ " if val == cur else ""
        mu.add(InlineKeyboardButton(f"{check}{name}", callback_data=f"setpltlyt_{val}"))
    try: mu.add(make_back_button("رجوع", "admin_btn_layout"))
    except: mu.add(InlineKeyboardButton("◀", callback_data="admin_btn_layout"))
    bot.answer_callback_query(call.id)
    bot.send_message(call.message.chat.id, "📐 <b>شكل عرض أزرار المنصات:</b>", parse_mode="HTML", reply_markup=mu)

@bot.callback_query_handler(func=lambda call: call.data == "layout_countries")
def layout_countries_cb(call):
    if not is_admin(call.from_user.id): return
    mu = InlineKeyboardMarkup(row_width=1)
    cur = get_country_btn_layout()
    for name, val in [("تحت بعض (زر واحد)", "single"), ("يمين شمال (زرين)", "double"), ("ثلاثة في الصف", "triple")]:
        check = "✅ " if val == cur else ""
        mu.add(InlineKeyboardButton(f"{check}{name}", callback_data=f"setlyt_{val}"))
    try: mu.add(make_back_button("رجوع", "admin_btn_layout"))
    except: mu.add(InlineKeyboardButton("◀", callback_data="admin_btn_layout"))
    bot.answer_callback_query(call.id)
    bot.send_message(call.message.chat.id, "📐 <b>شكل عرض أزرار الدول:</b>", parse_mode="HTML", reply_markup=mu)

@bot.callback_query_handler(func=lambda call: call.data.startswith("setpltlyt_"))
def setpltlyt_cb(call):
    if not is_admin(call.from_user.id): return
    lyt = call.data[10:]
    s = load_bot_settings()
    s["platform_btn_layout"] = lyt
    save_bot_settings(s)
    names = {"single": "تحت بعض", "double": "يمين شمال", "triple": "ثلاثة في الصف"}
    bot.answer_callback_query(call.id, f"✅ تم: {names.get(lyt,lyt)}", show_alert=True)

@bot.callback_query_handler(func=lambda call: call.data.startswith("setlyt_"))
def setlyt_cb(call):
    if not is_admin(call.from_user.id): return
    lyt=call.data[7:]; s=load_bot_settings(); s["country_btn_layout"]=lyt; save_bot_settings(s)
    names={"single":"زر واحد","double":"زرين","triple":"ثلاثة"}
    bot.answer_callback_query(call.id,f"✅ تم: {names.get(lyt,lyt)}",show_alert=True)

@bot.callback_query_handler(func=lambda call: call.data == "admin_add_platform")
def admin_add_plt_cb(call):
    if not is_admin(call.from_user.id): return
    mu = InlineKeyboardMarkup(row_width=1)
    try: mu.add(InlineKeyboardButton(" تأكيد إضافة منصة",callback_data="confirm_add_plt")); mu.add(make_back_button("رجوع للوحة", "admin_panel"))
    except: mu.add(InlineKeyboardButton("✅ تأكيد",callback_data="confirm_add_plt"))
    bot.answer_callback_query(call.id)
    bot.send_message(call.message.chat.id,"📱 <b>إضافة منصة جديدة</b>\n\nاضغط تأكيد للمتابعة.",parse_mode="HTML",reply_markup=mu)

@bot.callback_query_handler(func=lambda call: call.data == "confirm_add_plt")
def confirm_add_plt_cb(call):
    if not is_admin(call.from_user.id): return
    bot.answer_callback_query(call.id)
    m=bot.send_message(call.message.chat.id,"📝 أرسل <b>اسم المنصة</b>:",parse_mode="HTML")
    bot.register_next_step_handler(m,_plt_name)

def _plt_name(msg):
    name=msg.text.strip()
    m2=bot.send_message(msg.chat.id,f"✅ المنصة: <b>{name}</b>\n\nأرسل <b>ID تفاعل</b> (أو 0 للتخطي):",parse_mode="HTML")
    bot.register_next_step_handler(m2,lambda m: _plt_emoji(m,name))

def _plt_emoji(msg,name):
    eid=msg.text.strip() or "5138693920284214322"
    import json as _j
    try:
        with open("platforms.json","r") as f: p=_j.load(f)
    except: p={}
    p[name]={"emoji_id":eid}
    with open("platforms.json","w") as f: _j.dump(p,f,ensure_ascii=False)

    # سأل الأدمن: هل عايز يربط دول موجودة بالمنصة دي؟
    if COUNTRIES:
        mu = InlineKeyboardMarkup(row_width=1)
        try:
            mu.add(InlineKeyboardButton(f" ربط دول بـ {name}", callback_data=f"link_countries_to_{name}", icon_custom_emoji_id="5447410659077661506", style="primary"))
        except:
            mu.add(InlineKeyboardButton(f"🔗 ربط دول بـ {name}", callback_data=f"link_countries_to_{name}"))
        try: mu.add(make_back_button("تخطي", "admin_panel"))
        except: mu.add(InlineKeyboardButton("⏭ تخطي", callback_data="admin_panel"))
        bot.send_message(msg.chat.id,
            f"✅ تمت إضافة منصة <b>{name}</b>!\n\n"
            f"📱 <b>عايز تربط الدول الموجودة بالمنصة دي؟</b>",
            parse_mode="HTML", reply_markup=mu)
    else:
        mu=InlineKeyboardMarkup(row_width=1)
        try: mu.add(make_back_button("رجوع للوحة", "admin_panel"))
        except: mu.add(InlineKeyboardButton("◀",callback_data="admin_panel"))
        bot.send_message(msg.chat.id,f"✅ تمت إضافة منصة <b>{name}</b>!",parse_mode="HTML",reply_markup=mu)

@bot.callback_query_handler(func=lambda call: call.data == "admin_del_platform")
def admin_del_plt_cb(call):
    if not is_admin(call.from_user.id): return
    import json as _j
    try:
        with open("platforms.json","r") as f: p=_j.load(f)
    except: p={}
    mu=InlineKeyboardMarkup(row_width=2)
    for pn in p: mu.add(InlineKeyboardButton(f"🗑 {pn}",callback_data=f"delplt_{pn}"))
    try: mu.add(make_back_button("رجوع للوحة", "admin_panel"))
    except: mu.add(InlineKeyboardButton("◀",callback_data="admin_panel"))
    bot.answer_callback_query(call.id)
    bot.send_message(call.message.chat.id,"🗑 <b>اختر منصة لحذفها:</b>",parse_mode="HTML",reply_markup=mu)

@bot.callback_query_handler(func=lambda call: call.data.startswith("delplt_"))
def delplt_cb(call):
    if not is_admin(call.from_user.id): return
    pn=call.data[7:]
    import json as _j
    try:
        with open("platforms.json","r") as f: p=_j.load(f)
        p.pop(pn,None)
        with open("platforms.json","w") as f: _j.dump(p,f,ensure_ascii=False)
    except: pass
    bot.answer_callback_query(call.id,f"✅ تم حذف {pn}",show_alert=True)


# ═══════ Subscription Image & Settings Admin Handlers ═══════

@bot.callback_query_handler(func=lambda call: call.data == "admin_set_sub_image")
def admin_set_sub_image_cb(call):
    user_id = call.from_user.id
    if not is_admin(user_id): return
    markup = InlineKeyboardMarkup()
    try:
        markup.add(make_back_button("رجوع للوحة", "admin"))
    except:
        markup.add(InlineKeyboardButton("◀ رجوع", callback_data="admin"))
    bot.answer_callback_query(call.id)
    msg = bot.send_message(call.message.chat.id,
        "🖼 <b>تعيين صورة الاشتراك الإجباري</b>\n\n"
        "أرسل <b>رابط الصورة</b> (يجب أن يبدأ بـ https و ينتهي بـ .jpg أو .png أو .bmp أو .gif):\n"
        "<i>مثال: https://example.com/image.jpg</i>",
        parse_mode="HTML", reply_markup=markup)
    user_states[user_id] = {"action": "set_sub_image"}

@bot.callback_query_handler(func=lambda call: call.data == "admin_del_sub_image")
def admin_del_sub_image_cb(call):
    user_id = call.from_user.id
    if not is_admin(user_id): return
    img_data = load_subscription_image()
    img_url = img_data.get("image_url")
    if not img_url:
        bot.answer_callback_query(call.id, "❌ لا توجد صورة مضافة!", show_alert=True)
        return
    markup = InlineKeyboardMarkup(row_width=2)
    markup.add(
        InlineKeyboardButton("✅ حذف الصورة", callback_data="confirm_del_sub_image"),
        InlineKeyboardButton("❌ إلغاء", callback_data="admin")
    )
    bot.answer_callback_query(call.id)
    try:
        bot.send_photo(call.message.chat.id, img_url,
            caption=f"🖼 <b>الصورة الحالية</b>\nهل تريد حذفها؟",
            parse_mode="HTML", reply_markup=markup)
    except:
        bot.send_message(call.message.chat.id,
            f"🖼 <b>الصورة الحالية:</b>\n<code>{img_url}</code>\nهل تريد حذفها؟",
            parse_mode="HTML", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data == "confirm_del_sub_image")
def confirm_del_sub_image_cb(call):
    user_id = call.from_user.id
    if not is_admin(user_id): return
    save_subscription_image({"image_url": None})
    bot.answer_callback_query(call.id, "✅ تم حذف الصورة!", show_alert=True)
    try:
        bot.delete_message(call.message.chat.id, call.message.message_id)
    except:
        pass


def _otp_extra_settings_markup(settings):
    markup = InlineKeyboardMarkup(row_width=2)
    enabled = settings.get("otp_extra_enabled", False)
    markup.add(
        InlineKeyboardButton(
            "✅ الإضافة مفعلة" if enabled else "⭕ الإضافة معطلة",
            callback_data="toggle_otp_message_extra"
        )
    )
    markup.add(
        InlineKeyboardButton("✏️ تعديل النص", callback_data="edit_otp_message_extra"),
        InlineKeyboardButton("↩️ النص الافتراضي", callback_data="reset_otp_message_extra")
    )
    markup.add(make_back_button("رجوع للوحة", "admin"))
    return markup


def _send_otp_extra_settings(chat_id):
    settings = load_bot_settings()
    enabled_label = "مفعلة ✅" if settings.get("otp_extra_enabled", False) else "معطلة ⭕"
    template = settings.get("otp_extra_template") or DEFAULT_OTP_EXTRA_TEMPLATE
    bot.send_message(
        chat_id,
        "🧩 <b>إضافة نص لرسالة الكود</b>\n\n"
        f"الحالة: <b>{enabled_label}</b>\n\n"
        "يمكنك إضافة نص الرسالة الأصلية أو أي تنسيق إضافي أسفل رسالة الكود.\n"
        "المتغيرات المتاحة:\n"
        "• <code>{code}</code> الكود\n"
        "• <code>{number}</code> الرقم\n"
        "• <code>{message}</code> نص الرسالة الأصلية\n"
        "• <code>{service}</code> اسم الخدمة\n\n"
        f"<b>النص الحالي:</b>\n<pre>{html.escape(template[:1200])}</pre>",
        parse_mode="HTML",
        reply_markup=_otp_extra_settings_markup(settings)
    )


@bot.callback_query_handler(func=lambda call: call.data == "admin_otp_message_settings")
def admin_otp_message_settings_cb(call):
    user_id = call.from_user.id
    if not is_admin(user_id):
        return
    bot.answer_callback_query(call.id)
    _send_otp_extra_settings(call.message.chat.id)


@bot.callback_query_handler(func=lambda call: call.data == "toggle_otp_message_extra")
def toggle_otp_message_extra_cb(call):
    user_id = call.from_user.id
    if not is_admin(user_id):
        return
    settings = load_bot_settings()
    settings["otp_extra_enabled"] = not settings.get("otp_extra_enabled", False)
    settings.setdefault("otp_extra_template", DEFAULT_OTP_EXTRA_TEMPLATE)
    save_bot_settings(settings)
    bot.answer_callback_query(
        call.id,
        "✅ تم تفعيل الإضافة" if settings["otp_extra_enabled"] else "⭕ تم تعطيل الإضافة",
        show_alert=True
    )
    _send_otp_extra_settings(call.message.chat.id)


@bot.callback_query_handler(func=lambda call: call.data == "edit_otp_message_extra")
def edit_otp_message_extra_cb(call):
    user_id = call.from_user.id
    if not is_admin(user_id):
        return
    bot.answer_callback_query(call.id)
    user_states[user_id] = {"action": "set_otp_message_template"}
    markup = InlineKeyboardMarkup(row_width=1)
    markup.add(InlineKeyboardButton("❌ إلغاء", callback_data="admin_otp_message_settings"))
    bot.send_message(
        call.message.chat.id,
        "✏️ أرسل النص الإضافي الذي سيظهر أسفل رسالة الكود.\n\n"
        "يمكنك استخدام HTML والمتغيرات:\n"
        "<code>{code}</code>  <code>{number}</code>  "
        "<code>{message}</code>  <code>{service}</code>\n\n"
        "مثال:\n"
        "<code>📝 الرسالة: {message}</code>",
        parse_mode="HTML",
        reply_markup=markup
    )


@bot.callback_query_handler(func=lambda call: call.data == "reset_otp_message_extra")
def reset_otp_message_extra_cb(call):
    user_id = call.from_user.id
    if not is_admin(user_id):
        return
    settings = load_bot_settings()
    settings["otp_extra_template"] = DEFAULT_OTP_EXTRA_TEMPLATE
    save_bot_settings(settings)
    bot.answer_callback_query(call.id, "✅ تم استرجاع النص الافتراضي", show_alert=True)
    _send_otp_extra_settings(call.message.chat.id)


@bot.callback_query_handler(func=lambda call: call.data == "admin_edit_sub_msg")
def admin_edit_sub_msg_cb(call):
    user_id = call.from_user.id
    if not is_admin(user_id): return
    bot.answer_callback_query(call.id)
    settings = load_subscription_settings()
    current_msg = settings.get("message") or get_subscription_message()
    markup = InlineKeyboardMarkup(row_width=1)
    markup.add(InlineKeyboardButton("✏️ تعيين رسالة جديدة", callback_data="set_new_sub_msg"))
    try:
        markup.add(make_back_button("رجوع للوحة", "admin"))
    except:
        markup.add(InlineKeyboardButton("◀ رجوع", callback_data="admin"))
    bot.send_message(call.message.chat.id,
        f"✏️ <b>تغيير رسالة الاشتراك الإجباري</b>\n\n"
        f"<b>الرسالة الحالية:</b>\n{current_msg[:200]}...",
        parse_mode="HTML", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data == "set_new_sub_msg")
def set_new_sub_msg_cb(call):
    user_id = call.from_user.id
    if not is_admin(user_id): return
    bot.answer_callback_query(call.id)
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("❌ إلغاء", callback_data="admin"))
    msg = bot.send_message(call.message.chat.id,
        "📝 أرسل الرسالة الجديدة (يمكنك استخدام HTML والتفاعلات المميزة من تيليجرام):",
        parse_mode="HTML", reply_markup=markup)
    user_states[user_id] = {"action": "set_sub_msg_text"}

@bot.callback_query_handler(func=lambda call: call.data == "admin_edit_sub_btn")
def admin_edit_sub_btn_cb(call):
    user_id = call.from_user.id
    if not is_admin(user_id): return
    settings = load_subscription_settings()
    current_btn = settings.get("button_text", "Subscribed")
    bot.answer_callback_query(call.id)
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("❌ إلغاء", callback_data="admin"))
    bot.send_message(call.message.chat.id,
        f"🔘 <b>تغيير اسم زر Subscribe</b>\n\n"
        f"<b>الاسم الحالي:</b> {current_btn}\n\n"
        f"أرسل الاسم الجديد للزر:",
        parse_mode="HTML", reply_markup=markup)
    user_states[user_id] = {"action": "set_sub_btn_text"}

@bot.callback_query_handler(func=lambda call: call.data == "admin_sub_btn_color")
def admin_sub_btn_color_cb(call):
    user_id = call.from_user.id
    if not is_admin(user_id): return
    settings = load_subscription_settings()
    current_color = settings.get("button_color", "danger")
    markup = InlineKeyboardMarkup(row_width=2)
    colors = [("🔴 لون أحمر", "danger"), ("🔵 لون أزرق", "primary"), ("🟢 لون أخضر", "success"), ("⬜ شفافة", "none")]
    for label, val in colors:
        markup.add(InlineKeyboardButton(f"{'✅ ' if val == current_color else ''}{label}", callback_data=f"set_sub_btn_color_{val}"))
    try:
        markup.add(make_back_button("رجوع للوحة", "admin"))
    except:
        markup.add(InlineKeyboardButton("◀ رجوع", callback_data="admin"))
    bot.answer_callback_query(call.id)
    bot.send_message(call.message.chat.id,
        f"🎨 <b>لون زر التحقق</b>\n\nالحالي: <b>{current_color}</b>\n\nاختر اللون:",
        parse_mode="HTML", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith("set_sub_btn_color_"))
def set_sub_btn_color_cb(call):
    user_id = call.from_user.id
    if not is_admin(user_id): return
    color = call.data.replace("set_sub_btn_color_", "")
    settings = load_subscription_settings()
    settings["button_color"] = color
    save_subscription_settings(settings)
    bot.answer_callback_query(call.id, f"✅ تم تعيين اللون: {color}", show_alert=True)


@bot.callback_query_handler(func=lambda call: call.data == "confirm_sub_msg")
def confirm_sub_msg_cb(call):
    user_id = call.from_user.id
    if not is_admin(user_id): return
    state = user_states.get(user_id, {})
    new_msg = state.get("pending_sub_msg", "")
    if not new_msg:
        bot.answer_callback_query(call.id, "❌ لا توجد رسالة!", show_alert=True)
        return
    settings = load_subscription_settings()
    settings["message"] = new_msg
    save_subscription_settings(settings)
    if user_id in user_states:
        del user_states[user_id]
    bot.answer_callback_query(call.id, "✅ تم تعيين الرسالة!", show_alert=True)
    try:
        bot.delete_message(call.message.chat.id, call.message.message_id)
    except:
        pass


@bot.callback_query_handler(func=lambda call: call.data.startswith("na_add_as_country_"))
def na_add_as_country_cb(call):
    user_id = call.from_user.id
    if not is_admin(user_id):
        return
    if user_id not in user_states:
        bot.answer_callback_query(call.id, "❌ Session expired!", show_alert=True)
        return
    plt_name = call.data.replace("na_add_as_country_", "")
    user_states[user_id]["selected_platform"] = plt_name
    user_states[user_id]["action"] = "na_add_country_server"
    bot.answer_callback_query(call.id)
    markup = _build_server_markup("na_add_country_srv")
    try:
        bot.send_message(call.message.chat.id,
            f"✅ المنصة: <b>{plt_name}</b>\n\n🖥️ <b>اختر السيرفر:</b>",
            parse_mode="HTML", reply_markup=markup)
    except:
        pass

@bot.callback_query_handler(func=lambda call: call.data.startswith("na_pick_plt_"))
def na_pick_plt_callback(call):
    user_id = call.from_user.id
    if not is_admin(user_id):
        return
    if user_id not in user_states:
        bot.answer_callback_query(call.id, "❌ Session expired!", show_alert=True)
        return
    
    plt_name = call.data.replace("na_pick_plt_", "")
    user_states[user_id]["selected_platform"] = plt_name
    user_states[user_id]["action"] = "na_add_country_server"
    
    bot.answer_callback_query(call.id)
    markup = _build_server_markup("na_add_country_srv")
    try:
        bot.edit_message_text(
            f"✅ المنصة: <b>{plt_name}</b>\n\n🖥️ <b>اختر السيرفر:</b>",
            call.message.chat.id, call.message.message_id,
            parse_mode="HTML", reply_markup=markup
        )
    except:
        bot.send_message(call.message.chat.id,
            f"✅ المنصة: <b>{plt_name}</b>\n\n🖥️ <b>اختر السيرفر:</b>",
            parse_mode="HTML", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data == "na_use_auto_name")
def na_use_auto_name_callback(call):
    user_id = call.from_user.id
    if not is_admin(user_id):
        return
    if user_id not in user_states:
        bot.answer_callback_query(call.id, "❌ Session expired!", show_alert=True)
        return
    state = user_states[user_id]
    state["action"] = "na_add_country_activation_price"
    bot.answer_callback_query(call.id)
    bot.send_message(
        call.message.chat.id,
        f"🌍 الدولة: <b>{html.escape(str(state.get('country_name', '')))}</b>\n\n"
        "💵 أرسل ربحك عن كل تفعيل لهذه الدولة بالدولار.\n"
        "مثال: <code>0.01</code> أو <code>0.0001</code>.\n"
        "أرسل <code>0</code> إذا لا تريد إضافة ربح.",
        parse_mode="HTML"
    )


@bot.callback_query_handler(func=lambda call: call.data == "confirm_main_welcome")
def confirm_main_welcome_cb(call):
    user_id = call.from_user.id
    if not is_admin(user_id): return
    state = user_states.get(user_id, {})
    new_msg = state.get("pending_welcome", "")
    if not new_msg:
        bot.answer_callback_query(call.id, "❌ لا توجد رسالة!", show_alert=True)
        return
    s = load_bot_settings()
    s["custom_welcome_msg"] = new_msg
    save_bot_settings(s)
    if user_id in user_states:
        del user_states[user_id]
    bot.answer_callback_query(call.id, "✅ تم تعيين رسالة الترحيب!", show_alert=True)
    try:
        bot.delete_message(call.message.chat.id, call.message.message_id)
    except:
        pass


# ─── ألوان الكيبورد ───────────────────────────────────────────────────────────

KEYBOARD_COLORS_FILE = "keyboard_colors.json"

_DEFAULT_KEYBOARD_COLORS = {
    "take":      "danger",
    "stat":      "primary",
    "countries": "success",
    "lang":      None,
    "referral":  "primary",
    "rewards":   "success",
    "withdraw":  "success",
    "support":   "primary"
}

def load_keyboard_colors():
    if os.path.exists(KEYBOARD_COLORS_FILE):
        try:
            with open(KEYBOARD_COLORS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            pass
    return dict(_DEFAULT_KEYBOARD_COLORS)

def save_keyboard_colors(data):
    with open(KEYBOARD_COLORS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f)

@bot.callback_query_handler(func=lambda call: call.data == "admin_keyboard_colors")
def admin_keyboard_colors_callback(call):
    user_id = call.from_user.id
    if not is_admin(user_id): return
    bot.answer_callback_query(call.id)
    colors = load_keyboard_colors()
    cn = {"danger": "🔴 أحمر", "primary": "🔵 أزرق", "success": "🟢 أخضر", None: "⬜ بدون لون"}
    txt = (
        "🎨 <b>ألوان الكيبورد الحالية</b>\n\n"
        f"• Take a number: <b>{cn.get(colors.get('take'), '🔴 أحمر')}</b>\n"
        f"• Status: <b>{cn.get(colors.get('stat'), '🔵 أزرق')}</b>\n"
        f"• Added/country: <b>{cn.get(colors.get('countries'), '🟢 أخضر')}</b>\n"
        f"• Support: <b>{cn.get(colors.get('support'), '🔵 أزرق')}</b>"
    )
    markup = InlineKeyboardMarkup(row_width=1)
    try:
        markup.add(InlineKeyboardButton(" إلغاء الألوان", callback_data="keyboard_colors_off", icon_custom_emoji_id="5321334093126842469", style="danger"))
        markup.add(InlineKeyboardButton(" إرجاع الألوان", callback_data="keyboard_colors_reset", icon_custom_emoji_id="6217663806110175239", style="success"))
        markup.add(make_back_button(" رجوع", "admin"))
    except:
        markup.add(InlineKeyboardButton("🚫 إلغاء الألوان", callback_data="keyboard_colors_off"))
        markup.add(InlineKeyboardButton("✅ إرجاع الألوان", callback_data="keyboard_colors_reset"))
        markup.add(InlineKeyboardButton("🔙 رجوع", callback_data="admin"))
    bot.send_message(call.message.chat.id, txt, parse_mode="HTML", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data == "keyboard_colors_off")
def keyboard_colors_off_callback(call):
    user_id = call.from_user.id
    if not is_admin(user_id): return
    save_keyboard_colors({"take": None, "stat": None, "countries": None})
    bot.answer_callback_query(call.id, "✅ تم إلغاء ألوان الكيبورد!", show_alert=True)

@bot.callback_query_handler(func=lambda call: call.data == "keyboard_colors_reset")
def keyboard_colors_reset_callback(call):
    user_id = call.from_user.id
    if not is_admin(user_id): return
    save_keyboard_colors({"take": "danger", "stat": "primary", "countries": "success"})
    bot.answer_callback_query(call.id, "✅ تم إرجاع ألوان الكيبورد للوضع الأصلي!", show_alert=True)


# ═══════ إعدادات المنصات - Platform Settings ═══════

@bot.callback_query_handler(func=lambda call: call.data == "admin_platform_settings")
def admin_platform_settings_cb(call):
    user_id = call.from_user.id
    if not is_admin(user_id): return
    bot.answer_callback_query(call.id)
    platforms = load_platforms()
    if not platforms:
        bot.answer_callback_query(call.id, "❌ لا توجد منصات مضافة! أضف منصة أولاً.", show_alert=True)
        return
    mu = InlineKeyboardMarkup(row_width=1)
    for plt_name in platforms:
        msg, eid = get_platform_welcome_msg(plt_name)
        label = f"📱 {plt_name}"
        try:
            plt_info = platforms[plt_name]
            plt_eid = plt_info.get("emoji_id", "")
            if plt_eid:
                mu.add(InlineKeyboardButton(f" {plt_name}", callback_data=f"plt_settings_{plt_name}", icon_custom_emoji_id=plt_eid))
            else:
                mu.add(InlineKeyboardButton(label, callback_data=f"plt_settings_{plt_name}"))
        except:
            mu.add(InlineKeyboardButton(label, callback_data=f"plt_settings_{plt_name}"))
    try:
        mu.add(make_back_button(" رجوع للوحة", "admin"))
    except:
        mu.add(InlineKeyboardButton("◀ رجوع", callback_data="admin"))
    try:
        bot.edit_message_text(
            "⚙️ <b>إعدادات المنصات</b>\n\nاختر المنصة التي تريد تعديل إعداداتها:",
            call.message.chat.id, call.message.message_id,
            parse_mode="HTML", reply_markup=mu
        )
    except:
        bot.send_message(call.message.chat.id,
            "⚙️ <b>إعدادات المنصات</b>\n\nاختر المنصة التي تريد تعديل إعداداتها:",
            parse_mode="HTML", reply_markup=mu)

@bot.callback_query_handler(func=lambda call: call.data.startswith("plt_settings_"))
def plt_settings_cb(call):
    user_id = call.from_user.id
    if not is_admin(user_id): return
    plt_name = call.data[len("plt_settings_"):]
    bot.answer_callback_query(call.id)
    msg, eid = get_platform_welcome_msg(plt_name)
    platforms = load_platforms()
    plt_info = platforms.get(plt_name, {})
    plt_eid = plt_info.get("emoji_id", "")
    
    # Show welcome message preview
    default_welcome = (
        "<tg-emoji emoji-id='5447410659077661506'>🌐</tg-emoji>"
        " | Select your country below "
        "<tg-emoji emoji-id='5406745015365943482'>⬇️</tg-emoji>"
    )
    preview = msg if msg else f"❌ لم تُعيَّن بعد\n\n<b>الافتراضية:</b>\n{default_welcome}"
    eid_preview = f"\n<b>ID التفاعل:</b> <code>{eid}</code>" if eid else ""
    
    text = (
        f"📱 <b>إعدادات منصة: {plt_name}</b>\n\n"
        f"<b>رسالة الترحيب الحالية:</b>\n{preview}{eid_preview}\n\n"
        f"💡 <i>هذه الرسالة تظهر فوق الدول عند اختيار هذه المنصة</i>"
    )
    mu = InlineKeyboardMarkup(row_width=1)
    try:
        mu.add(InlineKeyboardButton(" تعيين رسالة ترحيب", callback_data=f"plt_set_welcome_{plt_name}", icon_custom_emoji_id="5116094575811279558"))
    except:
        mu.add(InlineKeyboardButton("✏️ تعيين رسالة ترحيب", callback_data=f"plt_set_welcome_{plt_name}"))
    try:
        mu.add(make_back_button(" رجوع للمنصات", "admin_platform_settings"))
    except:
        mu.add(InlineKeyboardButton("◀ رجوع", callback_data="admin_platform_settings"))
    try:
        bot.edit_message_text(text, call.message.chat.id, call.message.message_id,
            parse_mode="HTML", reply_markup=mu)
    except:
        bot.send_message(call.message.chat.id, text, parse_mode="HTML", reply_markup=mu)

@bot.callback_query_handler(func=lambda call: call.data.startswith("plt_set_welcome_"))
def plt_set_welcome_cb(call):
    user_id = call.from_user.id
    if not is_admin(user_id): return
    plt_name = call.data[len("plt_set_welcome_"):]
    bot.answer_callback_query(call.id)
    
    msg, eid = get_platform_welcome_msg(plt_name)
    preview = msg if msg else "❌ لم تُعيَّن بعد"
    
    mu = InlineKeyboardMarkup()
    try:
        mu.add(InlineKeyboardButton("❌ إلغاء", callback_data=f"plt_settings_{plt_name}"))
    except:
        pass
    
    default_welcome = (
        "<tg-emoji emoji-id='5447410659077661506'>🌐</tg-emoji>"
        " | Select your country below "
        "<tg-emoji emoji-id='5406745015365943482'>⬇️</tg-emoji>"
    )
    current_display = preview if msg else f"❌ لم تُعيَّن بعد\n<i>(الافتراضية: {default_welcome})</i>"
    sent = bot.send_message(call.message.chat.id,
        f"📝 <b>تعيين رسالة ترحيب لمنصة: {plt_name}</b>\n\n"
        f"<b>الرسالة الحالية:</b>\n{current_display}\n\n"
        f"📌 <b>يمكنك أيضاً إرسال ايموجي مميز من التليجرام مع الرسالة</b>\n"
        f"اكتب رسالتك وأرسلها (تدعم HTML وtg-emoji):",
        parse_mode="HTML", reply_markup=mu)
    user_states[user_id] = {"action": "plt_welcome_msg", "platform": plt_name, "step": "message"}

@bot.message_handler(func=lambda msg: user_states.get(msg.from_user.id, {}).get("action") in ("plt_welcome_msg", "plt_welcome_confirm_pending"))
def plt_welcome_text_handler(msg):
    user_id = msg.from_user.id
    if not is_admin(user_id): return
    state = user_states.get(user_id, {})
    plt_name = state.get("platform", "")
    
    new_msg_text = msg.text or msg.caption or ""
    
    # استخراج emoji مميز من الرسالة
    custom_emoji_id = ""
    entities = msg.entities or msg.caption_entities or []
    for ent in entities:
        if hasattr(ent, 'type') and ent.type == "custom_emoji":
            custom_emoji_id = str(ent.custom_emoji_id)
            break
    
    # حفظ مؤقت في state (مش في الملف لحد ما يأكد)
    user_states[user_id]["pending_msg"] = new_msg_text
    user_states[user_id]["pending_eid"] = custom_emoji_id
    user_states[user_id]["action"] = "plt_welcome_confirm_pending"
    
    # بناء معاينة الرسالة بالتفاعل
    if custom_emoji_id:
        preview_line = f"<tg-emoji emoji-id='{custom_emoji_id}'>☀️</tg-emoji> {new_msg_text}"
    else:
        preview_line = new_msg_text
    
    mu = InlineKeyboardMarkup(row_width=1)
    try:
        mu.add(InlineKeyboardButton(f"✅ إضافة لمنصة {plt_name} فقط", callback_data=f"plt_welcome_confirm_{plt_name}_one"))
        mu.add(InlineKeyboardButton("🌐 إضافة لجميع المنصات", callback_data=f"plt_welcome_confirm_{plt_name}_all"))
        mu.add(InlineKeyboardButton("❌ إلغاء", callback_data=f"plt_settings_{plt_name}"))
    except:
        pass
    
    bot.send_message(msg.chat.id,
        f"📋 <b>معاينة الرسالة:</b>\n\n"
        f"{preview_line}\n\n"
        f"هل تريد تطبيق هذه الرسالة على:",
        parse_mode="HTML", reply_markup=mu)

@bot.callback_query_handler(func=lambda call: call.data.startswith("plt_welcome_confirm_"))
def plt_welcome_confirm_cb(call):
    user_id = call.from_user.id
    if not is_admin(user_id): return
    # Parse: plt_welcome_confirm_{plt_name}_{scope}
    parts = call.data[len("plt_welcome_confirm_"):].rsplit("_", 1)
    if len(parts) != 2:
        bot.answer_callback_query(call.id, "❌ خطأ", show_alert=True)
        return
    plt_name, scope = parts
    bot.answer_callback_query(call.id)
    
    # جلب البيانات من state (مخزنة مؤقتاً)
    state = user_states.get(user_id, {})
    new_msg = state.get("pending_msg", "")
    eid = state.get("pending_eid", "")
    
    if not new_msg:
        # fallback: جرب من الملف
        data = load_platform_welcome()
        entry = data.get(plt_name, {})
        new_msg = entry.get("message", "")
        eid = entry.get("emoji_id", "")
    
    data = load_platform_welcome()
    
    if scope == "all":
        platforms = load_platforms()
        for pn in platforms:
            data[pn] = {"message": new_msg, "emoji_id": eid}
        save_platform_welcome(data)
        result_text = f"✅ <b>تم تعيين رسالة الترحيب لجميع المنصات!</b>"
    else:
        data[plt_name] = {"message": new_msg, "emoji_id": eid}
        save_platform_welcome(data)
        result_text = f"✅ <b>تم تعيين رسالة الترحيب لمنصة {plt_name}!</b>"
    
    # مسح state
    if user_id in user_states:
        del user_states[user_id]
    
    # معاينة الرسالة بتفاعلها
    if eid:
        preview = f"<tg-emoji emoji-id='{eid}'>☀️</tg-emoji> {new_msg}"
    else:
        preview = new_msg
    
    mu = InlineKeyboardMarkup()
    try:
        mu.add(make_back_button(" رجوع للمنصات", "admin_platform_settings"))
    except:
        mu.add(InlineKeyboardButton("◀ رجوع", callback_data="admin_platform_settings"))
    
    # تأكيد التعيين مع عرض الرسالة كاملة
    confirm_text = (
        f"{result_text}\n\n"
        f"<tg-emoji emoji-id='5444862611168928701'>✅</tg-emoji> <b>تم التحقق بنجاح!</b>\n\n"
        f"<b>رسالتك التي تم تعيينها:</b>\n{preview}"
    )
    bot.send_message(call.message.chat.id,
        confirm_text,
        parse_mode="HTML", reply_markup=mu)


# ═══════ زر الرجوع من الدول - Back Button Settings ═══════

@bot.callback_query_handler(func=lambda call: call.data == "admin_back_btn_settings")
def admin_back_btn_settings_cb(call):
    user_id = call.from_user.id
    if not is_admin(user_id): return
    bot.answer_callback_query(call.id)
    settings = load_back_btn_settings()
    color = settings.get("color")
    color_names = {"success": "🟢 أخضر", "danger": "🔴 أحمر", "primary": "🔵 أزرق", None: "⬜ شفاف (بدون لون)"}
    current_color_name = color_names.get(color, "⬜ شفاف")
    
    text = (
        "🔙 <b>إعدادات زر الرجوع</b>\n\n"
        f"<b>اللون الحالي:</b> {current_color_name}\n\n"
        "اختر لون زر الرجوع الذي يظهر في كل مكان:"
    )
    mu = InlineKeyboardMarkup(row_width=1)
    try:
        mu.add(InlineKeyboardButton(" أخضر", callback_data="back_btn_color_success", icon_custom_emoji_id="5321334093126842469", style="success"))
        mu.add(InlineKeyboardButton(" أحمر", callback_data="back_btn_color_danger", icon_custom_emoji_id="5321334093126842469", style="danger"))
        mu.add(InlineKeyboardButton(" أزرق", callback_data="back_btn_color_primary", icon_custom_emoji_id="5321334093126842469", style="primary"))
        mu.add(InlineKeyboardButton(" شفاف", callback_data="back_btn_color_none", icon_custom_emoji_id="5321334093126842469"))
        mu.add(make_back_button(" رجوع للوحة", "admin"))
    except:
        mu.add(InlineKeyboardButton("🟢 أخضر", callback_data="back_btn_color_success"))
        mu.add(InlineKeyboardButton("🔴 أحمر", callback_data="back_btn_color_danger"))
        mu.add(InlineKeyboardButton("🔵 أزرق", callback_data="back_btn_color_primary"))
        mu.add(InlineKeyboardButton("⬜ شفاف", callback_data="back_btn_color_none"))
        mu.add(InlineKeyboardButton("◀ رجوع", callback_data="admin"))
    bot.send_message(call.message.chat.id, text, parse_mode="HTML", reply_markup=mu)

@bot.callback_query_handler(func=lambda call: call.data.startswith("back_btn_color_"))
def back_btn_color_cb(call):
    user_id = call.from_user.id
    if not is_admin(user_id): return
    color_key = call.data[len("back_btn_color_"):]
    color = None if color_key == "none" else color_key
    settings = load_back_btn_settings()
    settings["color"] = color
    save_back_btn_settings(settings)
    color_names = {"success": "🟢 أخضر", "danger": "🔴 أحمر", "primary": "🔵 أزرق", None: "⬜ شفاف"}
    color_name = color_names.get(color, "⬜ شفاف")
    bot.answer_callback_query(call.id, f"✅ تم تغيير لون زر الرجوع: {color_name}", show_alert=True)
    # إرسال رسالة تأكيد جديدة
    mu = InlineKeyboardMarkup(row_width=1)
    try:
        kw = {"callback_data": "admin_back_btn_settings", "icon_custom_emoji_id": "5321334093126842469"}
        kw["style"] = color if color else "primary"
        mu.add(InlineKeyboardButton(f" زر الرجوع الحالي ({color_name})", **kw))
        mu.add(make_back_button(" رجوع للوحة", "admin"))
    except:
        mu.add(InlineKeyboardButton(f"🔙 زر الرجوع ({color_name})", callback_data="admin_back_btn_settings"))
        mu.add(InlineKeyboardButton("◀ رجوع", callback_data="admin"))
    bot.send_message(call.message.chat.id,
        f"✅ <b>تم تعيين لون زر الرجوع: {color_name}</b>\n\n"
        f"الآن جميع أزرار الرجوع في البوت ستظهر باللون {color_name}",
        parse_mode="HTML", reply_markup=mu)


# ═══════ وقت حذف الكود من الجروب ═══════

@bot.callback_query_handler(func=lambda call: call.data == "admin_group_delete_delay")
def admin_group_delete_delay_cb(call):
    user_id = call.from_user.id
    if not is_admin(user_id): return
    bot.answer_callback_query(call.id)
    current = get_group_delete_delay()
    minutes = current // 60
    seconds = current % 60
    current_str = f"{minutes} دقيقة" if seconds == 0 else f"{current} ثانية"
    options = [
        ("30 ثانية", 30),
        ("1 دقيقة", 60),
        ("2 دقيقة", 120),
        ("3 دقائق", 180),
        ("5 دقائق", 300),
        ("10 دقائق", 600),
        ("15 دقيقة", 900),
        ("30 دقيقة", 1800),
        ("بدون حذف", 0),
    ]
    mu = InlineKeyboardMarkup(row_width=2)
    for label, val in options:
        tick = " ✅" if val == current else ""
        mu.add(InlineKeyboardButton(f"{label}{tick}", callback_data=f"set_grp_delay_{val}"))
    try:
        mu.add(make_back_button("رجوع للوحة", "admin"))
    except:
        mu.add(InlineKeyboardButton("◀ رجوع", callback_data="admin"))
    bot.send_message(
        call.message.chat.id,
        f"⏱ <b>وقت حذف الكود من الجروب</b>\n\n"
        f"الوقت الحالي: <b>{current_str}</b>\n\n"
        f"اختر الوقت الجديد:",
        parse_mode="HTML",
        reply_markup=mu
    )

@bot.callback_query_handler(func=lambda call: call.data.startswith("set_grp_delay_"))
def set_grp_delay_cb(call):
    user_id = call.from_user.id
    if not is_admin(user_id): return
    val = int(call.data.replace("set_grp_delay_", ""))
    s = load_bot_settings()
    s["group_delete_delay"] = val
    save_bot_settings(s)
    if val == 0:
        label = "بدون حذف"
    elif val < 60:
        label = f"{val} ثانية"
    else:
        label = f"{val // 60} دقيقة"
    bot.answer_callback_query(call.id, f"✅ تم تعيين: {label}", show_alert=True)
    # تحديث الرسالة
    options = [
        ("30 ثانية", 30), ("1 دقيقة", 60), ("2 دقيقة", 120),
        ("3 دقائق", 180), ("5 دقائق", 300), ("10 دقائق", 600),
        ("15 دقيقة", 900), ("30 دقيقة", 1800), ("بدون حذف", 0),
    ]
    mu = InlineKeyboardMarkup(row_width=2)
    for lbl, v in options:
        tick = " ✅" if v == val else ""
        mu.add(InlineKeyboardButton(f"{lbl}{tick}", callback_data=f"set_grp_delay_{v}"))
    try:
        mu.add(make_back_button("رجوع للوحة", "admin"))
    except:
        mu.add(InlineKeyboardButton("◀ رجوع", callback_data="admin"))
    try:
        bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id, reply_markup=mu)
    except:
        pass


if __name__ == "__main__":
    load_data()
    
    monitoring_threads = []
    print("🚀 بدء تشغيل نظام المراقبة متعدد الحسابات...")
    
    # SETTINGS قد يحتوي على لوحات أضيفت من البوت، لذلك لا تستخدم قائمة ثابتة.
    for site_key, site_config in list(SETTINGS.items()):
        if not isinstance(site_config, dict) or not site_config.get("enabled", True):
            continue
        accounts = get_site_accounts(site_key)
        site_name = site_config.get("name", site_key)
            
        if accounts:
            print(f"\n📋 {site_name}: وجدت {len(accounts)} حساب")
            for account in accounts:
                username = account.get('username', 'N/A')
                thread = Thread(target=start_monitoring_for_account, args=(site_key, account), daemon=True)
                monitoring_threads.append(thread)
                thread.start()
                print(f"  ✅ بدء مراقبة: {username}")
        else:
            print(f"  ⚠️ {site_name}: لا توجد حسابات")
    
    print(f"\n🎯 إجمالي Threads النشطة: {len(monitoring_threads)}")
    
    import requests
    try:
        bot_token = BOT_TOKEN
        delete_webhook_url = f"https://api.telegram.org/bot{bot_token}/deleteWebhook?drop_pending_updates=true"
        response = requests.get(delete_webhook_url)
        print(f"🔄 تم حذف webhook وتنظيف التحديثات المعلقة: {response.json()}")
    except Exception as e:
        print(f"⚠️ خطأ في حذف webhook: {e}")
    
    print("\n✨ البوت جاهز للعمل!\n")
    
    try:
        from telebot.types import BotCommand, BotCommandScopeDefault
        commands_en = [
            BotCommand("start", "Restart Bot"),
            BotCommand("lang", "Change Language"),
            BotCommand("help", "Show Help"),
        ]
        commands_ar = [
            BotCommand("start", "Restart Bot"),
            BotCommand("lang", "Change Language"),
            BotCommand("help", "Show Help"),
        ]
        bot.set_my_commands(commands_en, scope=BotCommandScopeDefault())
        bot.set_my_commands(commands_ar, scope=BotCommandScopeDefault(), language_code="ar")
        bot.set_my_commands(commands_en, scope=BotCommandScopeDefault(), language_code="en")
        print("✅ تم تسجيل الأوامر بنجاح!")
    except Exception as e:
        print(f"⚠️ خطأ في تسجيل الأوامر: {e}")
    
    max_retries = 5
    retry_delay = 5
    
    for attempt in range(max_retries):
        try:
            print(f"🚀 محاولة بدء polling (محاولة {attempt + 1}/{max_retries})...")
            bot.infinity_polling(timeout=60, long_polling_timeout=60, skip_pending=True)
            break
        except Exception as e:
            if "409" in str(e) or "Conflict" in str(e):
                if attempt < max_retries - 1:
                    print(f"⚠️ تعارض polling (409) - إعادة المحاولة بعد {retry_delay} ثواني...")
                    time.sleep(retry_delay)
                    retry_delay *= 2
                else:
                    print(f"❌ فشل بدء البوت بعد {max_retries} محاولات!")
                    raise
            else:
                raise
