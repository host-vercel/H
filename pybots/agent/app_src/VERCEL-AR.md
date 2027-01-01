# تشغيل المشروع على Vercel

بوت تيليجرام لبناء المشاريع (محادثة + توليد صور) بدون أي حساب أو توكن.
المشروع اتشال منه خدمة Mode/سارفام القديمة بالكامل (الحسابات، المحادثات، الملفات، الصوتيات).

## 1) الملفات

| الملف | الوظيفة |
| --- | --- |
| `api/index.py` | نقطة الدخول الوحيدة: `webhook` و`process` و`setup` و`status` و`/health`. |
| `bot.py` | البوت نفسه: أوامر، أزرار، كريدت، أدمن، قناة اشتراك، مؤشرات التقدّم، الاتصال بموديلات viscoai. |
| `vercel.json` | `framework: flask` + الدالة `api/index.py` (maxDuration 300، ذاكرة 1024، `includeFiles: bot.py`). |
| `requirements.txt` | Flask + requests وبس (مفيش gunicorn ولا httpx ولا cryptography ولا ffmpeg). |
| `.python-version` | 3.12. |

## 2) متغيرات البيئة

| المتغير | مطلوب | الملاحظة |
| --- | --- | --- |
| `TELEGRAM_BOT_TOKEN` | نعم | توكن البوت من BotFather. |
| `TELEGRAM_WEBHOOK_SECRET` | مفضّل | نص عشوائي؛ تيليجرام بيبعته مع كل تحديث والبوت بيرفض غير المطابق. |
| `MODE_BOT_INTERNAL_SECRET` | لا | سر النداء الداخلي بين `webhook` و`process` (وكذلك حماية `setup`/`status`). لو مش موجود، السر بيتولّد تلقائيًا من توكن البوت — بس ساعتها `/api/telegram/setup` مش هيتفتح، فالأفضل تحطه. |
| `ADMIN_IDS` | لا | معرّفات أدمن إضافية مفصولة بفاصلة (الأدمن `8945731220` مضاف افتراضيًا). |
| `STATE_DIR` | لا | مكان قاعدة البيانات. الافتراضي على Vercel `/tmp/mode-telegram`. |

> مفيش أي متغيرات تانية مطلوبة. `TELEGRAM_LOCAL_API` اتشال (مفيش سيرفر تيليجرام محلي).

## 3) النشر

1. ارفع محتوى مجلد `Mode-Agent-Bot` على GitHub.
2. Vercel → **Add New → Project** → Root Directory = `Mode-Agent-Bot` (Framework Preset = **Flask** تلقائيًا).
3. ضيف `TELEGRAM_BOT_TOKEN` و`TELEGRAM_WEBHOOK_SECRET` و`MODE_BOT_INTERNAL_SECRET` ثم **Deploy**.
4. بعد النشر سجّل الـ Webhook مرة واحدة:

   ```
   https://<دومين-المشروع>/api/telegram/setup?secret=<MODE_BOT_INTERNAL_SECRET>
   ```

   للتأكد: `https://<دومين-المشروع>/api/telegram/status?secret=<MODE_BOT_INTERNAL_SECRET>`

> مهم: **Deployment Protection** لازم تكون مقفولة على Production لأن تيليجرام نفسه لازم يوصل
> لـ `/api/telegram/webhook`، ولأن البوت بيسلّم التحديث لنفسه على `/api/telegram/process`.

## 4) أوامر البوت

`/start` `/help` — القائمة
`/model` — اختيار موديل المحادثة (9 موديلات، الافتراضي `prime-intellect/intellect-4`)
`/style` — ستايل الصور (photo, product, painting, cinematic, 3d, anime, watercolour)
`/ratio` — مقاس الصور (1:1, 4:5, 9:16, 16:9)
`/img <الوصف>` — توليد صورة
`/stop` — إلغاء طلب منتظر
`/admin` — لوحة الأدمن (حظر/كريدت/إذاعة/صيانة/قناة الاشتراك)

الكريدت: رسالة محادثة = 1، صورة = 5 (`CHAT_COST` / `IMAGE_COST` في `bot.py`).

## 5) إزاي بيشتغل

- **المحادثة**: `GET https://viscoai.7m.pl/ib-m/?text=…&model=…` → `{"ok":true,"reply":"…"}`.
  الرسالة بتتبعت مع `SYSTEM_PROMPT` (مساعد بناء مشاريع كبيرة: مواقع/تطبيقات/بوتات/APIs).
- **الصور**: `GET https://viscoai.7m.pl/i-img/?text=…&ratio=…&style=…` → `image_url` (بينتهي بعد 120 ثانية)
  → البوت بينزّل الصورة ويبعتها `sendPhoto` فورًا.
- **مؤشرات التقدّم**: رسالة مؤقتة «🤔 جاري التفكير…» بتتعدّل كل 3 ثواني
  («🧠 بيرتّب الأفكار… (3 ث)» …) وبعدين بتتحول للرد النهائي بـ `editMessageText`.
  الردود الأطول من 4000 حرف بتتقسم على رسايل عند فواصل الأسطر.
- **منع تكرار الرد**: `webhook` بيرد على تيليجرام فورًا (أقل من 3 ثواني) وبيسلّم التحديث لـ
  `POST /api/telegram/process` في استدعاء منفصل، وكمان `update_id` المتكرر بيتجاهل (جدول
  `webhook_updates`). لو التسليم فشل بيرجع يعالج في نفس الطلب تلقائيًا.

## 6) حدود Vercel

- **التخزين مؤقت**: القرص بيتفضّى مع كل نسخة جديدة، فـ `bot.sqlite3` (المستخدمين، الكريدت،
  الإعدادات، جدول منع التكرار) ممكن يضيع. لو محتاج بيانات ثابتة لازم تخزين خارجي.
- **مدة الدالة 300 ثانية** (`maxDuration`)، وممكن تزوّدها لحد 800 على خطة Pro.
- إرسال الملفات والرسائل الصوتية غير مدعوم حاليًا (البوت بيرد برسالة توضّح كده).
