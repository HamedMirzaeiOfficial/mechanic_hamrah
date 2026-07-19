from io import BytesIO
from pathlib import Path

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils.text import slugify
from PIL import Image, ImageDraw

from blog.models import Article, Category, Tag


def _gradient_thumb(title: str, accent: tuple[int, int, int], size: int = 720) -> ContentFile:
    img = Image.new('RGB', (size, size), accent)
    draw = ImageDraw.Draw(img)
    r, g, b = accent
    for y in range(size):
        t = y / size
        color = (
            int(r * (1 - t) + 11 * t),
            int(g * (1 - t) + 31 * t),
            int(b * (1 - t) + 51 * t),
        )
        draw.line([(0, y), (size, y)], fill=color)

    # Industrial accent bar
    draw.rounded_rectangle((48, size - 140, size - 48, size - 72), radius=18, fill=(245, 158, 11))
    # Soft circle motif
    draw.ellipse((size - 220, -40, size + 40, 220), outline=(255, 255, 255), width=10)
    draw.ellipse((-80, size - 260, 200, size + 40), outline=(251, 191, 36), width=8)

    buf = BytesIO()
    img.save(buf, format='JPEG', quality=88)
    name = f'{slugify(title, allow_unicode=True)[:40] or "article"}.jpg'
    return ContentFile(buf.getvalue(), name=name)


def _body(*sections: str) -> str:
    return '\n'.join(sections)


TIP = (
    '<div style="margin:1.25rem 0;padding:1rem 1.15rem;border-radius:14px;'
    'background:linear-gradient(135deg,#0b1f33,#1a3a57);color:#fff;">'
    '<strong style="color:#fbbf24;">نکته مکانیک همراه:</strong> {text}</div>'
)

WARN = (
    '<div style="margin:1.25rem 0;padding:1rem 1.15rem;border-radius:14px;'
    'border:1px solid rgba(220,38,38,.25);background:rgba(220,38,38,.06);">'
    '<strong style="color:#dc2626;">هشدار:</strong> {text}</div>'
)


ARTICLES = [
    {
        'title': 'چک‌لیست سرویس دوره‌ای خودرو قبل از سفر جاده‌ای',
        'audience': Article.AUDIENCE_CUSTOMER,
        'category': 'نگهداری خودرو',
        'tags': ['سرویس دوره‌ای', 'سفر', 'ایمنی'],
        'reed_time': 6,
        'accent': (26, 58, 87),
        'meta_title': 'سرویس قبل از سفر جاده‌ای | مکانیک همراه',
        'meta_description': 'قبل از سفر طولانی، روغن، ترمز، لاستیک و سیستم خنک‌کننده را با این چک‌لیست سریع بررسی کنید.',
        'body': _body(
            '<p>سفرهای بین‌شهری فشار بیشتری به موتور، ترمز و سیستم خنک‌کننده وارد می‌کنند. '
            'با یک بازدید ۱۵ دقیقه‌ای می‌توانید از خاموش‌شدن وسط جاده جلوگیری کنید.</p>',
            '<h2>۱) مایعات حیاتی</h2>'
            '<ul>'
            '<li>سطح و کیفیت روغن موتور (رنگ تیره و بوی سوختگی = تعویض)</li>'
            '<li>ضدیخ رادیاتور و نبود نشتی زیر خودرو</li>'
            '<li>روغن ترمز و مایع شیشه‌شور</li>'
            '</ul>',
            '<h2>۲) لاستیک و ترمز</h2>'
            '<p>فشار باد را سرد اندازه بگیرید. آج کمتر از ۲ میلی‌متر برای جاده خیس خطرناک است. '
            'اگر پدال ترمز نرم یا صدای سوت می‌دهد، قبل از حرکت به کارگاه بروید.</p>',
            TIP.format(text='در اپ مکانیک همراه یادآور سرویس را فعال کنید تا موعد روغن و فیلتر فراموش نشود.'),
            '<h2>۳) برق و روشنایی</h2>'
            '<p>چراغ جلو، ترمز، راهنما و بوق را تست کنید. باتری بالای ۳ سال را جدی بگیرید؛ '
            'مخصوصاً اگر استارت صبح‌ها ضعیف شده است.</p>',
        ),
    },
    {
        'title': '۵ علامت که می‌گوید روغن موتور را همین هفته عوض کنید',
        'audience': Article.AUDIENCE_CUSTOMER,
        'category': 'روغن و فیلتر',
        'tags': ['روغن موتور', 'سرویس دوره‌ای'],
        'reed_time': 4,
        'accent': (217, 119, 6),
        'meta_title': 'علائم تعویض روغن موتور | مکانیک همراه',
        'meta_description': 'از چراغ روغن تا صدای موتور؛ نشانه‌هایی که نباید نادیده بگیرید.',
        'body': _body(
            '<p>روغن موتور فقط روان‌کار نیست؛ مثل خون موتور، حرارت و ذرات فلزی را هم جابه‌جا می‌کند. '
            'تأخیر در تعویض، هزینه یاتاقان و رینگ را چند برابر می‌کند.</p>',
            '<h2>نشانه‌های هشدار</h2>'
            '<ol>'
            '<li>چراغ روغن یا فشار روغن روی داشبورد</li>'
            '<li>دود آبی از اگزوز</li>'
            '<li>صدای تق‌تق در استارت سرد</li>'
            '<li>مصرف سوخت غیرعادی</li>'
            '<li>روغن روی گیج، سیاه و غلیظ مثل قیر</li>'
            '</ol>',
            WARN.format(text='هرگز روغن‌های با گرانروی متفاوت را قاطی نکنید مگر اینکه کارگاه معتبر توصیه کند.'),
            TIP.format(text='بعد از تعویض، کیلومتر و تاریخ را در بخش یادآور ثبت کنید تا سرویس بعدی دقیق بماند.'),
        ),
    },
    {
        'title': 'لنت ترمز تمام شده یا فقط صدا می‌دهد؟ راهنمای تشخیص خانگی',
        'audience': Article.AUDIENCE_CUSTOMER,
        'category': 'ترمز و ایمنی',
        'tags': ['ترمز', 'ایمنی', 'لنت'],
        'reed_time': 5,
        'accent': (185, 28, 28),
        'meta_title': 'تشخیص خرابی لنت ترمز | مکانیک همراه',
        'meta_description': 'صدا، لرزش پدال و افزایش مسافت توقف؛ چه زمانی باید فوری به تعمیرگاه بروید.',
        'body': _body(
            '<p>سیستم ترمز آخرین خط دفاع شماست. بسیاری از راننده‌ها صدای سوت را «عادی» می‌دانند، '
            'در حالی که سنسور سایش لنت دقیقاً برای همین هشدار طراحی شده است.</p>',
            '<h2>تست‌های سریع</h2>'
            '<ul>'
            '<li><strong>سوت ممتد هنگام ترمز:</strong> معمولاً لنت به حد تعویض رسیده</li>'
            '<li><strong>لرزش فرمان یا پدال:</strong> دیسک تاب‌برداشته یا ضخامت ناهمگون</li>'
            '<li><strong>کشیدن خودرو به یک سمت:</strong> گیر کردن کالیپر یا هوا در مدار</li>'
            '</ul>',
            WARN.format(text='اگر پدال تا کف می‌رود یا ترمز گاز می‌دهد، حرکت نکنید؛ خودرو را بکسل کنید.'),
            '<p>برای انتخاب لنت مناسب مدل خودرو، از کارگاه‌های تأییدشده در بخش «پیدا کردن کارگاه» استفاده کنید.</p>',
        ),
    },
    {
        'title': 'کولر ماشین خنک نمی‌کند؟ ترتیب عیب‌یابی از ساده تا تخصصی',
        'audience': Article.AUDIENCE_CUSTOMER,
        'category': 'سیستم سرمایش',
        'tags': ['کولر', 'عیب‌یابی'],
        'reed_time': 7,
        'accent': (2, 132, 199),
        'meta_title': 'عیب‌یابی کولر خودرو | مکانیک همراه',
        'meta_description': 'فیلتر کابین، گاز کولر، کمپرسور و فن کندانسور را مرحله‌به‌مرحله چک کنید.',
        'body': _body(
            '<p>قبل از شارژ گاز، چند مورد ارزان را بررسی کنید؛ خیلی وقت‌ها مشکل از فیلتر کابین یا فن است.</p>',
            '<h2>مرحله ۱ — داخل کابین</h2>'
            '<p>فیلتر کابین را دربیاورید. اگر سیاه و مرطوب است عوضش کنید. حالت گردش داخلی را روشن کنید '
            'و ببینید جریان هوا قوی است یا نه.</p>',
            '<h2>مرحله ۲ — جلوی رادیاتور</h2>'
            '<p>کندانسور باید تمیز باشد و فن دور تند بگیرد. گرفتگی پشه‌بند و گل‌ولای بازده را نصف می‌کند.</p>',
            '<h2>مرحله ۳ — گاز و کمپرسور</h2>'
            '<p>کلاچ کمپرسور باید هنگام روشن‌شدن کولر درگیر شود. اگر درگیر نمی‌شود، سراغ فشارسنج و برق کمپرسور بروید.</p>',
            TIP.format(text='شارژ گاز را فقط در کارگاه مجهز انجام دهید؛ پر کردن بیش‌ازحد به کمپرسور آسیب می‌زند.'),
        ),
    },
    {
        'title': 'چطور با فاکتور دیجیتال، اعتماد مشتری را ۲ برابر کنید',
        'audience': Article.AUDIENCE_WORKSHOP,
        'category': 'مدیریت کارگاه',
        'tags': ['فاکتور', 'مشتری‌مداری', 'کارگاه'],
        'reed_time': 5,
        'accent': (11, 31, 51),
        'meta_title': 'فاکتور دیجیتال برای تعمیرگاه | مکانیک همراه',
        'meta_description': 'جزئیات قطعه، اجرت و گارانتی را شفاف بنویسید تا مشتری برگردد و معرفی کند.',
        'body': _body(
            '<p>مشتری امروز فاکتور دست‌نویس ناخوانا را نمی‌پذیرد. شفافیت = اعتماد = مراجعه بعدی.</p>',
            '<h2>اقلام ضروری هر فاکتور</h2>'
            '<ul>'
            '<li>نام قطعه + برند + اجرت جداگانه</li>'
            '<li>کیلومتر خودرو و شرح عیب اعلامی مشتری</li>'
            '<li>مدت گارانتی قطعه و اجرت</li>'
            '<li>شماره تماس کارگاه و لینک پیگیری</li>'
            '</ul>',
            TIP.format(text='در مکانیک همراه فاکتور را صادر کنید و از همانجا پیامک یادآور سرویس بعدی بفرستید.'),
            '<h2>ترفند فروش</h2>'
            '<p>در انتهای فاکتور یک پیشنهاد سرویس مکمل بنویسید؛ مثلاً «تا ۳۰۰۰ کیلومتر آینده فیلتر کابین را چک کنید».</p>',
        ),
    },
    {
        'title': 'پکیج قیمت‌گذاری اجرت: از تعویض روغن تا جلوبندی',
        'audience': Article.AUDIENCE_WORKSHOP,
        'category': 'مدیریت کارگاه',
        'tags': ['قیمت‌گذاری', 'اجرت', 'سودآوری'],
        'reed_time': 6,
        'accent': (21, 128, 61),
        'meta_title': 'قیمت‌گذاری اجرت تعمیرگاه | مکانیک همراه',
        'meta_description': 'چارچوب قیمت‌گذاری شفاف برای سرویس‌های پرتقاضا بدون جنگ قیمت با همسایه.',
        'body': _body(
            '<p>قیمت پایین لزوماً مشتری بیشتر نمی‌آورد؛ قیمت مبهم مشتری را فراری می‌دهد.</p>',
            '<h2>مدل سه‌لایه</h2>'
            '<ol>'
            '<li><strong>پایه:</strong> هزینه نفر-ساعت + استهلاک ابزار</li>'
            '<li><strong>ریسک:</strong> خودروهای پیچ‌جوش یا کارکرد بالا</li>'
            '<li><strong>ارزش:</strong> گارانتی و نوبت سریع</li>'
            '</ol>',
            '<h2>نمونه پکیج</h2>'
            '<ul>'
            '<li>تعویض روغن + فیلتر: اجرت ثابت + قطعه متغیر</li>'
            '<li>لنت جلو: اجرت + بازدید دیسک رایگان</li>'
            '<li>جلوبندی: بازدید اولیه جدا، تعمیرات پس از تأیید</li>'
            '</ul>',
            TIP.format(text='لیست قیمت را در تنظیمات کارگاه یک‌بار تعریف کنید تا فاکتورنویسی سرعت بگیرد.'),
        ),
    },
    {
        'title': 'یادآور سرویس پیامکی: اسکریپت‌هایی که جواب می‌دهند',
        'audience': Article.AUDIENCE_WORKSHOP,
        'category': 'پیامک و بازاریابی',
        'tags': ['پیامک', 'یادآور', 'بازاریابی'],
        'reed_time': 4,
        'accent': (124, 58, 237),
        'meta_title': 'متن پیامک یادآور سرویس | مکانیک همراه',
        'meta_description': 'نمونه متن کوتاه و محترمانه برای دعوت مشتری به سرویس بعدی بدون اسپم.',
        'body': _body(
            '<p>پیامک خوب کوتاه، شخصی و دارای یک دعوت روشن است. از تهدید و اغراق پرهیز کنید.</p>',
            '<h2>نمونه متن‌ها</h2>'
            '<p><em>«سلام {نام}، روغن خودروی شما تا ۵۰۰ کیلومتر دیگر به موعد می‌رسد. '
            'برای رزرو نوبت در کارگاه {نام‌کارگاه} همین پیام را جواب دهید.»</em></p>'
            '<p><em>«{نام} عزیز، ۶ ماه از بازدید ترمز گذشته. یک چکاپ ۱۵ دقیقه‌ای رایگان رزرو کنید.»</em></p>',
            WARN.format(text='بیش از ۲ یادآور در ماه برای یک مشتری نفرستید؛ اعتماد را می‌سوزاند.'),
            TIP.format(text='در پنل پیامک مکانیک همراه از سگمنت «موعد روغن» استفاده کنید تا ارسال هدفمند شود.'),
        ),
    },
    {
        'title': 'استاندارد پذیرش خودرو در کارگاه: از ورود تا تحویل',
        'audience': Article.AUDIENCE_WORKSHOP,
        'category': 'مدیریت کارگاه',
        'tags': ['پذیرش', 'فرآیند', 'کیفیت'],
        'reed_time': 8,
        'accent': (15, 23, 42),
        'meta_title': 'فرآیند پذیرش خودرو در تعمیرگاه | مکانیک همراه',
        'meta_description': 'چک‌لیست پذیرش، عکس وضعیت بدنه، تأیید برآورد و تحویل با توضیح کار انجام‌شده.',
        'body': _body(
            '<p>۹۰٪ اختلافات کارگاه و مشتری از پذیرش مبهم شروع می‌شود. یک فرآیند ثابت بنویسید و همه تکنسین‌ها همان را اجرا کنند.</p>',
            '<h2>گام‌ها</h2>'
            '<ol>'
            '<li>ثبت کیلومتر، سوخت و شکایت مشتری</li>'
            '<li>عکس از چهار طرف بدنه و داخل اتاق</li>'
            '<li>برآورد اولیه کتبی قبل از شروع کار اضافه</li>'
            '<li>تست نهایی و توضیح به زبان ساده هنگام تحویل</li>'
            '</ol>',
            TIP.format(text='خودرو و مشتری را در مکانیک همراه ثبت کنید تا تاریخچه سرویس همیشه دم دست باشد.'),
        ),
    },
    {
        'title': 'باتری خودرو در زمستان و تابستان؛ عمر بیشتر با عادت‌های درست',
        'audience': Article.AUDIENCE_ALL,
        'category': 'برق خودرو',
        'tags': ['باتری', 'نگهداری'],
        'reed_time': 5,
        'accent': (234, 88, 12),
        'meta_title': 'افزایش عمر باتری خودرو | مکانیک همراه',
        'meta_description': 'چطور در گرما و سرما از سولفاته شدن و دشارژ عمیق باتری جلوگیری کنید.',
        'body': _body(
            '<p>باتری از گرمای موتورخانه و استارت‌های کوتاه شهری بیشتر از سن تقویمی آسیب می‌بیند.</p>',
            '<h2>عادت‌های طلایی</h2>'
            '<ul>'
            '<li>مسیرهای کمتر از ۱۰ دقیقه را پشت سر هم جمع کنید</li>'
            '<li>سیستم صوتی و چراغ را قبل از استارت خاموش کنید</li>'
            '<li>هر ۶ ماه ولتاژ استراحت را اندازه بگیرید (زیر ۱۲.۴ ولت = بررسی)</li>'
            '</ul>',
            TIP.format(text='اگر صبح‌ها استارت ضعیف شده، قبل از تعویض باتری، دینام و اتصالات را هم چک کنید.'),
        ),
    },
    {
        'title': 'راهنمای انتخاب کارگاه معتبر؛ این سؤال‌ها را حتماً بپرسید',
        'audience': Article.AUDIENCE_CUSTOMER,
        'category': 'انتخاب کارگاه',
        'tags': ['کارگاه', 'مشتری', 'اعتماد'],
        'reed_time': 4,
        'accent': (30, 64, 175),
        'meta_title': 'انتخاب تعمیرگاه معتبر | مکانیک همراه',
        'meta_description': 'گارانتی، فاکتور رسمی، تخصص برند خودرو و شفافیت قیمت را قبل از سپردن خودرو چک کنید.',
        'body': _body(
            '<p>قیمت پایین بدون گارانتی، گران‌ترین انتخاب ممکن است.</p>',
            '<h2>سؤال‌های کلیدی</h2>'
            '<ul>'
            '<li>آیا فاکتور جدا برای قطعه و اجرت می‌دهید؟</li>'
            '<li>گارانتی قطعه چند روز/کیلومتر است؟</li>'
            '<li>آیا روی مدل خودروی من سابقه کار دارید؟</li>'
            '<li>کار اضافه را قبل از اجرا هماهنگ می‌کنید؟</li>'
            '</ul>',
            TIP.format(text='در بخش کارگاه‌های مکانیک همراه، کارگاه‌های ویژه و امتیازدار را فیلتر کنید.'),
        ),
    },
]


class Command(BaseCommand):
    help = 'Create polished demo blog articles for Mechanic Hamrah (customer + workshop)'

    def add_arguments(self, parser):
        parser.add_argument(
            '--reset-demo',
            action='store_true',
            help='Delete previously seeded demo articles (code prefix MHDEMO) before creating',
        )

    @transaction.atomic
    def handle(self, *args, **options):
        if options['reset_demo']:
            deleted, _ = Article.objects.filter(code__startswith='MHDEMO').delete()
            self.stdout.write(self.style.WARNING(f'Removed {deleted} demo article rows'))

        categories = {}
        for ordering, title in enumerate(
            [
                'نگهداری خودرو',
                'روغن و فیلتر',
                'ترمز و ایمنی',
                'سیستم سرمایش',
                'برق خودرو',
                'انتخاب کارگاه',
                'مدیریت کارگاه',
                'پیامک و بازاریابی',
            ],
            start=1,
        ):
            cat, _ = Category.objects.get_or_create(
                title=title,
                defaults={'menu': True, 'ordering': ordering},
            )
            categories[title] = cat

        tags = {}
        for title in {
            tag
            for item in ARTICLES
            for tag in item['tags']
        }:
            tag, _ = Tag.objects.get_or_create(title=title)
            tags[title] = tag

        created = 0
        updated = 0
        for index, item in enumerate(ARTICLES, start=1):
            code = f'MHDEMO{index:02d}'
            slug = slugify(item['title'], allow_unicode=True)
            article = Article.objects.filter(code=code).first()
            if article is None:
                article = Article.objects.filter(slug=slug).first()

            defaults = {
                'title': item['title'],
                'body': item['body'],
                'audience': item['audience'],
                'category': categories[item['category']],
                'reed_time': item['reed_time'],
                'publish': True,
                'meta_title': item['meta_title'],
                'meta_description': item['meta_description'],
                'views': 40 + index * 17,
                'code': code,
                'slug': slug,
            }

            if article is None:
                article = Article(**defaults)
                article.save()
                thumb = _gradient_thumb(item['title'], item['accent'])
                article.thumbnail.save(thumb.name, thumb, save=True)
                created += 1
            else:
                for key, value in defaults.items():
                    setattr(article, key, value)
                article.save()
                if not article.thumbnail:
                    thumb = _gradient_thumb(item['title'], item['accent'])
                    article.thumbnail.save(thumb.name, thumb, save=True)
                updated += 1

            article.tags.set([tags[t] for t in item['tags']])

        self.stdout.write(self.style.SUCCESS(
            f'Demo articles ready: {created} created, {updated} updated '
            f'(customer /workshop /all). Browse /blog/customer/ and /blog/workshop/'
        ))
