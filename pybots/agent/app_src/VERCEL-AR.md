# تشغيل المشروع على Vercel

المشروع كان شغّال على Railway كـ 5 عمليات منفصلة (3 خدمات Flask على بورتات 8801/8802/8803
+ سيرفر Telegram Bot API محلي + بوت long polling) وتحت مشرف عمليات `supervisor.py`.
Vercel بيشغّل **دالة واحدة** (Framework Preset: Flask)، فالتلات خدمات اتدمجوا في تطبيق
واحد والبوت اتحوّل من long polling إلى Webhook.

المنطق نفسه ما اتغيّرش: نفس المسارات، نفس الردود، نفس قاعدة البيانات ونفس الملفات.

## 0) تحديث: البوت بقى بدون حساب (viscoai)

البوت ما بقاش بيستخدم Mode ولا خدمة الحسابات خالص، ومفيش أي إنشاء حساب:

- **المحادثة**: `GET https://viscoai.7m.pl/ib-m/?text=<الرسالة>&model=<الموديل>` → `{"ok":true,"reply":"..."}`
- **الصور**: `GET https://viscoai.7m.pl/i-img/?text=<الوصف>&ratio=<المقاس>&style=<الستايل>`
  → `{"ok":true,"image_url":"...","expires_in":120}` — البوت بينزّل الصورة ويبعتها لتليجرام فورًا
  (الرابط بيموت بعد دقيقتين).
- **الموديلات** (`/model`): prime-intellect/intellect-4 (الافتراضي)، google/gemma-4-26b-a4b-it،
  nvidia/nemotron-3-ultra-550b-a55b، nvidia/nemotron-3-nano-omni-30b-a3b-reasoning،
  nvidia/nemotron-3.5-lightning، nvidia/nemotron-3.5-super-vl، liquid/lfm-3-1.7b،
  scaledown/toolcall، recursive/flint-v1.1
- **الستايلات** (`/style`): photo (افتراضي)، product، painting، cinematic، 3d، anime، watercolour
- **المقاسات** (`/ratio`): 1:1 (افتراضي)، 4:5، 9:16، 16:9

الأوامر: `/start` `/help` `/model` `/style` `/ratio` `/img <الوصف>` `/stop` `/admin`.
الإعدادات بتتخزن لكل مستخدم في `user_settings` (أعمدة `model`, `img_style`, `img_ratio`).
الكريدت: رسالة محادثة = 1، توليد صورة = 5 (`CHAT_COST` / `IMAGE_COST` في `bot.py`).

**مؤشرات التقدّم**: أول ما توصل رسالة، البوت يبعت رسالة مؤقتة «🤔 جاري التفكير…» وبيعدّلها كل
3 ثواني («🧠 بيرتّب الأفكار… (6 ث)» …) وبعدين بيحوّل نفس الرسالة للرد النهائي بـ `editMessageText`
(ولو الرد أطول من 4000 حرف بيتشال المؤقت والرد بيتقسم على رسايل). وللصور: «🎨 جاري رسم الصورة…»
وبعدها الصورة والمؤقت بيتشال.

**منع تكرار الرد**: `POST /api/telegram/webhook` بقى بيرد على تيليجرام فورًا (أقل من 3 ثواني)
وبيسلّم التحديث لـ `POST /api/telegram/process` (محمي بـ `MODE_BOT_INTERNAL_SECRET`) اللي بينفّذ
الشغل. كده تيليجرام ما بيعيدش إرسال نفس التحديث، وفوق كده `update_id` المتكرر بيتجاهل.
لو الدومين مش متاح للبوت من جوه (أو السر مش مضبوط) بيرجع يعالج في نفس الطلب تلقائيًا.

**الشخصية**: كل رسالة بتتبعت للموديل مع تعليمات ثابتة (`SYSTEM_PROMPT` في `bot.py`) إنه مساعد بناء
مشاريع كبيرة (مواقع/تطبيقات/بوتات/APIs) ويرد بخطوات وكود كامل.

اللي اتشال من البوت: تسجيل الحساب المستقل، المحادثات المحفوظة (/new, /chats, /resume, /survey)،
الرد الصوتي (/voice_on, /voice_off)، وإرسال الملفات والصوتيات — البوت بيرد برسالة توضّح إنها
غير مدعومة حاليًا. الأكواد القديمة بتاعة Mode لسه موجودة في `bot.py` بس مش مستخدمة، ومسارات
`/api/signup` و`/api/call` لسه شغالة لو حبيت تستدعيها مباشرة.

---

## 1) الملفات المضافة

| الملف | الوظيفة |
| --- | --- |
| `api/index.py` | نقطة الدخول الوحيدة على Vercel. موجّه (Router) بيوزّع الطلب على `mode_api_server.py` أو `sarvam_api.py` أو بوت تيليجرام، من غير ما يغيّر مسار الطلب. فيه كمان `/api/telegram/webhook` و`/api/telegram/setup` و`/api/telegram/status`، وفيه `inprocess_call()` اللي بيخلّي البوت يكلّم الخدمات التانية جوه نفس العملية بدل رحلة HTTPS على نفسه. |
| `vercel.json` | تعريف الدالة `api/index.py` (maxDuration 300 ثانية، ذاكرة 1024 ميجا) وضم الملفات المطلوبة وقت التشغيل (`includeFiles`). |

## 2) الملفات اللي اتعدّلت (بس اللي Vercel محتاجه)

- **`bot.py`**
  - `SERVERLESS` بيتفعّل تلقائيًا لما `VERCEL=1`: المعالجة بقت متزامنة جوه نفس الطلب
    (`gate_update` / `callback` / `work` بدل الـ thread pools)، والألبوم بيستنى 2.5 ثانية
    جوه الطلب بدل `threading.Timer`.
  - `process_webhook_update()` جديدة: بتستقبل تحديث تيليجرام، بتمنع تكرار نفس `update_id`
    (جدول `webhook_updates`)، وبعدين بتنفّذ التحديث.
  - `webhook_setup()` جديدة: بتسجّل رابط الـ Webhook عند تيليجرام.
  - مسارات التخزين بقت من متغيرات البيئة: `STATE_DIR` (الافتراضي على Vercel `/tmp/mode-telegram`)،
    `STORAGE_FILE`، `SARVAM_TOKEN_FILE`. مفتاح التشفير: `MODE_BOT_ENCRYPTION_KEY`، ولو مش
    موجود بيتولّد ملف `encryption.key` جديد أول تشغيل بدل ما الكود يقع.
  - عناوين الخدمات بقت من متغيرات البيئة: `MODE_API_URL` / `MODE_STREAM_URL` /
    `MODE_ACCOUNTS_URL`، والافتراضي على Vercel هو رابط النشر نفسه. وعلى Vercel النداءات
    الداخلية (`_post`) بقت بتحصل **جوه نفس العملية** عبر `INPROCESS` (من غير HTTP ولا cold
    start ولا اعتماد على إن الدومين متاح للبوت من جوه).
  - `ffmpeg` بقى بيتحدد تلقائيًا (`FFMPEG_BIN` ← `ffmpeg` على PATH ← حزمة `imageio-ffmpeg`)
    لأن Vercel مفيهوش `/usr/bin/ffmpeg`.
  - `read_credential` بقت بترجّع سلسلة فاضية بدل ما ترمي `KeyError` لو المتغير مش موجود.
- **`sarvam_api.py`**: مسار `accounts_store.json` بيستخدم `/tmp/mode-accounts` على Vercel،
  والكتابة بتعمل إنشاء للمجلد تلقائيًا، و`/api/internal/bot-signup` بقى يقبل الطلب من البوت
  على Vercel بشرط تطابق `MODE_BOT_INTERNAL_SECRET` (لأن الاتصال بقى عبر HTTPS مش loopback).
- **`sarvam_signup.py`**: `TOKEN_FILE` بيستخدم `/tmp/sarvam_tokens.json` على Vercel.
- **`requirements.txt`**: اتضاف سطر واحد `imageio-ffmpeg==0.8.2` (مصدر `ffmpeg` للصوت).

الملفات `start.sh` و`supervisor.py` و`health_watch.py` اتسابت زي ما هي (بتاعة Railway،
ومش بتأثر على النشر على Vercel).

---

## 3) متغيرات البيئة في Vercel

روح لـ Project → Settings → Environment Variables:

| المتغير | مطلوب | القيمة / الملاحظة |
| --- | --- | --- |
| `TELEGRAM_BOT_TOKEN` | نعم | توكن البوت من BotFather. |
| `TELEGRAM_WEBHOOK_SECRET` | مفضّل | أي نص عشوائي طويل. تيليجرام بيبعته مع كل تحديث والبوت بيرفض أي طلب مش مطابق. |
| `MODE_BOT_INTERNAL_SECRET` | نعم | سر داخلي بين البوت وخدمة الحسابات. نفس القيمة بتُستخدم في `?secret=` لتسجيل الـ Webhook. |
| `MODE_SHARED_PASSWORD` | نعم | كلمة سر الحساب المشترك (نفس اللي في `shared-password` قديمًا). |
| `MODE_ENCRYPTION_KEY` | نعم | مفتاح تشفير كلمات سر الحسابات في `sarvam_api.py` (أي نص قوي خاص بك). |
| `MODE_BOT_ENCRYPTION_KEY` | مفضّل | مفتاح Fernet للبوت: `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`. لو مش موجود البوت بيولّد واحد لكل نسخة. |
| `ADMIN_IDS` | لا | معرّفات إضافية للأدمن مفصولة بفاصلة (الأدمن `8945731220` مضاف افتراضيًا). |
| `MODE_API_URL` / `MODE_STREAM_URL` / `MODE_ACCOUNTS_URL` | لا | مش مطلوبة على Vercel: البوت بينادي الخدمات جوه نفس العملية. موجودة للتوافق فقط. |
| `TELEGRAM_WEBHOOK_URL` | لا | رابط الـ Webhook لو عايز تغيّره. الافتراضي `https://<دومين المشروع>/api/telegram/webhook`. |
| `STATE_DIR` / `STORAGE_FILE` | لا | لتغيير مكان التخزين. الافتراضي `/tmp/mode-telegram` و`/tmp/mode-accounts/accounts_store.json`. |
| `FFMPEG_BIN` | لا | مسار ffmpeg لو عايز تستخدم نسخة معيّنة بدل اللي في `imageio-ffmpeg`. |
| `MAX_ACCOUNTS_PER_IP` | لا | الافتراضي 3 (زي الأصل). |
| `SARVAM_OTP_TIMEOUT` | لا | ثواني انتظار كود التسجيل من البريد المؤقت. الافتراضي على Vercel 100 (180 على السيرفر العادي). |
| `SARVAM_OTP_RETRIES` | لا | عدد محاولات إعادة إرسال الكود. الافتراضي على Vercel 2 (3 على السيرفر العادي). |

> `TELEGRAM_LOCAL_API` لازم يفضل غير مضبوط (0) — سيرفر Telegram Bot API المحلي مش موجود على Vercel.

---

## 4) خطوات النشر

1. ارفع محتوى مجلد `Mode-Agent-Bot` (هو اللي فيه `vercel.json` و`api/index.py`) على GitHub.
2. Vercel → **Add New → Project** → اختار الريبو → **Root Directory = `Mode-Agent-Bot`**
   (لو رفعت المجلد نفسه في جذر الريبو سيبها فاضية).
3. Framework Preset: Vercel بيكتشف **Flask** تلقائيًا من `requirements.txt` — لو مش متحدد،
   اختاره يدويًا. Build Command وOutput Directory: سيبهم فاضيين.
4. ضيف متغيرات البيئة من الجدول فوق (Production + Preview).
5. **Deploy**.
6. بعد ما يخلص النشر، سجّل الـ Webhook مرة واحدة:

   ```
   https://<دومين-المشروع>/api/telegram/setup?secret=<MODE_BOT_INTERNAL_SECRET>
   ```

   المفروض يرجّع `{"ok": true, ...}`. للتأكد:

   ```
   https://<دومين-المشروع>/api/telegram/status?secret=<MODE_BOT_INTERNAL_SECRET>
   ```

   وللتجربة السريعة: `GET /health` و`GET /api/endpoints`.

> مهم: لازم **Deployment Protection** تكون مقفولة على الـ Production (Settings → Deployment Protection)
> لأن تيليجرام نفسه لازم يوصل لـ `/api/telegram/webhook` من الإنترنت.
> `GET /health` بيرجّع كمان `missing_env` — أسماء متغيرات البيئة الناقصة (من غير قيم).

---

## 4.1) لو إنشاء الحساب المستقل فشل

- الحساب المستقل بيتعمل أول ما المستخدم يبعت أول رسالة: بريد مؤقت ← كود ← تسجيل ← JWT.
  ده بيستخدم `urllib` في `sarvam_signup.py`، واللي بيدوّر على شهادات TLS في نظام التشغيل.
  في Vercel الشهادات دي مش موجودة، فكل الطلبات كانت بتفشل بـ `CERTIFICATE_VERIFY_FAILED`
  والبوت يرد «تعذر تجهيز حسابك المستقل». الحل: `_ssl_ctx()` بقى يستخدم حزمة شهادات `certifi`
  (اللي `requests` شغّالة بيها أصلًا) ويرجع لشهادات النظام لو مش موجودة.
- السبب الحقيقي لأي فشل بيظهر في **Runtime Logs** على Vercel بهذا الشكل:
  `account provisioning failed status=502 detail=...` — و`/api/internal/bot-signup` بيرجّع نفس التفصيل في `detail`.
- لو الرسالة `provider_rate_limited` فالسبب من مزوّد البريد/سارفام مش من الكود؛ استنى المدة المذكورة.
- لو الرسالة `إعداد إنشاء الحسابات غير مكتمل` فالمتغير `MODE_BOT_INTERNAL_SECRET` مش مضبوط.
- **الأدمن بيشوف السبب التقني في نفس رسالة البوت**: بيتضاف سطر
  `(سبب تقني: HTTP 502 — ...)` لأن `is_admin(uid)` صحيح. باقي المستخدمين بيشوفوا الرسالة العادية.
- لفحص الاتصال من داخل Vercel من غير إنشاء أي حساب:
  `https://<دومين-المشروع>/api/telegram/selftest?secret=<MODE_BOT_INTERNAL_SECRET>`
  بيرجّع حالة كل مزوّد بريد + سارفام + مكان حزمة الشهادات + مدة انتظار الكود.

---

## 5) حاجات لازم تعرفها (حدود Vercel)

- **التخزين مؤقت**: القرص على Vercel بيتفضّى مع كل نسخة جديدة من الدالة. يعني
  `bot.sqlite3` (المستخدمين، الكريدت، المحادثات) و`accounts_store.json` و`encryption.key`
  ممكن يضيعوا في أي وقت. لو محتاج بيانات ثابتة لازم تخزين خارجي (قاعدة بيانات/Redis)
  — وده مش جزء من التعديل الحالي.
- **مدة التنفيذ**: أقصى مدة للدالة 300 ثانية (`maxDuration` في `vercel.json`). الردود
  الطويلة أوي من Mode ممكن تتقطع. تقدر تزوّدها لحد 800 على خطة Pro.
- **رد الـ Webhook**: المعالجة بتحصل جوه نفس الطلب، وتيليجرام ممكن يعيد إرسال نفس التحديث
  لو الرد اتأخر — التكرار متجاهَل بجدول `webhook_updates`.
- **/stop**: مش هيوقف رد شغّال في نسخة تانية من الدالة (كل نسخة ليها الذاكرة بتاعتها)؛
  بيبعت طلب الإيقاف لـ Mode زي الأصل.
- **الألبومات**: الصور اللي بتيجي في مجموعة واحدة ممكن تتفصل لطلبات منفصلة لأن كل تحديث
  ممكن يوصل لنسخة مختلفة من الدالة.
- **السعة**: `WORKERS=48` و`MAX_REQUESTS=200` في `bot.py` كانت لسيرفر واحد شغّال دايمًا؛
  على Vercel السعة بتتحكم فيها خطة الحساب (عدد النسخ المتزامنة).
- **الملفات الكبيرة**: سيرفر Telegram المحلي كان بيسمح بملفات لحد 100 ميجا؛ على Vercel
  البوت بيستخدم `api.telegram.org` فالحد 20 ميجا.
