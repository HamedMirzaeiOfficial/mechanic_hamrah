# Requirements Document

## Introduction

«همراه مکانیک» یک وب‌اپلیکیشن Django-based است که به‌صورت PWA قابل نصب روی موبایل می‌باشد.
این پلتفرم دو دسته کاربر اصلی دارد: **تعویض‌روغنی‌ها** و **مکانیک‌ها**. هر دسته پنل مدیریتی
مجزا با منوی اختصاصی دارند. کاربران عادی (مشتریان خودرو) نیز می‌توانند اپ را نصب کرده و
از محتوا، ابزارها و اطلاع‌رسانی‌ها بهره‌مند شوند.

هدف اصلی: ارائه ابزار مدیریت مشتری، ارسال پیامک هوشمند، صدور فاکتور، پوش‌نوتیفیکیشن،
سیستم تخفیف/امتیاز، و محتوای تخصصی خودرو — همه در یک تجربه real-time بدون reload صفحه.

پیاده‌سازی روی زیرساخت موجود Django 4.2 با استفاده از Django Channels (WebSocket)،
HTMX، Alpine.js، Kavenegar SMS، و Firebase Cloud Messaging (FCM) انجام می‌شود.

---

## Glossary

- **System**: وب‌اپلیکیشن همراه مکانیک
- **Workshop**: کسب‌وکار ثبت‌شده در سیستم (تعویض‌روغنی یا مکانیک)
- **Workshop_Owner**: کاربر دارای نقش مالک یا مدیر یک Workshop
- **Customer**: مشتری نهایی که خودرو دارد و از خدمات Workshop استفاده می‌کند
- **Vehicle**: خودروی ثبت‌شده متعلق به یک Customer
- **Invoice**: فاکتور خدمات صادرشده توسط Workshop برای یک Customer
- **SMS_Service**: سرویس ارسال پیامک مبتنی بر Kavenegar
- **FCM_Service**: سرویس ارسال پوش‌نوتیفیکیشن مبتنی بر Firebase Cloud Messaging
- **Plan**: پلن اشتراک قابل خرید توسط Workshop_Owner
- **Invite_Code**: کد دعوت یکتا که Workshop_Owner می‌تواند به دیگران بدهد
- **Credit**: امتیاز/اعتبار قابل استفاده برای تخفیف در خرید Plan
- **Scheduler**: موتور زمان‌بندی مبتنی بر django-crontab
- **Notification_Hub**: لایه مرکزی مدیریت پوش‌نوتیف و پیامک
- **PWA**: Progressive Web App قابل نصب روی موبایل
- **Article**: مقاله یا مطلب علمی/تخصصی منتشرشده در سیستم
- **Tool**: ابزار محاسباتی (مثل تخمین قیمت، محاسبه تعویض روغن)
- **Ad_Plan**: پلن تبلیغاتی قابل خرید توسط Workshop_Owner

---

## Requirements

---

### نیازمندی ۱: احراز هویت با کد ملی و شماره موبایل

**User Story:** به‌عنوان یک کاربر، می‌خواهم با کد ملی و شماره موبایل ثبت‌نام و وارد شوم،
تا هویتم به‌صورت یکتا در سیستم شناخته شود.

#### معیارهای پذیرش

1. THE System SHALL require a unique 11-digit Iranian mobile phone number for each user account.
2. THE System SHALL require a unique 10-digit Iranian national ID (کد ملی) for each user account.
3. WHEN a user submits a registration form with a valid mobile number and national ID, THE System SHALL send a 5-digit OTP via SMS_Service to the provided mobile number within 30 seconds.
4. WHEN a user submits an OTP within 3 minutes of issuance, THE System SHALL verify the code and activate the session.
5. IF a user submits an incorrect OTP more than 5 times within a 10-minute window, THEN THE System SHALL lock the verification attempt for 10 minutes and display a descriptive error message.
6. IF a mobile number or national ID already exists in the database, THEN THE System SHALL return a descriptive error message without creating a duplicate account.
7. WHEN a user successfully authenticates, THE System SHALL redirect them to the dashboard corresponding to their assigned role (Workshop_Owner or Customer).
8. THE System SHALL store session cookies with HttpOnly and Secure flags set to true.

---

### نیازمندی ۲: مدیریت Workshop و نقش‌های کاربری

**User Story:** به‌عنوان یک Workshop_Owner، می‌خواهم کسب‌وکارم را ثبت کنم و نوع آن را
(تعویض‌روغنی یا مکانیک) مشخص کنم، تا منوی مناسب کسب‌وکارم نمایش داده شود.

#### معیارهای پذیرش

1. THE System SHALL support two Workshop types: `oil_change` (تعویض‌روغنی) and `mechanic` (مکانیک).
2. WHEN a Workshop_Owner registers a Workshop with type `oil_change`, THE System SHALL display the oil-change-specific menu including: مشتریان، فاکتورها، پیامک، یادآور تعویض روغن، و گزارش‌ها.
3. WHEN a Workshop_Owner registers a Workshop with type `mechanic`, THE System SHALL display the mechanic-specific menu including: مشتریان، فاکتورها، پیامک، تاریخچه تعمیرات، و گزارش‌ها.
4. THE System SHALL allow a single user account to own or manage multiple Workshops.
5. WHEN a Workshop_Owner accesses the dashboard, THE System SHALL display only the data belonging to their own Workshop.
6. THE System SHALL enforce role-based access control so that a Customer cannot access Workshop_Owner management pages.

---

### نیازمندی ۳: مدیریت مشتریان و خودروها

**User Story:** به‌عنوان یک Workshop_Owner، می‌خواهم مشتریانم و خودروهایشان را ثبت و
مدیریت کنم، تا سابقه خدمات هر خودرو را داشته باشم.

#### معیارهای پذیرش

1. THE System SHALL allow a Workshop_Owner to create a Customer record with: نام، شماره موبایل، و اطلاعات اختیاری (ایمیل، آدرس).
2. THE System SHALL allow a Workshop_Owner to associate one or more Vehicles with a Customer, each Vehicle having: پلاک، مدل، سال ساخت، و کیلومتر فعلی.
3. WHEN a Workshop_Owner updates the mileage of a Vehicle, THE System SHALL record the update timestamp and previous mileage value.
4. THE System SHALL allow a Workshop_Owner to search Customers by name or mobile number with results appearing within 500ms without page reload.
5. WHEN a Workshop_Owner views a Customer profile, THE System SHALL display all associated Vehicles and their service history in chronological order.
6. THE System SHALL allow a Workshop_Owner to import Customer records from a CSV file with columns: نام، موبایل، پلاک.
7. IF a CSV import row contains a duplicate mobile number, THEN THE System SHALL skip that row and report it in an import summary.

---

### نیازمندی ۴: صدور و مدیریت فاکتور

**User Story:** به‌عنوان یک Workshop_Owner، می‌خواهم فاکتور خدمات را ثبت و برای مشتری
ارسال کنم، تا سابقه مالی شفافی داشته باشم.

#### معیارهای پذیرش

1. THE System SHALL allow a Workshop_Owner to create an Invoice linked to a Customer and a Vehicle, containing: ردیف‌های خدمات، مبلغ هر ردیف، تخفیف، و مبلغ نهایی.
2. WHEN a Workshop_Owner saves an Invoice, THE System SHALL assign a unique sequential invoice number per Workshop.
3. THE System SHALL allow a Workshop_Owner to add, edit, or remove line items from an Invoice before it is marked as finalized.
4. WHEN an Invoice is finalized, THE System SHALL prevent further editing of its line items.
5. THE System SHALL generate a printable PDF view of each Invoice containing: لوگو Workshop، اطلاعات مشتری، جزئیات خودرو، ردیف‌های خدمات، و مبلغ نهایی.
6. WHEN an Invoice is finalized, THE System SHALL optionally send an SMS notification to the Customer's mobile number containing the invoice total and a link to view it.
7. THE System SHALL allow a Workshop_Owner to filter Invoices by date range, Customer name, or payment status.
8. WHEN a Workshop_Owner views the Invoice list, THE System SHALL update the list in real-time when a new Invoice is created by another session of the same Workshop, without page reload.

---

### نیازمندی ۵: ارسال پیامک گروهی

**User Story:** به‌عنوان یک Workshop_Owner، می‌خواهم به گروهی از مشتریانم پیامک بفرستم،
تا آن‌ها را از تخفیف‌ها یا اخبار مطلع کنم.

#### معیارهای پذیرش

1. THE System SHALL allow a Workshop_Owner to compose a bulk SMS message and select recipients from their Customer list by: همه مشتریان، فیلتر بر اساس مدل خودرو، یا انتخاب دستی.
2. WHEN a Workshop_Owner sends a bulk SMS, THE SMS_Service SHALL deliver the message to all selected recipients within 60 seconds.
3. THE System SHALL display the estimated SMS credit cost before the Workshop_Owner confirms the send action.
4. WHEN a bulk SMS send is completed, THE System SHALL record a log entry per recipient containing: شماره موبایل، وضعیت ارسال، و کد وضعیت Kavenegar.
5. IF the Workshop_Owner's SMS credit balance is insufficient for the selected recipients, THEN THE System SHALL display a descriptive error message and prevent the send action.
6. THE System SHALL allow a Workshop_Owner to view the history of all bulk SMS campaigns with their send date, recipient count, and delivery status summary.

---

### نیازمندی ۶: پیامک برنامه‌ریزی‌شده (یادآور هوشمند)

**User Story:** به‌عنوان یک Workshop_Owner، می‌خواهم پیامک یادآور خودکار بر اساس ماه
یا کیلومتر کارکرد خودرو ارسال شود، تا مشتریان به موقع برای سرویس مراجعه کنند.

#### معیارهای پذیرش

1. THE System SHALL allow a Workshop_Owner to define a reminder rule per Vehicle specifying: نوع یادآور (ماه‌محور یا کیلومتر‌محور)، مقدار آستانه، و متن پیامک.
2. WHEN a reminder rule is of type `month_based` and the elapsed months since the last service equals the threshold, THE Scheduler SHALL trigger SMS_Service to send the reminder SMS to the Customer's mobile number.
3. WHEN a reminder rule is of type `mileage_based` and the Workshop_Owner updates the Vehicle mileage to a value within 500 km of the threshold, THE System SHALL trigger SMS_Service to send the reminder SMS within 5 minutes.
4. THE System SHALL allow a Workshop_Owner to enable or disable any reminder rule without deleting it.
5. WHEN a reminder SMS is sent, THE System SHALL record a log entry containing: Vehicle plate, Customer mobile, rule type, and send timestamp.
6. IF a reminder SMS fails to send due to an SMS_Service error, THEN THE System SHALL retry the send once after 10 minutes and log the final status.

---

### نیازمندی ۷: پوش‌نوتیفیکیشن (FCM)

**User Story:** به‌عنوان یک Workshop_Owner، می‌خواهم پوش‌نوتیف به مشتریانم بفرستم،
تا بدون نیاز به پیامک با آن‌ها در ارتباط باشم.

#### معیارهای پذیرش

1. WHEN a Customer installs the PWA and grants notification permission, THE System SHALL register the device FCM token via FCM_Service and associate it with the Customer account.
2. THE System SHALL allow a Workshop_Owner to send a push notification to: همه مشتریان Workshop، یا یک Customer مشخص.
3. WHEN a Workshop_Owner sends a push notification, THE FCM_Service SHALL deliver it to all registered devices of the selected recipients within 30 seconds.
4. THE System SHALL allow a Workshop_Owner to compose a push notification with: عنوان (حداکثر 50 کاراکتر)، متن (حداکثر 200 کاراکتر)، و لینک اختیاری.
5. WHEN a Customer's FCM token becomes invalid (HTTP 404 from FCM), THE System SHALL remove the invalid token from the database.
6. THE System SHALL display a delivery report per push notification campaign showing: تعداد ارسال‌شده، تعداد موفق، و تعداد ناموفق.

---

### نیازمندی ۸: سیستم کد دعوت، تخفیف، و امتیاز

**User Story:** به‌عنوان یک Workshop_Owner، می‌خواهم با کد دعوت، تخفیف یا امتیاز دریافت
کنم تا پلن را ارزان‌تر بخرم.

#### معیارهای پذیرش

1. THE System SHALL generate a unique alphanumeric Invite_Code for each Workshop_Owner upon account creation.
2. WHEN a new Workshop_Owner registers using a valid Invite_Code, THE System SHALL credit the referring Workshop_Owner's account with a defined Credit amount.
3. WHEN a new Workshop_Owner registers using a valid Invite_Code, THE System SHALL apply a one-time discount of a defined percentage to the new Workshop_Owner's first Plan purchase.
4. THE System SHALL allow a Workshop_Owner to view their current Credit balance and transaction history.
5. WHEN a Workshop_Owner purchases a Plan, THE System SHALL allow them to apply available Credit to reduce the payable amount, up to 50% of the Plan price.
6. IF an Invite_Code has been used more than its defined maximum usage count, THEN THE System SHALL reject it and display a descriptive error message.
7. THE System SHALL allow the platform administrator to configure the Credit amount per referral and the discount percentage.

---

### نیازمندی ۹: مدیریت پلن اشتراک و پلن تبلیغاتی

**User Story:** به‌عنوان یک Workshop_Owner، می‌خواهم پلن مناسب کسب‌وکارم را خریداری
کنم تا به امکانات کامل سیستم دسترسی داشته باشم.

#### معیارهای پذیرش

1. THE System SHALL define subscription Plans with attributes: عنوان، مدت (روز)، قیمت (ریال)، سقف ارسال پیامک ماهانه، و سقف ارسال پوش‌نوتیف ماهانه.
2. WHEN a Workshop_Owner's active Plan expires, THE System SHALL restrict access to SMS sending, push notification, and Invoice creation features until a new Plan is purchased.
3. THE System SHALL define Ad_Plans with attributes: عنوان، مدت (روز)، قیمت (ریال)، و نوع نمایش تبلیغ (بنر در اپ مشتریان).
4. WHEN a Workshop_Owner purchases an Ad_Plan, THE System SHALL display the Workshop's advertisement banner to Customers in the geographic area defined in the Ad_Plan.
5. THE System SHALL integrate with an Iranian payment gateway (درگاه پرداخت) to process Plan and Ad_Plan purchases.
6. WHEN a payment is successful, THE System SHALL activate the purchased Plan or Ad_Plan immediately and send a confirmation SMS to the Workshop_Owner.
7. IF a payment transaction fails, THEN THE System SHALL log the failure with the gateway error code and display a descriptive error message to the Workshop_Owner.
8. THE System SHALL display the remaining days and usage quota of the active Plan on the Workshop_Owner dashboard.

---

### نیازمندی ۱۰: محتوای مقالات و مطالب علمی

**User Story:** به‌عنوان یک کاربر (Customer یا Workshop_Owner)، می‌خواهم مقالات و
مطالب علمی خودرویی بخوانم، تا دانشم را افزایش دهم.

#### معیارهای پذیرش

1. THE System SHALL provide a content section containing Articles categorized as: مقالات عمومی و مطالب علمی/فنی.
2. THE System SHALL allow a platform administrator to create, edit, and publish Articles using a rich-text editor.
3. WHEN a user opens an Article, THE System SHALL increment the Article's view counter by 1.
4. THE System SHALL display Articles with: عنوان، تصویر شاخص، دسته‌بندی، زمان مطالعه، و تاریخ انتشار.
5. THE System SHALL allow users to search Articles by keyword with results appearing within 500ms without page reload.
6. WHERE a Workshop_Owner has an active Plan, THE System SHALL allow them to share Articles with their Customers via push notification.

---

### نیازمندی ۱۱: ابزارهای محاسباتی و تخمین قیمت

**User Story:** به‌عنوان یک کاربر، می‌خواهم از ابزارهای محاسباتی خودرویی استفاده کنم،
تا اطلاعات مفیدی درباره خودرویم به دست بیاورم.

#### معیارهای پذیرش

1. THE System SHALL provide a price estimation tool that calculates the estimated cost of common services (تعویض روغن، تعویض لنت، تعویض فیلتر) based on: مدل خودرو و نوع خدمت.
2. WHEN a user submits inputs to the price estimation tool, THE System SHALL return the estimated price range within 300ms without page reload.
3. THE System SHALL provide an oil change interval calculator that outputs the recommended next service date and mileage based on: مدل خودرو، تاریخ آخرین تعویض، و کیلومتر فعلی.
4. THE System SHALL provide a tire pressure reference tool that displays the recommended tire pressure for a given vehicle model.
5. THE System SHALL allow the platform administrator to update the price and specification data used by the tools without code deployment.

---

### نیازمندی ۱۲: تجربه Real-Time و PWA

**User Story:** به‌عنوان یک کاربر، می‌خواهم اپ را روی موبایلم نصب کنم و تغییرات را
بدون reload صفحه ببینم، تا تجربه‌ای شبیه اپ native داشته باشم.

#### معیارهای پذیرش

1. THE System SHALL be installable as a PWA on Android and iOS devices with a valid Web App Manifest and Service Worker.
2. THE System SHALL use HTMX or WebSocket (Django Channels) to update UI components without full page reload for: لیست فاکتورها، لیست مشتریان، و وضعیت ارسال پیامک.
3. WHEN a Workshop_Owner creates a new Invoice, THE System SHALL push a real-time notification to all active sessions of the same Workshop within 2 seconds.
4. THE System SHALL cache static assets and the last-viewed dashboard page in the Service Worker so that the app shell loads within 2 seconds on a 3G connection.
5. WHEN the device is offline, THE System SHALL display a descriptive offline message and queue any pending form submissions for retry when connectivity is restored.
6. THE System SHALL support RTL (right-to-left) layout throughout all pages.
7. THE System SHALL achieve a Lighthouse PWA score of 80 or above on mobile.

---

### نیازمندی ۱۳: داشبورد و گزارش‌گیری

**User Story:** به‌عنوان یک Workshop_Owner، می‌خواهم داشبوردی با آمار کلیدی کسب‌وکارم
داشته باشم، تا عملکرد Workshop را رصد کنم.

#### معیارهای پذیرش

1. THE System SHALL display on the Workshop_Owner dashboard: تعداد مشتریان فعال، تعداد فاکتورهای این ماه، مجموع درآمد این ماه، و تعداد یادآورهای ارسال‌شده این ماه.
2. THE System SHALL provide a monthly revenue chart updated in real-time when new Invoices are finalized.
3. THE System SHALL allow a Workshop_Owner to export Invoice data for a selected date range as an Excel file.
4. WHEN a Workshop_Owner views the dashboard, THE System SHALL load all dashboard widgets within 3 seconds on a standard broadband connection.
5. THE System SHALL display the remaining SMS and push notification quota for the active Plan on the dashboard.

---

### نیازمندی ۱۴: پنل مدیریت پلتفرم (Super Admin)

**User Story:** به‌عنوان مدیر پلتفرم، می‌خواهم همه Workshop‌ها، پلن‌ها، و محتوا را
مدیریت کنم، تا پلتفرم را به‌درستی اداره کنم.

#### معیارهای پذیرش

1. THE System SHALL provide a super-admin panel accessible only to users with the `is_super_admin` flag set to true.
2. THE System SHALL allow the super-admin to create, edit, deactivate, and delete Plan and Ad_Plan definitions.
3. THE System SHALL allow the super-admin to view all Workshops, their active Plans, and their usage statistics.
4. THE System SHALL allow the super-admin to send a platform-wide push notification to all registered PWA users.
5. THE System SHALL allow the super-admin to configure: نرخ Credit کد دعوت، درصد تخفیف اول، و حداکثر استفاده از هر کد دعوت.
6. WHEN a Workshop is deactivated by the super-admin, THE System SHALL immediately revoke the Workshop_Owner's access to management features.
