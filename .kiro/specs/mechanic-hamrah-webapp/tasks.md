# Implementation Plan: همراه مکانیک

## Overview

پیاده‌سازی در ۱۰ فاز انجام می‌شود — از زیرساخت تا super admin. هر فاز مستقل و قابل تحویل است.
فازهای ۱ و ۲ پیش‌نیاز بقیه هستند. فازهای ۳ تا ۸ می‌توانند موازی پیش بروند.

## Task Dependency Graph

```json
{
  "waves": [
    {"wave": 1, "tasks": [1, 2]},
    {"wave": 2, "tasks": [3, 4]},
    {"wave": 3, "tasks": [5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 16, 17]},
    {"wave": 4, "tasks": [15, 18, 19]},
    {"wave": 5, "tasks": [20, 21, 22]}
  ]
}
```

## Tasks

- [x] 1. **آماده‌سازی زیرساخت**
  - [x] 1.1 نصب و تنظیم `channels-redis` — جایگزین `InMemoryChannelLayer` در settings.py
  - [x] 1.2 نصب وابستگی‌های جدید: `firebase-admin`, `weasyprint`, `openpyxl`, `channels-redis`
  - [x] 1.3 به‌روزرسانی `requirements.txt`
  - [x] 1.4 ایجاد env variables جدید: `FCM_SERVICE_ACCOUNT_JSON`, `ZARINPAL_MERCHANT_ID`
  - [x] 1.5 ایجاد `TimeGeneral` base model مشترک در `workshop/models.py`

- [ ] 2. **گسترش احراز هویت (accounts app)**
  - [x] 2.1 افزودن فیلد `national_id` (CharField 10 رقم، unique) به مدل `User`
  - [x] 2.2 ایجاد migration برای `national_id`
  - [x] 2.3 validator برای کد ملی ایرانی (الگوریتم checksum)
  - [-] 2.4 view جدید `RegisterView` — دریافت phone + national_id، ارسال OTP
  - [-] 2.5 view جدید `VerifyOTPView` — تأیید OTP با rate limiting (5 بار / 10 دقیقه)
  - [ ] 2.6 template‌های `register.html` و `verify.html` با Alpine.js (countdown timer)
  - [~] 2.7 URL‌های `/auth/register/` و `/auth/verify/`
  - [~] 2.8 تست: ثبت‌نام تکراری، OTP منقضی، قفل شدن بعد از 5 بار

---

## فاز ۲: Workshop و مشتریان

- [ ] 3. **App: `workshop` — مدل‌ها**
  - [~] 3.1 ایجاد app جدید `workshop`
  - [~] 3.2 مدل `Workshop` (owner, name, type, phone, address, logo, invite_code, is_active)
  - [~] 3.3 مدل `WorkshopCustomer` (workshop, name, phone, email, address)
  - [~] 3.4 مدل `Vehicle` (customer, plate, model, year, current_mileage, last_service_date)
  - [~] 3.5 مدل `VehicleMileageLog` (vehicle, mileage, recorded_at, recorded_by)
  - [~] 3.6 migration و admin registration
  - [~] 3.7 `WorkshopOwnerMixin` — بررسی ownership در همه view‌ها

- [ ] 4. **Workshop — صفحات**
  - [~] 4.1 صفحه ایجاد Workshop (`/workshop/create/`) با فرم و انتخاب نوع
  - [~] 4.2 صفحه انتخاب Workshop (`/workshop/`) برای کاربران با چند Workshop
  - [~] 4.3 لیست مشتریان با جستجوی HTMX (debounce 300ms، بدون reload)
  - [~] 4.4 فرم افزودن مشتری — inline modal با HTMX
  - [~] 4.5 پروفایل مشتری — خودروها + سابقه خدمات
  - [~] 4.6 فرم افزودن/ویرایش خودرو
  - [~] 4.7 ثبت کیلومتر جدید + لاگ خودکار در `VehicleMileageLog`
  - [~] 4.8 import مشتریان از CSV (با گزارش خطا)
  - [~] 4.9 منوی متفاوت بر اساس نوع Workshop (oil_change vs mechanic)

---

## فاز ۳: فاکتور

- [ ] 5. **App: `invoices` — مدل‌ها**
  - [~] 5.1 ایجاد app جدید `invoices`
  - [~] 5.2 مدل `Invoice` (workshop, customer, vehicle, invoice_number, status, discount, total)
  - [~] 5.3 مدل `InvoiceItem` (invoice, description, quantity, unit_price, total_price)
  - [~] 5.4 auto-increment `invoice_number` per workshop در `save()`
  - [~] 5.5 migration و admin

- [ ] 6. **Invoice — صفحات و real-time**
  - [~] 6.1 لیست فاکتورها با فیلتر (تاریخ، مشتری، وضعیت) — HTMX
  - [~] 6.2 فرم ایجاد فاکتور — افزودن ردیف‌های dynamic با Alpine.js
  - [~] 6.3 محاسبه خودکار جمع کل در client-side (Alpine.js)
  - [~] 6.4 نهایی‌سازی فاکتور — قفل شدن ردیف‌ها
  - [~] 6.5 تولید PDF با WeasyPrint (لوگو، RTL، اطلاعات کامل)
  - [~] 6.6 ارسال SMS اختیاری هنگام نهایی‌سازی
  - [~] 6.7 **WebSocket real-time**: signal پس از `Invoice.save()` → `group_send` به Workshop group
  - [~] 6.8 HTMX SSE listener در لیست فاکتورها — نمایش فاکتور جدید بدون reload
  - [~] 6.9 export Excel فاکتورها با openpyxl

---

## فاز ۴: پیامک

- [ ] 7. **App: `sms_service` — مدل‌ها**
  - [~] 7.1 ایجاد app جدید `sms_service`
  - [~] 7.2 مدل `SMSCampaign` (workshop, message, recipient_count, sent/failed, status)
  - [~] 7.3 مدل `SMSLog` (campaign, phone, status, kavenegar_status, sent_at)
  - [~] 7.4 مدل `ReminderRule` (vehicle, workshop, rule_type, threshold, message_template, is_active)
  - [~] 7.5 `KavenegarService` — wrapper برای bulk و single send

- [ ] 8. **پیامک گروهی**
  - [~] 8.1 صفحه ارسال پیامک گروهی — انتخاب گیرندگان (همه / فیلتر مدل / دستی)
  - [~] 8.2 نمایش تخمین هزینه قبل از ارسال
  - [~] 8.3 ارسال async (Celery یا thread) با progress bar HTMX
  - [~] 8.4 لاگ per-recipient در `SMSLog`
  - [~] 8.5 تاریخچه کمپین‌ها با خلاصه وضعیت

- [ ] 9. **یادآور هوشمند**
  - [~] 9.1 فرم تعریف `ReminderRule` per vehicle
  - [~] 9.2 cron job `check_month_based_reminders` — بررسی روزانه
  - [~] 9.3 trigger یادآور کیلومتری هنگام ثبت کیلومتر جدید
  - [~] 9.4 retry logic برای SMS ناموفق (یک بار بعد از 10 دقیقه)
  - [~] 9.5 لاگ یادآورهای ارسال‌شده

---

## فاز ۵: پوش‌نوتیف

- [ ] 10. **App: `fcm_service` — مدل‌ها**
  - [~] 10.1 ایجاد app جدید `fcm_service`
  - [~] 10.2 مدل `FCMToken` (user, token, device_type, is_active)
  - [~] 10.3 مدل `PushCampaign` (workshop, title, body, link, sent/success/failed, is_platform_wide)
  - [~] 10.4 `FCMService` — wrapper برای firebase-admin SDK

- [ ] 11. **PWA + FCM Integration**
  - [~] 11.1 Service Worker با push event listener
  - [~] 11.2 JavaScript — درخواست permission + ثبت FCM token
  - [~] 11.3 endpoint `POST /fcm/register-token/` — ذخیره token
  - [~] 11.4 حذف خودکار token‌های invalid (HTTP 404 از FCM)
  - [~] 11.5 صفحه ارسال push برای Workshop owner
  - [~] 11.6 گزارش delivery per campaign
  - [~] 11.7 endpoint super-admin برای platform-wide push

---

## فاز ۶: پلن و پرداخت

- [ ] 12. **App: `plans` — مدل‌ها**
  - [~] 12.1 ایجاد app جدید `plans`
  - [~] 12.2 مدل `Plan`, `AdPlan`, `WorkshopSubscription`, `Payment`
  - [~] 12.3 مدل `InviteCredit`, `InviteCreditLog`
  - [~] 12.4 auto-generate `invite_code` در `Workshop.save()`
  - [~] 12.5 `PlatformConfig` model — تنظیمات نرخ credit و تخفیف

- [ ] 13. **سیستم کد دعوت**
  - [~] 13.1 نمایش کد دعوت در پروفایل Workshop owner
  - [~] 13.2 فرم ثبت‌نام — فیلد اختیاری کد دعوت
  - [~] 13.3 اعتبارسنجی کد دعوت (وجود، حداکثر استفاده)
  - [~] 13.4 credit به referrer + تخفیف اول به referee
  - [~] 13.5 صفحه موجودی credit و تاریخچه

- [ ] 14. **خرید پلن و پرداخت**
  - [~] 14.1 صفحه لیست پلن‌ها با مقایسه
  - [~] 14.2 `PaymentGateway` service — ZarinPal request + verify
  - [~] 14.3 اعمال credit (حداکثر 50% قیمت)
  - [~] 14.4 callback view — تأیید پرداخت و فعال‌سازی پلن
  - [~] 14.5 SMS تأیید پرداخت به Workshop owner
  - [~] 14.6 نمایش روزهای باقی‌مانده و quota در داشبورد
  - [~] 14.7 محدودیت دسترسی هنگام انقضای پلن (middleware یا mixin)

---

## فاز ۷: داشبورد و گزارش

- [ ] 15. **داشبورد Workshop**
  - [~] 15.1 widget‌های KPI: مشتریان فعال، فاکتورهای ماه، درآمد ماه، یادآورهای ارسال‌شده
  - [~] 15.2 نمودار درآمد ماهانه (Chart.js) — real-time update با WebSocket
  - [~] 15.3 نمایش quota باقی‌مانده SMS و push
  - [~] 15.4 لود داشبورد در زیر 3 ثانیه (query optimization + select_related)

---

## فاز ۸: محتوا و ابزارها

- [ ] 16. **گسترش Blog برای همراه مکانیک**
  - [~] 16.1 افزودن category type: `general` و `technical` به `Category`
  - [~] 16.2 صفحه لیست مقالات با فیلتر دسته‌بندی — HTMX
  - [~] 16.3 جستجوی مقالات (keyword) — HTMX بدون reload
  - [~] 16.4 اشتراک‌گذاری مقاله از طریق push (برای Workshop owner با پلن فعال)

- [ ] 17. **App: `tools` — ابزارهای محاسباتی**
  - [~] 17.1 ایجاد app جدید `tools`
  - [~] 17.2 مدل‌های `VehicleModel`, `ServicePriceRange`, `TirePressureSpec`, `OilChangeInterval`
  - [~] 17.3 ابزار تخمین قیمت — فرم + نتیجه HTMX (زیر 300ms)
  - [~] 17.4 ابزار محاسبه تعویض روغن — تاریخ و کیلومتر بعدی
  - [~] 17.5 ابزار فشار باد تایر
  - [~] 17.6 admin interface برای به‌روزرسانی داده‌ها بدون deploy

---

## فاز ۹: PWA و Real-Time تکمیلی

- [ ] 18. **PWA کامل**
  - [~] 18.1 `manifest.json` با RTL، آیکون‌ها، start_url
  - [~] 18.2 Service Worker — Cache First برای app shell
  - [~] 18.3 Service Worker — Network First برای API
  - [~] 18.4 Offline page با پیام فارسی
  - [~] 18.5 Background Sync برای فرم‌های offline
  - [~] 18.6 بررسی Lighthouse PWA score ≥ 80

- [ ] 19. **WebSocket Routing**
  - [~] 19.1 consumer جدید `WorkshopConsumer` در `workshop/consumers.py`
  - [~] 19.2 اضافه کردن URL pattern به `asgi.py` routing
  - [~] 19.3 JavaScript client — اتصال WS + handle پیام‌های incoming
  - [~] 19.4 Alpine.js store برای state مشترک (notifications، badge count)

---

## فاز ۱۰: Super Admin و تنظیمات

- [ ] 20. **پنل Super Admin**
  - [~] 20.1 custom admin view برای مدیریت Workshop‌ها
  - [~] 20.2 غیرفعال‌سازی Workshop — revoke فوری دسترسی
  - [~] 20.3 مدیریت Plan و AdPlan از admin
  - [~] 20.4 ارسال platform-wide push از admin action
  - [~] 20.5 `PlatformConfig` admin — تنظیم نرخ credit و تخفیف
  - [~] 20.6 آمار کلی: تعداد Workshop‌ها، پلن‌های فعال، درآمد

---

## ملاحظات Cross-Cutting

- [ ] 21. **RTL و UI**
  - [~] 21.1 base template با Tailwind CSS (RTL) یا Bootstrap 5 RTL
  - [~] 21.2 فونت فارسی (Vazirmatn) در همه صفحات
  - [~] 21.3 تاریخ شمسی در همه نمایش‌ها (django-jalali موجود)
  - [~] 21.4 toast notification component با Alpine.js

- [ ] 22. **امنیت**
  - [~] 22.1 `WorkshopOwnerMixin` — object-level permission در همه view‌ها
  - [~] 22.2 rate limiting روی OTP endpoint
  - [~] 22.3 CSRF protection برای همه HTMX request‌ها
  - [~] 22.4 validation کد ملی با الگوریتم checksum

## Notes

- پروژه روی Django 4.2 + Daphne (ASGI) است — Channels و Kavenegar از قبل موجودند
- `InMemoryChannelLayer` باید با `channels-redis` جایگزین شود تا multi-process کار کند
- تاریخ شمسی با `django-jalali` (موجود) در همه نمایش‌ها استفاده می‌شود
- مدل `User` موجود گسترش می‌یابد — migration جدید برای `national_id`
- app `blog` موجود است و فقط نیاز به گسترش دارد، نه بازنویسی
