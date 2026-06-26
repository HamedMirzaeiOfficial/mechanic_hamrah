# پلن توسعه مکانیک همراه (Mechanic Hamrah)

> **نسخه:** 1.0  
> **تاریخ:** ۱۴۰۴/۰۴/۰۶  
> **وضعیت پروژه:** فاز اولیه — لندینگ و زیرساخت احراز هویت جزئی  
> **پایگاه کد:** فورک/تکامل پلتفرم SDO با برند و دامنه جدید

---

## فهرست

1. [چشم‌انداز محصول](#۱-چشم‌انداز-محصول)
2. [وضعیت فعلی](#۲-وضعیت-فعلی)
3. [معماری و تکنولوژی](#۳-معماری-و-تکنولوژی)
4. [نقشه راه توسعه (فازها)](#۴-نقشه-راه-توسعه-فازها)
5. [مدل‌های دامنه (طراحی پیشنهادی)](#۵-مدل‌های-دامنه-طراحی-پیشنهادی)
6. [مسیرها و ماژول‌ها](#۶-مسیرها-و-ماژول‌ها)
7. [برندینگ و UI/UX](#۷-برندینگ-و-uiux)
8. [یکپارچه‌سازی‌های خارجی](#۸-یکپارچه‌سازی‌های-خارجی)
9. [تصمیم درباره ماژول‌های SDO](#۹-تصمیم-درباره-ماژول‌های-sdo)
10. [ریسک‌ها و وابستگی‌ها](#۱۰-ریسک‌ها-و-وابستگی‌ها)
11. [معیارهای موفقیت](#۱۱-معیارهای-موفقیت)
12. [چک‌لیست اجرایی فاز ۰](#۱۲-چک‌لیست-اجرایی-فاز-۰)

---

## ۱. چشم‌انداز محصول

**مکانیک همراه** پلتفرم SaaS برای مدیریت تعمیرگاه‌ها و تعویض‌روغنی‌هاست که دو نوع کاربر دارد:

| نقش | توضیح | مسیر اصلی |
|-----|--------|-----------|
| **صاحب کسب‌وکار** | مدیریت مشتریان، خودروها، فاکتور، پیامک و یادآور | `/workshop/` |
| **مشتری خودرو** | ابزارهای رایگان، تخمین قیمت، مقالات | `/tools/` |

### ارزش پیشنهادی

- **برای تعمیرگاه:** ثبت سریع مشتری و خودرو، صدور فاکتور، یادآور سرویس (کیلومتر/ماه)، پیامک گروهی، PWA موبایلی
- **برای مشتری:** ابزارهای محاسباتی بدون نیاز به ثبت‌نام کسب‌وکار
- **مزیت فنی:** PWA، به‌روزرسانی لحظه‌ای (WebSocket/HTMX)، تقویم شمسی

---

## ۲. وضعیت فعلی

### ✅ انجام‌شده

| بخش | جزئیات |
|-----|--------|
| **لندینگ اصلی** | `intro/index.html` — هیرو، امکانات، نحوه کار، انواع کسب‌وکار، ابزارها، PWA، بلاگ، CTA |
| **طراحی لندینگ** | `landing_base.html`, `mh_header/footer`, `mechanic-hamrah.css`, فونت Shabnam محلی |
| **برند بصری** | لوگوی SVG (`mh-mark.svg`)، favicon، web manifest |
| **مدل‌های پروفایل** | `CustomerProfile`, `WorkshopOwnerProfile` در `accounts` |
| **OTP verify (جزئی)** | `customer_verify_otp_view`, `workshop_verify_otp_view` در `accounts/views.py` |
| **قالب‌های auth** | `register.html`, `verify.html`, `base_auth.html` (Alpine.js) |
| **زیرساخت SDO** | پروژه، تسک، CRM، مالی، چت، بلاگ، PWA، SMS (کاوه‌نگار) |

### ⚠️ نیمه‌کاره

| بخش | مشکل |
|-----|------|
| **ثبت‌نام** | قالب `register.html` وجود دارد؛ **view و URL ثبت‌نام پیاده‌سازی نشده** |
| **OTP** | view به `verify_otp.html` اشاره می‌کند؛ فایل واقعی `verify.html` است |
| **مسیرهای auth** | لندینگ به `/auth/customer/register/` و `/auth/workshop/register/` لینک می‌دهد — **route وجود ندارد** |
| **داشبورد کارگاه** | `/workshop/` — **اپ و route وجود ندارد** |
| **ابزارها** | `/tools/...` — **اپ وجود ندارد** |
| **صفحات ثانویه** | about, contact, pricing — هنوز قالب و متن SDO |

### ❌ انجام‌نشده (با وجود ادعا در لندینگ)

- موجودیت Workshop (تعمیرگاه)
- مدیریت خودرو و سوابق سرویس
- فاکتور تعمیرگاه + PDF
- یادآور سرویس (کیلومتر/تاریخ)
- پیامک گروهی به مشتریان کارگاه
- HTMX در UI
- پرداخت ZarinPal
- FCM push notification
- WeasyPrint برای PDF

### ⚡ شکاف برندینگ

| مکانیک همراه | SDO (باقی‌مانده) |
|--------------|-----------------|
| لندینگ `/` | داشبورد `/dashboard/` |
| auth templates | کل shell اپ داخلی |
| favicon MH | PWA settings (`PWA_APP_NAME = 'Sdo'`) |
| | session cookie: `sdo_sessionid` |
| | about/contact/pricing |
| | ایمیل‌ها و SMS template: `sdo-*` |

---

## ۳. معماری و تکنولوژی

### استک فعلی

```
Backend:     Django 4.2 + Django Channels 4.1 + Daphne
Realtime:    Redis (channel layer)
Database:    SQLite (dev) / PostgreSQL (prod)
Frontend:    Django Templates + Bootstrap 5 + Alpine.js (auth)
             jQuery + Pcoded theme (dashboard — legacy)
Static:      config/sdo_staticfiles/
SMS:         Kavenegar REST API
PWA:         django-pwa
Calendar:    django-jalali, jdatetime, persiantools
Rich text:   CKEditor 5 (blog)
PDF (dep):   WeasyPrint — نصب شده، استفاده نشده
Payment (dep): ZarinPal env — استفاده نشده
```

### معماری هدف (پیشنهادی)

```
┌─────────────────────────────────────────────────────────┐
│                    Public Layer                          │
│  Landing │ Blog │ Tools │ Auth (customer/workshop)      │
└────────────────────────┬────────────────────────────────┘
                         │
┌────────────────────────▼────────────────────────────────┐
│                  Workshop App (جدید)                     │
│  Workshop │ Customer* │ Vehicle │ Invoice │ Reminder      │
│  Dashboard │ SMS Campaign │ Reports                       │
└────────────────────────┬────────────────────────────────┘
                         │
┌────────────────────────▼────────────────────────────────┐
│              Shared Services                             │
│  accounts │ main (SMS) │ pwa │ blog │ notifications     │
└─────────────────────────────────────────────────────────┘

* Customer در دامنه کارگاه ≠ Customer در CRM (B2B)
```

### اصول فنی

1. **CBV در Django** برای viewهای جدید
2. **RFC در React** — فقط اگر SPA جداگانه ساخته شود؛ فعلاً HTMX + Templates
3. **جداسازی دامنه:** اپ جدید `workshop` (یا `garage`) — نه reuse مستقیم `crm.Customer`
4. **Multi-tenancy:** هر `Workshop` = یک tenant؛ داده‌ها با `workshop_id` فیلتر شوند
5. **فونت و RTL:** Shabnam / IranSans — بدون وابستگی Google Fonts

---

## ۴. نقشه راه توسعه (فازها)

### فاز ۰ — زیرساخت و اتصال قطعات (۱–۲ هفته)

**هدف:** مسیرهای شکسته را وصل کن؛ کاربر بتواند ثبت‌نام و OTP را کامل کند.

| # | تسک | اولویت | خروجی |
|---|-----|--------|-------|
| 0.1 | اضافه کردن URLهای `/auth/customer/` و `/auth/workshop/` | 🔴 | `accounts/urls.py` یا `config/urls.py` |
| 0.2 | پیاده‌سازی `customer_register_view` و `workshop_register_view` | 🔴 | فرم: موبایل + کد ملی → ارسال OTP |
| 0.3 | یکسان‌سازی template OTP (`verify.html` یا rename) | 🔴 | رفع mismatch |
| 0.4 | middleware ریدایرکت پس از login بر اساس نقش | 🔴 | customer → `/tools/` ، workshop → `/workshop/` |
| 0.5 | صفحات placeholder برای `/workshop/` و `/tools/` | 🟡 | «به زودی» یا اسکلت اولیه |
| 0.6 | rebrand PWA settings | 🟡 | `PWA_APP_NAME`, icons, start_url |
| 0.7 | migrate صفحات about/contact به `landing_base` | 🟡 | یکپارچگی UI |
| 0.8 | به‌روزرسانی README | 🟢 | مستندات راه‌اندازی MH |

---

### فاز ۱ — هسته دامنه کارگاه (۳–۵ هفته)

**هدف:** صاحب کسب‌وکار بتواند کارگاه بسازد، مشتری و خودرو ثبت کند.

#### ۱.۱ اپ `workshop`

```
workshop/
├── models.py      # Workshop, WorkshopMember, ShopCustomer, Vehicle, ServiceRecord
├── views/         # dashboard, customers, vehicles, settings
├── forms.py
├── urls.py
├── admin.py
├── permissions.py # IsWorkshopOwner, IsWorkshopMember
└── templates/workshop/
```

#### ۱.۲ مدل‌های اصلی

| مدل | فیلدهای کلیدی |
|-----|---------------|
| `Workshop` | name, type (oil_change/mechanic), phone, address, owner (FK), slug |
| `WorkshopMember` | workshop, user, role (owner/staff) |
| `ShopCustomer` | workshop, full_name, phone, national_id?, notes |
| `Vehicle` | customer, plate, brand, model, year, current_km |
| `ServiceRecord` | vehicle, date, km, description, services (M2M یا JSON) |

#### ۱.۳ داشبورد کارگاه

- آمار امروز: تعداد مشتری، فاکتور، یادآورهای نزدیک
- لیست سریع آخرین سرویس‌ها
- جستجوی real-time مشتری/پلاک (با HTMX یا Alpine)

#### ۱.۴ CRUD

- [ ] ایجاد/ویرایش کارگاه (onboarding wizard)
- [ ] مدیریت مشتریان کارگاه
- [ ] مدیریت خودروها + سوابق سرویس
- [ ] تنظیمات کارگاه (لوگو، اطلاعات تماس)

**تحویل فاز ۱:** صاحب کسب‌وکار لاگین → داشبورد → مشتری + خودرو + سرویس

---

### فاز ۲ — فاکتور و PDF (۲–۳ هفته)

**هدف:** صدور فاکتور حرفه‌ای با خروجی PDF.

| # | تسک |
|---|-----|
| 2.1 | مدل `WorkshopInvoice` + `InvoiceLineItem` |
| 2.2 | فرم صدور فاکتور (خدمات، قطعات، تخفیف، مالیات) |
| 2.3 | قالب PDF با WeasyPrint (لوگو کارگاه، جدول ردیف‌ها، جمع) |
| 2.4 | لینک اشتراک‌گذاری فاکتور برای مشتری (tokenized URL) |
| 2.5 | شماره‌گذاری خودکار فاکتور per workshop |
| 2.6 | (اختیاری) ارسال PDF از طریق SMS لینک |

**فیلدهای Invoice:**

```
WorkshopInvoice:
  workshop, customer, vehicle, invoice_number, date
  subtotal, discount, tax, total, status (draft/issued/paid)
  notes, created_by, pdf_file
```

---

### فاز ۳ — یادآور و پیامک (۲–۳ هفته)

**هدف:** یادآوری خودکار تعویض روغن و سرویس.

| # | تسک |
|---|-----|
| 3.1 | مدل `ServiceReminder` (vehicle, rule_type: km/month, threshold, last_sent) |
| 3.2 | management command/cron: بررسی یادآورها روزانه |
| 3.3 | قالب SMS کاوه‌نگار: `mh-reminder`, `mh-invoice` |
| 3.4 | داشبورد یادآورها (نزدیک، ارسال‌شده، معوق) |
| 3.5 | مدل `SmsCampaign` + ارسال گروهی به فیلتر مشتریان |
| 3.6 | لاگ SMS per workshop (`WorkshopSmsLog`) |
| 3.7 | اعتبار SMS / بسته پیامک (اتصال به wallet یا ZarinPal) |

**قوانین یادآور نمونه:**

- تعویض روغن: هر ۵۰۰۰ کیلومتر یا ۳ ماه
- سرویس دوره‌ای: بر اساس کیلومتر یا تاریخ آخرین سرویس

---

### فاز ۴ — ابزارهای مشتری (۱–۲ هفته)

**هدف:** ابزارهای رایگان لندینگ کار کنند.

اپ `tools` یا viewهای ساده در `intro`:

| ابزار | مسیر | منطق |
|-------|------|------|
| تخمین قیمت سرویس | `/tools/price-estimate/` | فرم خودرو + نوع سرویس → برآورد |
| محاسبه تعویض روغن | `/tools/oil-interval/` | کیلومتر فعلی + آخرین تعویض → تاریخ بعدی |
| فشار باد تایر | `/tools/tire-pressure/` | مدل خودرو → PSI استاندارد |

- داده مرجع: جدول `VehicleModel` / `ServicePriceEstimate` (قابل ویرایش از ادمین)
- بدون نیاز به login (اختیاری: ذخیره نتایج برای کاربران logged-in)

---

### فاز ۵ — Real-time و PWA (۲ هفته)

| # | تسک |
|---|-----|
| 5.1 | HTMX برای لیست مشتریان/فاکتورها (بدون reload) |
| 5.2 | WebSocket consumer برای نوتیفیکیشن داخل کارگاه (فاکتور جدید، یادآور) |
| 5.3 | PWA اختصاصی MH: manifest، آیکون، `start_url` بر اساس نقش |
| 5.4 | صفحه راهنمای نصب PWA (`main:sdo-pwa` → rebrand) |
| 5.5 | Service Worker: cache استراتژی برای داشبورد کارگاه |

---

### فاز ۶ — مالی و اشتراک (۳–۴ هفته)

| # | تسک |
|---|-----|
| 6.1 | پلن‌های اشتراک (رایگان / پایه / حرفه‌ای) |
| 6.2 | یکپارچه‌سازی ZarinPal |
| 6.3 | محدودیت feature بر اساس پلن (تعداد SMS، مشتری، فاکتور) |
| 6.4 | صفحه billing در کارگاه |
| 6.5 | (اختیاری) wallet داخلی برای خرید بسته SMS |

---

### فاز ۷ — بهبود و مقیاس (مداوم)

- گزارش‌های کارگاه (درآمد ماهانه، پرتکرارترین خدمات)
- API REST (DRF) برای اپ موبایل native آینده
- import مشتریان از Excel
- چند شعبه (multi-branch per owner)
- اپ مشتری: مشاهده سوابق خودرو خود
- SEO و صفحات landing تخصصی (تعویض روغنی / مکانیک)
- تست خودکار (pytest) برای flows حیاتی

---

## ۵. مدل‌های دامنه (طراحی پیشنهادی)

### نمودار ER (خلاصه)

```
WorkshopOwnerProfile ──1:1── User
CustomerProfile      ──1:1── User

Workshop ──1:N── WorkshopMember ──N:1── User
Workshop ──1:N── ShopCustomer ──1:N── Vehicle
Vehicle  ──1:N── ServiceRecord
Vehicle  ──1:N── ServiceReminder
Workshop ──1:N── WorkshopInvoice ──1:N── InvoiceLineItem
Workshop ──1:N── SmsCampaign
Workshop ──1:N── WorkshopSmsLog
```

### تفکیت مهم

| مدل موجود | استفاده | اقدام |
|-----------|---------|-------|
| `crm.Customer` | داده e-commerce import | **جداسازی** — استفاده نکن برای کارگاه |
| `finance.PreInvoice` | فاکتور پروژه SDO | **جداسازی** — مدل جدید `WorkshopInvoice` |
| `work.Costumer` | typo — مشتری پروژه SDO | **حذف/نادیده** در MH |
| `CustomerProfile` | مشتری خودرو (auth) | **نگه‌دار** — لینک اختیاری به `ShopCustomer` |

---

## ۶. مسیرها و ماژول‌ها

### مسیرهای هدف

```
/                           intro.IntroView (لندینگ)
/about/                     intro (MH template)
/contact/                   intro.ContactView
/blog/                      blog

/auth/customer/register/    accounts.customer_register
/auth/customer/verify/      accounts.customer_verify_otp
/auth/workshop/register/    accounts.workshop_register
/auth/workshop/verify/      accounts.workshop_verify_otp

/workshop/                  workshop.dashboard
/workshop/customers/        workshop.customers
/workshop/vehicles/         workshop.vehicles
/workshop/invoices/         workshop.invoices
/workshop/invoices/<id>/pdf workshop.invoice_pdf
/workshop/reminders/        workshop.reminders
/workshop/sms/              workshop.sms
/workshop/settings/         workshop.settings

/tools/                     tools.index
/tools/price-estimate/      tools.price_estimate
/tools/oil-interval/        tools.oil_interval
/tools/tire-pressure/       tools.tire_pressure

/dashboard/                 main (SDO — موقتاً یا حذف)
/admin/                     django admin
```

### اپ‌های Django — وضعیت هدف

| اپ | فاز ۰–۱ | فاز ۲+ | سرنوشت |
|----|---------|--------|--------|
| `workshop` | **ایجاد** | توسعه | هسته MH |
| `tools` | **ایجاد** | توسعه | ابزار مشتری |
| `accounts` | توسعه | توسعه | مشترک |
| `intro` | rebrand | SEO | مشترک |
| `blog` | rebrand جزئی | محتوا | نگه‌دار |
| `pwa` | rebrand | توسعه | مشترک |
| `main` | SMS log | مشترک | نگه‌دار |
| `sdo` | — | — | **تصمیم** (فاز ۹) |
| `work` | — | — | **تصمیم** |
| `crm` | — | — | **تصمیم** |
| `finance` | — | — | **تصمیم** |
| `chat` | — | — | اختیاری |
| `bale_chat` | — | — | اختیاری |
| `wallet` | — | — | حذف یا merge با finance |

---

## ۷. برندینگ و UI/UX

### Design System مکانیک همراه

| توکن | مقدار |
|------|-------|
| Primary | `#1a56db` |
| Accent | `#f59e0b` |
| Dark | `#0f172a` |
| Font | Shabnam |
| Radius | `1rem` / `1.5rem` |

### چک‌لیست rebrand

- [x] لندینگ اصلی
- [x] لوگو و favicon
- [x] فونت محلی
- [ ] صفحات about / contact / pricing / questions
- [ ] قالب auth (ناقص — viewها نیست)
- [ ] داشبورد کارگاه (طراحی جدید)
- [ ] PWA manifest و آیکون‌ها
- [ ] ایمیل‌ها (`registration/`, `accounts/email/`)
- [ ] قالب SMS (`sdo-*` → `mh-*`)
- [ ] `settings.py`: copyright, cookie names, `PWA_APP_*`
- [ ] `templates/layouts/base.html` (shell داخلی)
- [ ] meta tags و og:image در همه صفحات
- [ ] README و مستندات

### الگوی UI داشبورد کارگاه (پیشنهاد)

- Sidebar موبایل‌فرست (مشابه PWA)
- کارت‌های آماری در بالا
- لیست‌های HTMX با جستجوی inline
- رنگ‌بندی هماهنگ با `mechanic-hamrah.css`
- **نه** تم Pcoded قدیمی SDO

---

## ۸. یکپارچه‌سازی‌های خارجی

| سرویس | وضعیت | کاربرد | فاز |
|--------|--------|--------|-----|
| **Kavenegar** | ✅ فعال | OTP، یادآور، کمپین SMS | ۰، ۳ |
| **ZarinPal** | ⚙️ env only | اشتراک، بسته SMS | ۶ |
| **WeasyPrint** | 📦 نصب شده | PDF فاکتور | ۲ |
| **Firebase FCM** | 📦 نصب شده | push notification | ۷ |
| **Redis** | ✅ Channels | WebSocket | ۵ |
| **Liara/S3** | ⚙️ commented | media storage | prod |
| **Bale Bot** | ✅ فعال | SDO internal — | تصمیم |

---

## ۹. تصمیم درباره ماژول‌های SDO

پروژه از SDO فورک شده؛ باید تصمیم بگیرید:

### گزینه A — MH خالص (پیشنهاد برای محصول)

- حذف/غیرفعال: `sdo`, `work`, `crm`, `finance`, `board`, `notion`, `reports` (بخش SDO)
- نگه‌دار: `accounts`, `main`, `blog`, `intro`, `pwa`, `chat` (اگر نیاز باشد)
- **مزیت:** کد تمیز، onboarding ساده
- **هزینه:** حذف فیچرهای تیمی موجود

### گزینه B — Multi-product

- MH و SDO همزمان با feature flag / `Organization.type`
- داشبورد بر اساس نوع سازمان
- **مزیت:** یک کدبیس، دو محصول
- **هزینه:** پیچیدگی permission و UI

### گزینه C — نگه‌داری موقت

- SDO modules بمانند ولی از navigation MH مخفی شوند
- **مزیت:** سریع‌ترین راه تا MVP
- **هزینه:** فنی debt، سردرگمی کاربر

> **توصیه:** گزینه C برای MVP (فاز ۰–۳)، سپس A یا B بر اساس استراتژی کسب‌وکار.

---

## ۱۰. ریسک‌ها و وابستگی‌ها

| ریسک | شدت | راه‌ mitigate |
|------|------|---------------|
| لندینگ featureهایی را تبلیغ می‌کند که نیست | 🔴 بالا | فاز ۰ placeholder یا soft-launch |
| تداخل `crm.Customer` با `ShopCustomer` | 🟡 متوسط | نام‌گذاری و اپ جدا |
| OTP template mismatch | 🔴 بالا | فاز ۰ — fix فوری |
| secrets در settings (`BOT_TOKEN`) | 🔴 بالا | انتقال به env |
| وابستگی به تم legacy SDO | 🟡 متوسط | design system جدید برای workshop |
| هزینه SMS | 🟡 متوسط | billing + محدودیت پلن |
| مقیاس SQLite | 🟡 متوسط | PostgreSQL در prod |

---

## ۱۱. معیارهای موفقیت

### MVP (پایان فاز ۳)

- [ ] ثبت‌نام و OTP مشتری و کارگاه بدون خطا
- [ ] ایجاد کارگاه + ۱۰ مشتری + ۱۰ خودرو
- [ ] صدور فاکتور + PDF
- [ ] ارسال ۱ یادآور SMS موفق
- [ ] ۳ ابزار مشتری کار کند
- [ ] PWA نصب‌شدنی با برند MH

### KPI محصول (۳ ماه پس از launch)

| معیار | هدف اولیه |
|-------|-----------|
| کارگاه ثبت‌نام‌شده | ۵۰+ |
| فاکتور صادر شده | ۵۰۰+ |
| SMS یادآور ارسالی | ۱۰۰۰+ |
| نرخ بازگشت کارگاه (هفتگی) | > ۴۰٪ |
| زمان صدور فاکتور | < ۲ دقیقه |

---

## ۱۲. چک‌لیست اجرایی فاز ۰

برای شروع فوری — قابل اجرا در اسپرینت اول:

```
[ ] 1. config/urls.py — include auth routes
[ ] 2. accounts/views.py — register views (phone + national_id validation)
[ ] 3. accounts/forms.py — CustomerRegisterForm, WorkshopRegisterForm
[ ] 4. Fix verify template name (verify_otp.html → verify.html)
[ ] 5. accounts/urls.py — customer-register, workshop-register, verify, resend-otp
[ ] 6. Login redirect middleware بر اساس customer_profile / workshop_owner_profile
[ ] 7. workshop app scaffold + DashboardView placeholder
[ ] 8. tools app scaffold + index placeholder
[ ] 9. settings.py — PWA_APP_NAME = 'مکانیک همراه'
[ ] 10. about.html + contact.html — extends landing_base
[ ] 11. تست دستی: لندینگ → ثبت‌نام → OTP → redirect
```

### ترتیب پیشنهادی توسعه‌دهنده

```
هفته ۱:  فاز ۰ (auth + routes + rebrand جزئی)
هفته ۲:  فاز ۰ تمام + شروع فاز ۱ (models)
هفته ۳:  فاز ۱ CRUD مشتری/خودرو
هفته ۴:  فاز ۱ داشبورد + onboarding
هفته ۵:  فاز ۲ فاکتور
هفته ۶:  فاز ۲ PDF
هفته ۷:  فاز ۳ یادآور + SMS
هفته ۸:  فاز ۴ ابزارها + فاز ۵ HTMX
```

---

## پیوست — ساختار فایل‌های کلیدی فعلی

```
mechanic_hamrah/
├── accounts/          # User, profiles, OTP (ناقص)
├── intro/             # Landing MH ✅
├── workshop/          # ❌ باید ساخته شود
├── tools/             # ❌ باید ساخته شود
├── main/              # Dashboard SDO, SMS, PWA page
├── blog/              # مقالات
├── sdo/               # پروژه SDO (legacy)
├── crm/               # CRM B2B (legacy)
├── finance/           # مالی SDO (legacy)
├── config/
│   ├── settings.py
│   ├── urls.py
│   └── sdo_staticfiles/intro/   # CSS/لوگوی MH
└── docs/
    └── DEVELOPMENT_PLAN.md      # این سند
```

---

## نگهداری سند

| رویداد | اقدام |
|--------|-------|
| پایان هر فاز | به‌روزرسانی وضعیت چک‌لیست‌ها |
| تغییر معماری | بازبینی بخش ۳ و ۵ |
| تصمیم SDO | ثبت در بخش ۹ |
| MVP launch | تعریف نسخه 2.0 سند |

---

*این سند بر اساس بررسی کدبیس در تاریخ ۱۴۰۴/۰۴/۰۶ تهیه شده و باید همزمان با پیشرفت پروژه به‌روز شود.*
