# EdgeChat API for Vercel

مشروع JavaScript يحوّل عميل Python إلى API قابل للنشر على Vercel. يعمل كوسيط (proxy) مع الخادم الأصلي ولا يستضيف نموذج الذكاء الاصطناعي بنفسه.

## المسارات

- `GET /api/models` — جلب قائمة النماذج من الخادم الأصلي.
- `GET /api/sessions` — جلب الجلسات.
- `POST /api/chat` — إرسال رسالة إلى النموذج.
- `GET /api/health` — فحص أن واجهة Vercel تعمل.

## نشر المشروع

1. ارفع محتويات هذا المجلد إلى مستودع GitHub.
2. افتح Vercel واختر **Add New Project** ثم اربط المستودع.
3. اترك إعدادات البناء الافتراضية، ثم اضغط **Deploy**.
4. بعد اكتمال النشر، استخدم رابط مشروعك مع المسارات الموضحة أعلاه.

لا يحتاج المشروع إلى تثبيت حزم خارجية. يتطلب Node.js 18.18 أو أحدث.

## متغيرات البيئة الاختيارية

من Vercel افتح Project Settings ثم Environment Variables:

- `EDGECHAT_UPSTREAM_URL`: رابط الخادم الأصلي. القيمة الافتراضية: `https://api-v1-dpd22qabo5n6.edgeone.dev`
- `API_ACCESS_KEY`: مفتاح اختياري لحماية API. عند ضبطه، يجب إرسال المفتاح مع كل طلب إلى `/api/models` و`/api/sessions` و`/api/chat` عبر `x-api-key` أو Bearer token.
- `CORS_ORIGIN`: النطاق المسموح له باستخدام API من المتصفح. القيمة الافتراضية `*`.

بعد تغيير متغيرات البيئة، أعد النشر Redeploy.

## أمثلة الاستخدام

### جلب النماذج

```bash
curl https://YOUR-PROJECT.vercel.app/api/models
```

### إرسال رسالة

```bash
curl -X POST https://YOUR-PROJECT.vercel.app/api/chat \
  -H "Content-Type: application/json" \
  -d '{
    "model": "MODEL_NAME",
    "messages": [
      {"role": "user", "content": "مرحبا"}
    ],
    "session_id": "my-session-1",
    "stream": false
  }'
```

### طلب بث

استخدم نفس طلب `/api/chat` واجعل `stream` تساوي `true`. إذا كان الخادم الأصلي يدعم SSE فسيتم تمرير البث إلى العميل.

### استخدام مفتاح الحماية

```bash
curl https://YOUR-PROJECT.vercel.app/api/models \
  -H "x-api-key: YOUR_API_ACCESS_KEY"
```

## ملاحظات

- المشروع لا يخزّن المحادثات محلياً؛ إدارة الجلسات تبقى لدى الخادم الأصلي.
- عند تلقي الخادم الأصلي خطأ `400` أو `422` في صيغة `messages`، يجرب المشروع تلقائياً صيغة `message` و`prompt` للتوافق مع نسخ API المختلفة.
- قيمة `maxDuration` في `vercel.json` مضبوطة على 60 ثانية لمسار الدردشة. الحد الفعلي يعتمد على خطة Vercel.
