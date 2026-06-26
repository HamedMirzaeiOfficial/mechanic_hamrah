# طراحی فنی — همراه مکانیک

## Overview

«همراه مکانیک» یک وب‌اپلیکیشن Django 4.2 است که به‌صورت PWA روی موبایل نصب می‌شود.
پلتفرم دو نوع کسب‌وکار (تعویض‌روغنی و مکانیک) را با پنل مدیریتی مجزا پشتیبانی می‌کند.
تجربه کاربری کاملاً real-time و بدون reload صفحه است — با ترکیب HTMX، Alpine.js و Django Channels.

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        Client (PWA)                         │
│   Alpine.js (state) + HTMX (partial updates) + SW (cache)  │
└────────────────────────┬────────────────────────────────────┘
                         │ HTTP / WebSocket
┌────────────────────────▼────────────────────────────────────┐
│                   Django 4.2 + Daphne (ASGI)                │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌────────────┐  │
│  │  mechanic│  │  accounts│  │   blog   │  │  workshop  │  │
│  │  _hamrah │  │ (extend) │  │ (extend) │  │  (new app) │  │
│  └──────────┘  └──────────┘  └──────────┘  └────────────┘  │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌────────────┐  │
│  │ invoices │  │   sms    │  │   fcm    │  │   plans    │  │
│  │ (new app)│  │ (new app)│  │ (new app)│  │  (new app) │  │
│  └──────────┘  └──────────┘  └──────────┘  └────────────┘  │
└──────┬──────────────┬──────────────┬───────────────┬────────┘
       │              │              │               │
  PostgreSQL     Redis (CH)    Kavenegar SMS      FCM API
  (existing)    (upgrade)      (existing)       (new)
```

### تصمیمات معماری کلیدی

| موضوع | تصمیم | دلیل |
|-------|--------|-------|
| Real-time | Django Channels + HTMX SSE/WS | زیرساخت Channels موجود است |
| Channel Layer | Redis (جایگزین InMemory) | InMemory برای multi-process کار نمی‌کند |
| Frontend | HTMX + Alpine.js | بدون SPA overhead، حس اپ با partial swap |
| PDF | WeasyPrint | بهترین گزینه برای RTL فارسی |
| Push Notification | FCM (firebase-admin) | استاندارد صنعت |
| پرداخت | ZarinPal یا IDPay | درگاه‌های ایرانی معتبر |
| Scheduler | django-crontab (موجود) | همان ابزار موجود در پروژه |
| احراز هویت | Profile Extension روی User موجود | User سیستم sdo.ir دست‌نخورده می‌ماند |
| جداسازی نوع کاربر | CustomerProfile / WorkshopOwnerProfile | OneToOne با User — بدون تغییر مدل اصلی |

---

## Components and Interfaces

### ساختار App‌های جدید

```
mechanic_hamrah/
├── workshop/          # مدیریت کسب‌وکار، مشتریان، خودروها + Profile‌های کاربری
├── invoices/          # فاکتور و ردیف‌های خدمات
├── sms_service/       # پیامک گروهی، یادآور، لاگ
├── fcm_service/       # پوش‌نوتیف، توکن‌ها، کمپین
├── plans/             # پلن اشتراک، پلن تبلیغاتی، پرداخت
├── tools/             # ابزارهای محاسباتی، تخمین قیمت
└── blog/              # موجود — گسترش برای همراه مکانیک
```

---

## Data Models

### App: `workshop` — مدل‌های احراز هویت جداگانه (Profile Extension)

رویکرد انتخاب‌شده **Profile Extension** است: User موجود (سیستم sdo.ir) دست‌نخورده می‌ماند
و دو مدل Profile جداگانه با OneToOne به آن متصل می‌شوند.

```python
class CustomerProfile(models.Model):
    """پروفایل کاربر عادی (مشتری خودرو)"""
    user = OneToOneField(User, on_delete=CASCADE, related_name='customer_profile')
    phone = CharField(max_length=11, unique=True)
    national_id = CharField(max_length=10, unique=True)
    is_verified = BooleanField(default=False)
    created_at = DateTimeField(auto_now_add=True)

class WorkshopOwnerProfile(models.Model):
    """پروفایل صاحب کسب‌وکار (تعویض‌روغنی یا مکانیک)"""
    user = OneToOneField(User, on_delete=CASCADE, related_name='workshop_owner_profile')
    phone = CharField(max_length=11, unique=True)
    national_id = CharField(max_length=10, unique=True)
    is_verified = BooleanField(default=False)
    is_workshop_owner = BooleanField(default=True)
    created_at = DateTimeField(auto_now_add=True)
```

> **چرا Profile Extension؟**
> - User موجود برای سیستم sdo.ir طراحی شده (org، role، coins، mood و ...) و نباید تغییر کند.
> - اضافه کردن `user_type` به User مدل اصلی را آلوده می‌کند.
> - با OneToOne، هر نوع کاربر فیلدهای اختصاصی خودش را دارد.
> - `hasattr(user, 'customer_profile')` و `hasattr(user, 'workshop_owner_profile')` برای تشخیص نوع کاربر کافی است.

### App: `workshop` — مدل‌های کسب‌وکار

```python
class Workshop(TimeGeneral):
    TYPE_CHOICES = [('oil_change', 'تعویض‌روغنی'), ('mechanic', 'مکانیک')]
    owner = ForeignKey(WorkshopOwnerProfile, related_name='workshops', on_delete=CASCADE)
    name = CharField(max_length=200)
    type = CharField(max_length=20, choices=TYPE_CHOICES)
    phone = CharField(max_length=11, null=True)
    address = TextField(null=True, blank=True)
    logo = ImageField(null=True, blank=True)
    is_active = BooleanField(default=True)
    invite_code = CharField(max_length=12, unique=True)  # auto-generated

class WorkshopCustomer(TimeGeneral):
    workshop = ForeignKey(Workshop, related_name='customers')
    name = CharField(max_length=200)
    phone = CharField(max_length=11)
    email = EmailField(null=True, blank=True)
    address = TextField(null=True, blank=True)
    # phone یونیک در scope هر workshop

class Vehicle(TimeGeneral):
    customer = ForeignKey(WorkshopCustomer, related_name='vehicles')
    plate = CharField(max_length=20)
    model = CharField(max_length=100)
    year = PositiveSmallIntegerField()
    current_mileage = PositiveIntegerField(default=0)
    last_service_date = DateField(null=True)

class VehicleMileageLog(models.Model):
    vehicle = ForeignKey(Vehicle, related_name='mileage_logs')
    mileage = PositiveIntegerField()
    recorded_at = DateTimeField(auto_now_add=True)
    recorded_by = ForeignKey(User, on_delete=SET_NULL, null=True)
```

### App: `invoices`

```python
class Invoice(TimeGeneral):
    STATUS_CHOICES = [
        ('draft', 'پیش‌نویس'),
        ('finalized', 'نهایی‌شده'),
        ('paid', 'پرداخت‌شده'),
    ]
    workshop = ForeignKey(Workshop, related_name='invoices')
    customer = ForeignKey(WorkshopCustomer, related_name='invoices')
    vehicle = ForeignKey(Vehicle, related_name='invoices', null=True)
    invoice_number = PositiveIntegerField()  # sequential per workshop
    status = CharField(max_length=20, choices=STATUS_CHOICES, default='draft')
    discount = DecimalField(max_digits=12, decimal_places=0, default=0)
    total = DecimalField(max_digits=14, decimal_places=0, default=0)
    notes = TextField(null=True, blank=True)

    class Meta:
        unique_together = ('workshop', 'invoice_number')

class InvoiceItem(models.Model):
    invoice = ForeignKey(Invoice, related_name='items')
    description = CharField(max_length=300)
    quantity = PositiveSmallIntegerField(default=1)
    unit_price = DecimalField(max_digits=12, decimal_places=0)
    total_price = DecimalField(max_digits=14, decimal_places=0)
```

### App: `sms_service`

```python
class SMSCampaign(TimeGeneral):
    workshop = ForeignKey(Workshop, related_name='sms_campaigns')
    message = TextField(max_length=900)
    recipient_count = PositiveIntegerField(default=0)
    sent_count = PositiveIntegerField(default=0)
    failed_count = PositiveIntegerField(default=0)
    status = CharField(max_length=20)  # pending/sending/done/failed
    sent_by = ForeignKey(User, on_delete=SET_NULL, null=True)

class SMSLog(models.Model):
    campaign = ForeignKey(SMSCampaign, related_name='logs', null=True)
    phone = CharField(max_length=11)
    status = CharField(max_length=20)
    kavenegar_status = IntegerField(null=True)
    sent_at = DateTimeField(auto_now_add=True)

class ReminderRule(TimeGeneral):
    TYPE_CHOICES = [('month_based', 'ماه‌محور'), ('mileage_based', 'کیلومتر‌محور')]
    vehicle = ForeignKey(Vehicle, related_name='reminder_rules')
    workshop = ForeignKey(Workshop, related_name='reminder_rules')
    rule_type = CharField(max_length=20, choices=TYPE_CHOICES)
    threshold = PositiveIntegerField()  # ماه یا کیلومتر
    message_template = TextField(max_length=900)
    is_active = BooleanField(default=True)
    last_triggered_at = DateTimeField(null=True)
```

### App: `fcm_service`

```python
class CustomerFCMToken(models.Model):
    """توکن FCM برای مشتریان عادی"""
    customer = ForeignKey(CustomerProfile, related_name='fcm_tokens', on_delete=CASCADE)
    token = TextField(unique=True)
    device_type = CharField(max_length=20, default='web')
    created_at = DateTimeField(auto_now_add=True)
    is_active = BooleanField(default=True)

class WorkshopOwnerFCMToken(models.Model):
    """توکن FCM برای صاحبان کسب‌وکار"""
    owner = ForeignKey(WorkshopOwnerProfile, related_name='fcm_tokens', on_delete=CASCADE)
    token = TextField(unique=True)
    device_type = CharField(max_length=20, default='web')
    created_at = DateTimeField(auto_now_add=True)
    is_active = BooleanField(default=True)

class PushCampaign(TimeGeneral):
    workshop = ForeignKey(Workshop, related_name='push_campaigns', null=True)
    title = CharField(max_length=50)
    body = CharField(max_length=200)
    link = URLField(null=True, blank=True)
    sent_count = PositiveIntegerField(default=0)
    success_count = PositiveIntegerField(default=0)
    failed_count = PositiveIntegerField(default=0)
    is_platform_wide = BooleanField(default=False)  # super-admin broadcast
```

### App: `plans`

```python
class Plan(TimeGeneral):
    title = CharField(max_length=200)
    duration_days = PositiveIntegerField()
    price = DecimalField(max_digits=14, decimal_places=0)
    sms_quota = PositiveIntegerField()
    push_quota = PositiveIntegerField()
    is_active = BooleanField(default=True)

class AdPlan(TimeGeneral):
    title = CharField(max_length=200)
    duration_days = PositiveIntegerField()
    price = DecimalField(max_digits=14, decimal_places=0)
    display_type = CharField(max_length=50)  # banner
    is_active = BooleanField(default=True)

class WorkshopSubscription(TimeGeneral):
    # اشتراک به Workshop وصل است، نه مستقیم به User
    # زنجیره: WorkshopOwnerProfile → Workshop → WorkshopSubscription
    workshop = ForeignKey(Workshop, related_name='subscriptions')
    plan = ForeignKey(Plan, on_delete=PROTECT)
    starts_at = DateTimeField()
    expires_at = DateTimeField()
    sms_used = PositiveIntegerField(default=0)
    push_used = PositiveIntegerField(default=0)
    is_active = BooleanField(default=True)

class Payment(TimeGeneral):
    STATUS_CHOICES = [('pending','در انتظار'),('success','موفق'),('failed','ناموفق')]
    workshop = ForeignKey(Workshop, related_name='payments')
    plan = ForeignKey(Plan, null=True, on_delete=SET_NULL)
    ad_plan = ForeignKey(AdPlan, null=True, on_delete=SET_NULL)
    amount = DecimalField(max_digits=14, decimal_places=0)
    credit_used = DecimalField(max_digits=14, decimal_places=0, default=0)
    status = CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    gateway_ref = CharField(max_length=100, null=True)
    gateway_error = CharField(max_length=200, null=True)

class InviteCredit(models.Model):
    workshop = OneToOneField(Workshop, related_name='credit')
    balance = DecimalField(max_digits=14, decimal_places=0, default=0)

class InviteCreditLog(TimeGeneral):
    workshop = ForeignKey(Workshop, related_name='credit_logs')
    amount = DecimalField(max_digits=14, decimal_places=0)
    description = CharField(max_length=200)
    type = CharField(max_length=10)  # credit / debit
```

### App: `tools`

```python
class VehicleModel(models.Model):
    name = CharField(max_length=100)
    brand = CharField(max_length=100)

class ServicePriceRange(models.Model):
    SERVICE_CHOICES = [
        ('oil_change', 'تعویض روغن'),
        ('brake_pad', 'تعویض لنت'),
        ('air_filter', 'تعویض فیلتر هوا'),
    ]
    vehicle_model = ForeignKey(VehicleModel, related_name='price_ranges')
    service_type = CharField(max_length=30, choices=SERVICE_CHOICES)
    min_price = PositiveIntegerField()
    max_price = PositiveIntegerField()
    updated_at = DateTimeField(auto_now=True)

class TirePressureSpec(models.Model):
    vehicle_model = ForeignKey(VehicleModel, related_name='tire_specs')
    front_pressure = PositiveSmallIntegerField()  # PSI
    rear_pressure = PositiveSmallIntegerField()

class OilChangeInterval(models.Model):
    vehicle_model = ForeignKey(VehicleModel, related_name='oil_intervals')
    interval_months = PositiveSmallIntegerField()
    interval_km = PositiveIntegerField()
```

---

## صفحات و URL‌ها

### بخش عمومی (همه کاربران)

| URL | صفحه | توضیح |
|-----|------|-------|
| `/` | صفحه اصلی | معرفی اپ، CTA جداگانه برای Customer و Workshop_Owner |
| `/blog/` | مقالات | لیست مقالات |
| `/blog/<slug>/` | مقاله | جزئیات مقاله |
| `/tools/` | ابزارها | لیست ابزارهای محاسباتی |
| `/tools/price-estimate/` | تخمین قیمت | فرم + نتیجه HTMX |
| `/tools/oil-interval/` | محاسبه تعویض روغن | فرم + نتیجه HTMX |
| `/tools/tire-pressure/` | فشار باد | فرم + نتیجه HTMX |

### احراز هویت — Customer (کاربر عادی)

| URL | صفحه | توضیح |
|-----|------|-------|
| `/auth/customer/login/` | ورود مشتری | شماره موبایل → OTP |
| `/auth/customer/register/` | ثبت‌نام مشتری | موبایل + کد ملی |
| `/auth/customer/verify/` | تأیید OTP مشتری | کد 5 رقمی |

پس از ورود موفق Customer، redirect به `/tools/` یا `/blog/`.

### احراز هویت — Workshop_Owner (کاربر کسب‌وکار)

| URL | صفحه | توضیح |
|-----|------|-------|
| `/auth/workshop/login/` | ورود کسب‌وکار | شماره موبایل → OTP |
| `/auth/workshop/register/` | ثبت‌نام کسب‌وکار | موبایل + کد ملی + نام کسب‌وکار (اولیه) |
| `/auth/workshop/verify/` | تأیید OTP کسب‌وکار | کد 5 رقمی |

پس از ورود موفق Workshop_Owner، redirect به `/workshop/` یا `/workshop/<id>/dashboard/`.

### پنل Workshop Owner

| URL | صفحه | توضیح |
|-----|------|-------|
| `/workshop/` | انتخاب Workshop | اگر چند Workshop دارد |
| `/workshop/create/` | ایجاد Workshop | فرم ثبت کسب‌وکار |
| `/workshop/<id>/dashboard/` | داشبورد | KPI + نمودار real-time |
| `/workshop/<id>/customers/` | مشتریان | لیست + جستجو HTMX |
| `/workshop/<id>/customers/create/` | افزودن مشتری | فرم inline |
| `/workshop/<id>/customers/<cid>/` | پروفایل مشتری | خودروها + سابقه |
| `/workshop/<id>/vehicles/<vid>/` | خودرو | جزئیات + یادآورها |
| `/workshop/<id>/invoices/` | فاکتورها | لیست real-time |
| `/workshop/<id>/invoices/create/` | فاکتور جدید | فرم dynamic |
| `/workshop/<id>/invoices/<iid>/` | جزئیات فاکتور | PDF + ارسال SMS |
| `/workshop/<id>/sms/` | پیامک | کمپین گروهی |
| `/workshop/<id>/sms/history/` | تاریخچه پیامک | لاگ کمپین‌ها |
| `/workshop/<id>/push/` | پوش‌نوتیف | ارسال push |
| `/workshop/<id>/reminders/` | یادآورها | قوانین یادآور |
| `/workshop/<id>/plans/` | پلن‌ها | خرید/تمدید پلن |
| `/workshop/<id>/settings/` | تنظیمات | اطلاعات Workshop |

### پنل Super Admin (گسترش Django Admin)

| بخش | توضیح |
|-----|-------|
| Workshop management | مشاهده/غیرفعال‌سازی |
| Plan management | تعریف/ویرایش پلن‌ها |
| Platform push | ارسال push به همه |
| Invite settings | تنظیم نرخ credit و تخفیف |
| Content (blog) | مقالات و دسته‌بندی |
| Tools data | قیمت‌ها و مشخصات فنی |

---

## Real-Time Architecture

### الگوی HTMX + Django Channels

```
کاربر A (Workshop X) → فاکتور جدید ثبت می‌کند
    ↓
View → Invoice.save() → signal → channel_layer.group_send("workshop_X")
    ↓
کاربر B (همان Workshop X) → HTMX SSE listener → partial HTML دریافت → swap
```

### WebSocket Groups

```python
# هر Workshop یک group دارد
group_name = f"workshop_{workshop_id}"

# هر کاربر عادی برای push notifications
group_name = f"user_{user_id}"
```

### HTMX Patterns استفاده‌شده

```html
<!-- جستجوی real-time مشتریان -->
<input hx-get="/workshop/1/customers/search/"
       hx-trigger="keyup changed delay:300ms"
       hx-target="#customer-list"
       hx-swap="innerHTML">

<!-- لیست فاکتور با SSE -->
<div hx-ext="sse"
     sse-connect="/workshop/1/invoices/stream/"
     sse-swap="invoice_update"
     hx-swap="afterbegin">

<!-- فرم inline بدون reload -->
<form hx-post="/workshop/1/customers/create/"
      hx-target="#customer-list"
      hx-swap="outerHTML">
```

---

## سرویس‌های خارجی

### Kavenegar SMS
```python
# موجود در پروژه — KAVENEGAR_API_KEY در settings
class KavenegarService:
    def send_bulk(self, phones: list[str], message: str) -> dict
    def send_single(self, phone: str, message: str) -> dict
    def send_otp(self, phone: str, code: str) -> dict
```

### Firebase Cloud Messaging
```python
# firebase-admin SDK — FCM_SERVICE_ACCOUNT_JSON در env
class FCMService:
    def send_to_token(self, token: str, title: str, body: str, link: str = None)
    def send_to_tokens(self, tokens: list[str], title: str, body: str)
    def send_to_topic(self, topic: str, title: str, body: str)
```

### درگاه پرداخت (ZarinPal)
```python
class PaymentGateway:
    def request_payment(self, amount: int, description: str, callback_url: str) -> str  # authority
    def verify_payment(self, authority: str, amount: int) -> dict
```

---

## PWA Configuration

```javascript
// manifest.json
{
  "name": "همراه مکانیک",
  "short_name": "مکانیک",
  "dir": "rtl",
  "lang": "fa-IR",
  "display": "standalone",
  "start_url": "/",
  "theme_color": "#1a56db",
  "background_color": "#ffffff",
  "icons": [...]
}

// service-worker.js — استراتژی‌ها
// - App Shell: Cache First
// - API calls: Network First با fallback
// - Static assets: Stale While Revalidate
// - Offline queue: Background Sync برای فرم‌ها
```

---

## احراز هویت — جریان OTP جداگانه

### جریان Customer (کاربر عادی)

```
1. POST /auth/customer/register/ {phone, national_id}
   → validate: phone 11 رقم، national_id 10 رقم
   → بررسی یکتایی phone در CustomerProfile
   → بررسی یکتایی national_id در CustomerProfile
   → create User (inactive) + CustomerProfile
   → generate 5-digit OTP → VerifyCode(subject='customer_login')
   → Kavenegar.send_otp(phone, code)
   → return {session_token: "temp_cust_xxx"}

2. POST /auth/customer/verify/ {session_token, otp}
   → validate OTP (max 5 attempts, 3 min expiry)
   → CustomerProfile.is_verified = True
   → activate session → redirect to /tools/
```

### جریان Workshop_Owner (کاربر کسب‌وکار)

```
1. POST /auth/workshop/register/ {phone, national_id, business_name}
   → validate: phone 11 رقم، national_id 10 رقم، business_name غیر خالی
   → بررسی یکتایی phone در WorkshopOwnerProfile
   → بررسی یکتایی national_id در WorkshopOwnerProfile
   → create User (inactive) + WorkshopOwnerProfile(is_workshop_owner=True)
   → generate 5-digit OTP → VerifyCode(subject='workshop_login')
   → Kavenegar.send_otp(phone, code)
   → return {session_token: "temp_ws_xxx"}

2. POST /auth/workshop/verify/ {session_token, otp}
   → validate OTP (max 5 attempts, 3 min expiry)
   → WorkshopOwnerProfile.is_verified = True
   → activate session → redirect to /workshop/
```

### Middleware و Permission جداگانه

```python
class WorkshopOwnerRequiredMixin(LoginRequiredMixin):
    """فقط کاربرانی که WorkshopOwnerProfile دارند و is_workshop_owner=True"""
    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        try:
            profile = request.user.workshop_owner_profile
            if not profile.is_workshop_owner:
                raise PermissionDenied
        except WorkshopOwnerProfile.DoesNotExist:
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)


class CustomerRequiredMixin(LoginRequiredMixin):
    """فقط کاربرانی که CustomerProfile دارند"""
    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        try:
            _ = request.user.customer_profile
        except CustomerProfile.DoesNotExist:
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)
```

### صفحه اصلی `/` — CTA جداگانه

```html
<!-- CTA برای مشتری عادی -->
<a href="/auth/customer/login/">ورود / ثبت‌نام مشتری</a>

<!-- CTA برای صاحب کسب‌وکار -->
<a href="/auth/workshop/login/">ورود / ثبت‌نام کسب‌وکار</a>
```

---

## Scheduler — یادآور هوشمند

```python
# در django-crontab (موجود)
CRONJOBS = [
    # هر روز ساعت 9 صبح — بررسی یادآورهای ماه‌محور
    ('0 9 * * *', 'sms_service.crons.check_month_based_reminders'),
    # هر ساعت — بررسی retry های ناموفق
    ('0 * * * *', 'sms_service.crons.retry_failed_sms'),
]
```

---

## ساختار Template‌ها

```
templates/
├── base_workshop.html      # layout پنل Workshop (RTL, Alpine, HTMX)
├── base_public.html        # layout عمومی
├── components/
│   ├── invoice_row.html    # partial برای HTMX swap
│   ├── customer_card.html
│   ├── stat_widget.html    # داشبورد widget
│   └── toast.html          # اعلان real-time
├── workshop/
│   ├── dashboard.html
│   ├── customers/
│   ├── invoices/
│   ├── sms/
│   └── plans/
├── tools/
└── blog/
```

---

## وابستگی‌های جدید (requirements.txt)

```
firebase-admin>=6.2.0
weasyprint>=60.0
zarinpal-sdk  # یا requests مستقیم
channels-redis>=4.1.0  # جایگزین InMemoryChannelLayer
openpyxl>=3.1.0  # export Excel
```

---

## Error Handling

- **OTP**: بعد از 5 بار تلاش اشتباه، 10 دقیقه قفل + پیام فارسی
- **SMS ناموفق**: یک retry بعد از 10 دقیقه، لاگ نهایی وضعیت
- **FCM token invalid**: حذف خودکار token از DB (HTTP 404 از FCM)
- **پرداخت ناموفق**: لاگ با gateway error code، نمایش پیام به کاربر، حفظ وضعیت pending
- **WebSocket disconnect**: Alpine.js reconnect با exponential backoff
- **Offline**: Service Worker صفحه offline نمایش می‌دهد، فرم‌ها در Background Sync queue می‌شوند

---

## Correctness Properties

### Property 1: Workshop Data Isolation
هر Workshop فقط داده‌های خودش را می‌بیند — با `WorkshopOwnerRequiredMixin` در همه view‌ها enforce می‌شود.
**Validates: Requirements 2.5, 2.6**

### Property 2: Invoice Number Uniqueness
`invoice_number` در scope هر Workshop یکتا و sequential است — با `unique_together('workshop', 'invoice_number')` در DB تضمین می‌شود.
**Validates: Requirements 4.2**

### Property 3: OTP Security
OTP حداکثر 3 دقیقه اعتبار دارد. بعد از 5 بار تلاش اشتباه، 10 دقیقه قفل می‌شود.
این قانون برای هر دو جریان Customer و Workshop_Owner یکسان اعمال می‌شود.
**Validates: Requirements 1.4, 1.5**

### Property 4: Credit Cap
Credit اعمال‌شده در خرید پلن حداکثر 50% قیمت پلن است — در `Payment.save()` validate می‌شود.
**Validates: Requirements 8.5**

### Property 5: Invite Code Limit
کد دعوت بعد از رسیدن به حداکثر استفاده تعریف‌شده توسط admin، رد می‌شود.
**Validates: Requirements 8.6, 8.7**

### Property 6: User Type Separation
یک User نمی‌تواند همزمان CustomerProfile و WorkshopOwnerProfile داشته باشد.
`CustomerRequiredMixin` و `WorkshopOwnerRequiredMixin` به‌صورت متقابل انحصاری هستند.
Customer هیچ Plan ای نمی‌خرد و به URL‌های `/workshop/<id>/` دسترسی ندارد.
**Validates: Requirements 1.7, 2.6**

### Property 7: Subscription Ownership Chain
`WorkshopSubscription` فقط از طریق زنجیره `WorkshopOwnerProfile → Workshop → WorkshopSubscription` قابل دسترس است.
هیچ اشتراکی مستقیم به User وصل نمی‌شود.
**Validates: Requirements 9.1, 9.2**

---

## Testing Strategy

- Unit test برای validator کد ملی، OTP logic، invoice_number auto-increment
- Integration test برای جریان پرداخت (mock gateway)
- HTMX endpoint test — بررسی partial HTML response
- WebSocket test با `channels.testing.WebsocketCommunicator`
- Permission test: تأیید اینکه Customer به URL‌های Workshop دسترسی ندارد و بالعکس
