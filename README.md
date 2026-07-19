# مکانیک همراه

وب‌اپلیکیشن مدیریت تعمیرگاه و تعویض‌روغنی (Django + PWA).

## مستندات

مستندات کامل و بصری پروژه:

- **[docs/index.html](docs/index.html)** — راهنمای HTML همه بخش‌ها (در مرورگر باز کنید)
- [docs/FEATURES.md](docs/FEATURES.md) — جزئیات قابلیت‌ها و API
- [docs/ops-cron.md](docs/ops-cron.md) — Cron یادآور و چک‌لیست پروداکشن

## اجرا

```bash
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

مسیرهای اصلی:

- `/` لندینگ
- `/auth/` ورود و ثبت‌نام OTP
- `/workshop/` پنل کارگاه
- `/tools/` ابزارهای مشتری
- `/w/<slug>/` پروفایل عمومی کارگاه
- `/pricing/` قیمت‌گذاری
- `/payments/` درگاه پرداخت
