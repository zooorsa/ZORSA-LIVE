# Zorsa Live — MVP Starter Project

مشروع **Zorsa Live** الرياضي الثنائي  اللغة (عربي / إنجليزي) مصمم للعمل بأقل تدخل يدوي وباستخدام خدمات مجانية بالكامل:
- **GitHub** + **GitHub Actions** لجلب البيانات ورصد الترند وبناء الموقع تلقائياً.
- **Cloudflare Pages** للاستضافة المجانية السريعة.
- **Telegram Bot** (اختياري) لإرسال إشعارات حالة التحديث.
- **Google AdSense Ready** (أماكن إعلانات جاهزة + صفحات السياسات + `ads.txt` + `sitemap.xml` + `SportsEvent` Schema).

## 1. التشغيل المحلي للتجربة
```bash
python3 scripts/fetch_data.py
python3 scripts/generate_site.py
```
ستجد الموقع الجاهز داخل مجلد `dist/`.

## 2. الرفع على GitHub
1. أنشئ مستودعاً جديداً باسم `zorsa-live` على GitHub.
2. ارفع جميع ملفات هذا المجلد إلى المستودع.
3. من **Settings → Secrets and variables → Actions** أضف (اختيارياً في البداية):
   - `FOOTBALL_DATA_API_KEY` (من موقع football-data.org المجاني)
   - `GEMINI_API_KEY` (إذا أردت تفعيل توليد المقالات لاحقاً)
   - `TELEGRAM_BOT_TOKEN` و `TELEGRAM_CHAT_ID` (لتنبيهات الحالة)

## 3. النشر المجاني على Cloudflare Pages
1. ادخل إلى **Cloudflare Pages** واربطه بمستودع `zorsa-live`.
2. إعدادات البناء:
   - **Build command:** `python3 scripts/generate_site.py`
   - **Build output directory:** `dist`
3. اضغط **Save and Deploy**.

## 4. التقديم على Google AdSense لاحقاً
1. اربط نطاقاً خاصاً (`zorsalive.com` مثلاً) لأن AdSense يطلب غالباً نطاقاً مخصصاً.
2. أضف رابط `https://yourdomain.com/sitemap.xml` في **Google Search Console**.
3. بعد الموافقة على AdSense، عدّل `data/site_config.json` وضع رقم الناشر (`ca-pub-...`) واجعل `"adsense_enabled": true` ثم حدّث ملف `ads.txt`.
