# ملاحظات النشر

## بيانات البوت
- Telegram Bot Token: يُقرأ من متغير البيئة `TELEGRAM_BOT_TOKEN` (وفيه قيمة افتراضية قديمة في `bot.py` لازم تتغير).
- Admin Telegram ID: `8945731220`، وممكن إضافة معرفات تانية عبر `ADMIN_IDS`.

## التشغيل
- على Vercel: راجع `VERCEL-AR.md` (Framework: Flask، الدالة `api/index.py`، متغيرات البيئة، ثم `/api/telegram/setup` مرة واحدة).
- محليًا: `pip install -r requirements.txt` ثم `python bot.py`.

## الأمان
- التوكن اللي كان مكتوب في الكود القديم مكشوف — أصدر توكن جديد من BotFather وحطه في `TELEGRAM_BOT_TOKEN`.
- لا تشغّل نسختين من البوت بنفس التوكن في نفس الوقت.
