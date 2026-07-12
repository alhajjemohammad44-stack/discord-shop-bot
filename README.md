# Discord Bot Shop System

بوت ديسكورد Python لبيع منتجات رقمية مع إدارة كاملة من داخل الديسكورد.

## التثبيت المحلي

```bash
pip install -r requirements.txt
python bot.py
```

## الرفع على استضافة مجانية

### الطريقة الأولى: Render (مجاني)

1. **افتح حساب على [render.com](https://render.com)**
2. **اضغط New → Background Worker**
3. **اربط GitHub أو ارفع المجلد**
4. **اختر Python**
5. **في الـ Build Command:**
   ```
   pip install -r requirements.txt
   ```
6. **في الـ Start Command:**
   ```
   python main.py
   ```
7. **أضف المتغيرات البيئية (Environment Variables):**
   - `DISCORD_TOKEN`: توكن البوت
8. **اضغط Create Background Worker**

---

### الطريقة الثانية: Railway (مجاني)

1. **افتح حساب على [railway.app](https://railway.app)**
2. **اضغط New Project → Deploy from GitHub**
3. **اختر المشروع**
4. **في الـ Settings → Environment Variables:**
   - `DISCORD_TOKEN`: توكن البوت
5. **سيعمل تلقائياً!**

---

### الطريقة الثالثة: Koyeb (مجاني)

1. **افتح حساب على [koyeb.com](https://koyeb.com)**
2. **اضغط Create App → Git**
3. **اختر المشروع**
4. **في الـ Environment Variables:**
   - `DISCORD_TOKEN`: توكن البوت
5. **في الـ Build Command:**
   ```
   pip install -r requirements.txt
   ```
6. **في الـ Run Command:**
   ```
   python main.py
   ```

---

### الطريقة الرابعة: Oracle Cloud (مجاني دائماً)

1. **افتح حساب على [cloud.oracle.com](https://cloud.oracle.com)**
2. **أنشئ Instance مجانية (Always Free)**
3. **ثبّت Python و pip**
4. **ارفع المجلد**
5. **شغّل البوت بـ `python main.py`**
6. **استخدم `screen` أو `tmux` للعمل 24/7**

---

## بعد الرفع

### 1. أضف البوت للسيرفر
- افتح [Discord Developer Portal](https://discord.com/developers/applications)
- اذهب إلى OAuth2 → URL Generator
- اختر `bot` و `applications.commands`
- اختر الصلاحيات المطلوبة
- انسخ الرابط وأضف البوت

### 2. الإعداد من داخل الديسكورد
```
!setup
```
ثم اختر الرومات والرتب بالضغط على الأزرار.

### 3. أوامر مهمة
| الأمر | الوصف |
|-------|-------|
| `!setup` | فتح لوحة الإعدادات |
| `!settings` | عرض الإعدادات الحالية |
| `!add-product` | إضافة منتج |
| `!shop` | عرض المتجر |
| `!ticket-panel` | إرسال زر فتح التكتات |

## الملفات
```
discord-shop-bot/
├── bot.py              # البوت الرئيسي
├── main.py             # نقطة الدخول
├── config.py           # الإعدادات
├── requirements.txt    # المتطلبات
├── Procfile            # لـ Render/Railway
├── .env                # المتغيرات البيئية
├── cogs/               # الـ Cogs
├── database/           # قاعدة البيانات
└── utils/              # الأدوات المساعدة
```

## ملاحظات
- البوت يعمل 24/7 على الاستضافة المجانية
- جميع الإعدادات من داخل الديسكورد بـ `!setup`
- قاعدة البيانات SQLite (ملف shop.db)
