# مستندات قابلیت‌های مکانیک همراه

> **نسخه:** 2.0  
> **تاریخ:** ۱۴۰۴/۰۴/۰۶  
> **دامنه:** وب (Django) + اپ موبایل (Flutter) + API (DRF)

---

## فهرست

1. [معرفی](#۱-معرفی)
2. [نقش‌های کاربری](#۲-نقش‌های-کاربری)
3. [قابلیت‌های مشتری](#۳-قابلیت‌های-مشتری)
4. [قابلیت‌های کارگاه](#۴-قابلیت‌های-کارگاه)
5. [تعامل دوطرفه](#۵-تعامل-دوطرفه)
6. [API مرجع](#۶-api-مرجع)
7. [اپ موبایل](#۷-اپ-موبایل)
8. [یادآور SMS خودکار](#۸-یادآور-sms-خودکار)
9. [مدل‌های داده](#۹-مدل‌های-داده)
10. [راه‌اندازی و Cron](#۱۰-راه‌اندازی-و-cron)
11. [نقشه راه بعدی](#۱۱-نقشه-راه-بعدی)
12. [تقویم جلالی](#۱۲-تقویم-جلالی)

---

## ۱. معرفی

**مکانیک همراه** پلتفرم مدیریت تعمیرگاه و ابزارهای خودرو است. دو نقش اصلی دارد:

| نقش | هدف |
|-----|------|
| **مشتری خودرو** | ابزارهای رایگان، ثبت خودرو، دفترچه سرویس، رزرو نوبت |
| **صاحب کارگاه** | مدیریت مشتری، خودرو، فاکتور، یادآور، نوبت‌ها |

ارزش تمایز: **اتصال خودکار مشتری ↔ کارگاه** از طریق پلاک و شماره موبایل، بدون نیاز به ورود دستی داده تکراری.

---

## ۲. نقش‌های کاربری

### مشتری (`CustomerProfile`)

- ثبت‌نام/ورود با OTP (موبایل + کد ملی)
- دسترسی به ابزارها، بلاگ، GPS، جستجوی کارگاه
- ثبت خودرو شخصی (`CustomerVehicle`)
- مشاهده دفترچه سرویس و فاکتورهای کارگاه
- رزرو نوبت آنلاین
- ثبت نظر به کارگاه

### صاحب کارگاه (`WorkshopOwnerProfile`)

- ثبت‌نام/ورود با OTP
- داشبورد کارگاه
- مدیریت مشتریان، خودروها، فاکتورها
- برنامه سرویس خودرو (`VehicleServicePlan`)
- یادآور سرویس + ارسال SMS خودکار
- تأیید/رد نوبت‌های مشتریان
- ابزارهای فنی (قیمت قطعه، اجرت، OBD و…)

---

## ۳. قابلیت‌های مشتری

### ۳.۱ ابزارهای رایگان (`/tools/`)

| ابزار | Slug | توضیح |
|-------|------|--------|
| تخمین قیمت سرویس | `price-estimate` | برآورد هزینه سرویس |
| محاسبه تعویض روغن | `oil-interval` | فاصله تا سرویس بعدی |
| فشار باد تایر | `tire-pressure` | PSI استاندارد |
| مصرف سوخت | `fuel-consumption` | لیتر در ۱۰۰ کیلومتر |
| چک‌لیست سرویس | `maintenance-checklist` | اقلام دوره‌ای |
| یادآور شخصی | `service-reminder` | یادآور محلی (آفلاین) |
| جستجوی کارگاه | `find-workshop` | لیست + امتیاز + رزرو نوبت |
| ردیاب GPS | `gps` | خرید و مدیریت ردیاب |
| راهنماهای فنی | `obd-codes`, `warning-lights`, … | مرجع |
| دستیار علائم | `ai-symptom` | احتمال خرابی + فوریت + CTA نوبت |
| راهنمای هوشمند OBD | `ai-obd-guide` | توضیح ساده کد/چراغ + شدت |

### ۳.۲ خودروهای من

- ثبت پلاک، برند، مدل، سال، کیلومتر
- تعیین خودرو اصلی
- **API:** `GET/POST /api/me/vehicles/`
- **API:** `PATCH /api/me/vehicles/<id>/` — به‌روزرسانی کیلومتر

### ۳.۳ دفترچه سرویس دیجیتال

مشتری سوابق سرویس کارگاه‌هایی را می‌بیند که:

1. خودرو کارگاه به `CustomerVehicle` او لینک شده، **یا**
2. پلاک خودرو + موبایل مشتری با رکورد کارگاه مطابقت دارد

**محتوا برای هر کارگاه:**

- فاکتورها (شماره، مبلغ، وضعیت، اقلام)
- برنامه سرویس (سررسید کیلومتر/تاریخ)
- دکمه رزرو نوبت
- توضیح هوشمند (خلاصه به زبان ساده + یادآور)

**API:** `GET /api/me/service-book/`

### ۳.۴ رزرو نوبت

- انتخاب کارگاه (از جستجو یا دفترچه سرویس)
- نوع خدمت: روغن، ترمز، دیاگ، عمومی، سایر
- تاریخ شمسی + ساعت اختیاری
- انتخاب خودرو (اختیاری)
- SMS تأیید به مشتری و اعلان به صاحب کارگاه

**API:**

- `GET /api/me/appointments/` — لیست نوبت‌ها
- `POST /api/me/appointments/` — ثبت نوبت
- `POST /api/me/appointments/<id>/cancel/` — لغو

**وضعیت‌های نوبت:**

| کد | معنی |
|----|------|
| `pending` | در انتظار تأیید کارگاه |
| `confirmed` | تأیید شده |
| `rejected` | رد شده |
| `completed` | انجام شده |
| `cancelled` | لغو شده |

### ۳.۵ نظر به کارگاه

- امتیاز ۱–۵ + متن نظر
- یک نظر per مشتری per کارگاه
- **API:** `POST /api/workshop/<id>/review/`

---

## ۴. قابلیت‌های کارگاه

### ۴.۱ داشبورد

آمار لحظه‌ای:

- تعداد مشتریان فعال
- فاکتور امروز
- یادآورهای فعال
- درآمد امروز
- امتیاز و وضعیت لیست ویژه

**API:** `GET /api/workshop/dashboard/`

### ۴.۲ مشتریان

- ثبت نام + موبایل (یکتا per کارگاه)
- **API:** `GET/POST /api/workshop/customers/`

### ۴.۳ خودروها

- ثبت خودرو برای هر مشتری
- لینک خودکار به `CustomerVehicle` مشتری (با تطابق پلاک + موبایل)
- برنامه سرویس per خودرو
- **API:** `GET/POST /api/workshop/vehicles/`
- **API:** `GET/POST /api/workshop/vehicles/<id>/services/`

### ۴.۴ فاکتور

- شماره خودکار روزانه (`YYYYMMDD-001`)
- چند قلم per فاکتور
- وضعیت: `paid` / `pending`
- **API:** `GET/POST /api/workshop/invoices/`

### ۴.۵ یادآور سرویس

- عنوان، تاریخ سررسید، کیلومتر سررسید
- اتصال به مشتری/خودرو
- علامت‌گذاری انجام‌شده
- **API:** `GET/POST /api/workshop/reminders/`
- **API:** `PATCH /api/workshop/reminders/<id>/`

### ۴.۶ مدیریت نوبت‌ها

- مشاهده درخواست‌های مشتری
- تأیید یا رد (SMS به مشتری)
- **API:** `GET /api/workshop/appointments/`
- **API:** `PATCH /api/workshop/appointments/<id>/` — `{ "status": "confirmed" }`

### ۴.۷ لیست ویژه

- شرط: حداقل ۳ نظر + میانگین ۴ از ۵
- فعال‌سازی ۳۰ روزه
- **API:** `POST /api/workshop/featured-upgrade/`

---

## ۵. تعامل دوطرفه

```
مشتری ثبت خودرو (پلاک + موبایل)
        ↓
کارگاه ثبت مشتری (همان موبایل) + خودرو (همان پلاک)
        ↓
سیستم لینک خودکار: workshop.Vehicle.customer_vehicle → CustomerVehicle
        ↓
فاکتور صادر می‌شود → در دفترچه سرویس مشتری نمایش داده می‌شود
        ↓
یادآور سررسید → SMS به مشتری
        ↓
مشتری رزرو نوبت → کارگاه تأیید/رد → SMS به مشتری
```

**تابع لینک:** `workshop.services.sync_customer_vehicle_links(user)`  
**زمان اجرا:** هنگام مشاهده دفترچه سرویس، ثبت خودرو، یا صدور فاکتور

---

## ۶. API مرجع

پایه: `/api/`  
احراز هویت: JWT Bearer Token

### Auth

| Method | Path | نقش |
|--------|------|-----|
| POST | `/auth/customer/register/` | عمومی |
| POST | `/auth/customer/login/` | عمومی |
| POST | `/auth/customer/verify/` | عمومی |
| POST | `/auth/workshop/register/` | عمومی |
| POST | `/auth/workshop/login/` | عمومی |
| POST | `/auth/workshop/verify/` | عمومی |
| POST | `/auth/token/refresh/` | عمومی |
| GET | `/auth/me/` | احراز شده |

### مشتری

| Method | Path |
|--------|------|
| GET/POST | `/me/vehicles/` |
| PATCH | `/me/vehicles/<id>/` |
| GET | `/me/service-book/` |
| GET/POST | `/me/appointments/` |
| POST | `/me/appointments/<id>/cancel/` |

### کارگاه

| Method | Path |
|--------|------|
| GET | `/workshop/dashboard/` |
| GET/POST | `/workshop/customers/` |
| GET/POST | `/workshop/vehicles/` |
| GET/POST | `/workshop/vehicles/<id>/services/` |
| GET/POST | `/workshop/invoices/` |
| GET/POST | `/workshop/reminders/` |
| PATCH | `/workshop/reminders/<id>/` |
| GET | `/workshop/appointments/` |
| PATCH | `/workshop/appointments/<id>/` |
| POST | `/workshop/featured-upgrade/` |
| POST | `/workshop/<id>/review/` |

### نمونه: ثبت نوبت

```json
POST /api/me/appointments/
{
  "workshop_id": 1,
  "customer_vehicle_id": 3,
  "service_type": "oil",
  "preferred_date": "1404/04/15",
  "preferred_time": "10:30",
  "notes": "تعویض روغن موتور"
}
```

### نمونه: تأیید نوبت توسط کارگاه

```json
PATCH /api/workshop/appointments/5/
{
  "status": "confirmed",
  "workshop_notes": "ساعت ۱۰:۳۰ آماده باشید"
}
```

---

## ۷. اپ موبایل

مسیر پروژه: `mobile/`

### اعلان‌ها (Push Notification Permission)

پس از **اولین ورود موفق** (OTP)، bottom sheet درخواست فعال‌سازی اعلان نمایش داده می‌شود.

- پکیج: `permission_handler`
- سرویس: `mobile/lib/core/notifications/notification_service.dart`
- UI: `notification_permission_listener.dart`
- Android: `POST_NOTIFICATIONS` در `AndroidManifest.xml`

### ناوبری مشتری

| تب | مسیر |
|----|------|
| ابزارها | `/home` |
| خودرو | `/vehicles` |
| مقالات | `/blog` |
| پروفایل | `/profile` |

### صفحات اضافی مشتری

| صفحه | مسیر |
|------|------|
| دفترچه سرویس | `/service-book` |
| نوبت‌های من | `/appointments` |
| رزرو نوبت | `/appointments/book` |

### ناوبری کارگاه

| تب | مسیر |
|----|------|
| داشبورد | `/home` |
| مقالات | `/blog` |
| ابزارها | `/tools` |
| پروفایل | `/profile` |

### صفحات پنل کارگاه

| صفحه | مسیر |
|------|------|
| مشتریان | `/workshop/customers` |
| فاکتورها | `/workshop/invoices` |
| فاکتور جدید | `/workshop/invoices/new` |
| خودروها | `/workshop/vehicles` |
| یادآورها | `/workshop/reminders` |
| نوبت‌ها | `/workshop/appointments` |

### Repository ها

- `features/customer/data/customer_repository.dart`
- `features/workshop/data/workshop_repository.dart`

---

## ۸. یادآور SMS خودکار

### منطق

روزانه بررسی می‌شود:

1. **ServiceReminder** — `due_date <= امروز` یا `due_km <= کیلومتر فعلی خودرو`
2. **VehicleServicePlan** — `next_due_date` یا `next_due_km` سررسید شده

هر یادآور حداکثر **یک SMS در روز** ارسال می‌کند (`last_notified_at`).

### اجرا

```bash
python manage.py send_service_reminders
```

### Cron پیشنهادی (روزانه ۹ صبح)

```
0 9 * * * cd /path/to/mechanic_hamrah && python manage.py send_service_reminders
```

یا با `django-crontab` در `settings.py`:

```python
CRONJOBS = [
    ('0 9 * * *', 'django.core.management.call_command', ['send_service_reminders']),
]
```

### پیش‌نیاز SMS

متغیر محیطی:

```
KAVENEGAR_API_KEY=your-api-key
```

بدون API Key، پیام در `WorkshopSmsLog` ثبت می‌شود ولی ارسال نمی‌شود.

---

## ۹. مدل‌های داده

### مشتری (`accounts`)

- `CustomerProfile` — پروفایل OTP
- `CustomerVehicle` — خودرو شخصی مشتری

### کارگاه (`workshop`)

| مدل | کاربرد |
|-----|--------|
| `Workshop` | اطلاعات کارگاه |
| `WorkshopCustomer` | مشتری per کارگاه |
| `Vehicle` | خودرو per مشتری کارگاه |
| `VehicleServicePlan` | برنامه سرویس (روغن، لنت، …) |
| `Invoice` / `InvoiceItem` | فاکتور |
| `ServiceReminder` | یادآور دستی |
| `WorkshopAppointment` | نوبت آنلاین |
| `WorkshopReview` | نظر مشتری |
| `WorkshopSmsLog` | لاگ پیامک |
| `WorkshopExpense` | هزینه کارگاه (حسابداری) |

### ارتباط کلیدی

```
CustomerVehicle ←──FK── Vehicle.customer_vehicle
WorkshopCustomer.phone == CustomerProfile.phone
Vehicle.plate == CustomerVehicle.plate
```

---

## ۱۰. راه‌اندازی و Cron

### Migration

```bash
python manage.py migrate workshop
```

### تست API

```bash
python manage.py runserver
# مستندات Postman: از endpoint های بالا استفاده کنید
```

### اپ موبایل

```bash
cd mobile
flutter pub get
flutter run
```

تنظیم `AppConfig.apiBaseUrl` در `mobile/lib/core/config/app_config.dart`.

---

## ۱۱. نقشه راه بعدی

| اولویت | قابلیت | وضعیت |
|--------|--------|--------|
| بالا | PDF فاکتور + ارسال لینک | برنامه‌ریزی |
| بالا | پوش‌نوتیفیکیشن (FCM) | برنامه‌ریزی |
| متوسط | چت مشتری ↔ کارگاه | زیرساخت `chat` موجود |
| متوسط | گزارش درآمد کارگاه | برنامه‌ریزی |
| متوسط | کمپین SMS گروهی | صفحه وب موجود |
| پایین | چند شعبه / چند کارمند | طراحی |
| پایین | موجودی قطعه | طراحی |

---

## ۱۲. تقویم جلالی

همه تاریخ‌های رابط کاربری مکانیک همراه به **تقویم شمسی** نمایش داده می‌شوند.

### وب (Django)

| لایه | مسیر / ابزار |
|------|----------------|
| تبدیل تاریخ | `main/jalali_utils.py` |
| فیلتر قالب | `{% load mh_jalali_tags %}` → `jalali_date`، `jalali_datetime` |
| ورودی فرم | `JalaliDateField` + `jalalidatepicker` در `internal_base.html` |
| API | فیلدهای `*_jalali` در serializerهای `workshop/services.py` |

صفحات کارگاه (یادآور، هزینه، گزارش، SMS، برنامه سرویس) و فیلتر بازه گزارش از تقویم شمسی استفاده می‌کنند.

### اپ موبایل (Flutter)

| لایه | مسیر |
|------|------|
| فرمت نمایش | `mobile/lib/core/utils/jalali_date.dart` |
| انتخاب تاریخ | `MhJalaliDateField` + `persian_datetime_picker` |

ورودی نوبت و نمایش سررسید سرویس / یادآور / نوبت‌ها به شمسی است. API مقادیر `preferred_date`، `due_date` و `created_at_jalali` را شمسی برمی‌گرداند.

---

## پیوست: مسیرهای وب (Django Templates)

| مسیر | View |
|------|------|
| `/workshop/` | داشبورد |
| `/workshop/customers/` | مشتریان |
| `/workshop/invoices/` | فاکتورها |
| `/workshop/vehicles/` | خودروها |
| `/workshop/reminders/` | یادآورها |
| `/workshop/sms/` | پیامک |
| `/workshop/settings/` | تنظیمات |
| `/tools/` | ابزارهای مشتری |

---

*این سند با هر افزودن قابلیت جدید به‌روزرسانی شود.*
