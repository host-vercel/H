# بوت Mode Agent — بناء المشاريع على تيليجرام

بوت تيليجرام لبناء المشاريع الكبيرة (مواقع، تطبيقات، بوتات، واجهات API) + توليد صور،
بدون أي حساب أو توكن: المحادثة والتوليد بيتمّوا عبر واجهات viscoai.

## الملفات

- `bot.py`: البوت (الأوامر، الأزرار، الكريدت، لوحة الأدمن، قناة الاشتراك، مؤشرات التقدّم، الاتصال بالموديلات).
- `api/index.py`: نقطة الدخول على Vercel (`webhook` / `process` / `setup` / `status` / `health`).
- `vercel.json`: إعدادات النشر (Flask + الدالة + الملفات المضمّنة).
- `requirements.txt`: Flask + requests فقط.
- `VERCEL-AR.md`: خطوات النشر ومتغيرات البيئة والأوامر.

## التشغيل

- على Vercel: اتبع `VERCEL-AR.md`.
- محليًا: `pip install -r requirements.txt` ثم `python bot.py` (long polling عادي).
## تنبيهات أمان

- متغيّرات البيئة (`TELEGRAM_BOT_TOKEN`, `TELEGRAM_WEBHOOK_SECRET`, `MODE_BOT_INTERNAL_SECRET`) أسرار — متحطهاش في الكود ولا ترفعها على GitHub.
- التوكن الافتراضي الموجود في `bot.py` قديم ومكشوف — بدّله من BotFather وحطه في `TELEGRAM_BOT_TOKEN`.
- على Vercel: اقفل **Deployment Protection** على Production عشان تيليجرام والبوت يقدروا يوصلوا للمسارات.
