from django.db import models
from django.urls import reverse
from config.base_models import TimeGeneral
from jalali_date import datetime2jalali, date2jalali
from colorfield.fields import ColorField
from simple_history.models import HistoricalRecords
from datetime import *
from django.utils.text import slugify
from django.core.validators import MaxLengthValidator
from . managers import PublishedManager
from . utils import get_random_code
from django_ckeditor_5.fields import CKEditor5Field


class SEO(models.Model):
    meta_title = models.TextField(verbose_name="meta title (SEO)", validators=[MaxLengthValidator(160)], \
        null=True, help_text="حداکثر 160 کاراکتر")
    meta_description = models.TextField(verbose_name="meta description (SEO)",\
        validators=[MaxLengthValidator(260)], null=True, help_text="حداکثر 260 کاراکتر")

    class Meta:
        abstract = True


class Category(TimeGeneral):
    slug = models.SlugField(blank=True, null=True, unique=True, \
            allow_unicode=True, verbose_name='پیوند یکتا فارسی')
    title = models.CharField(max_length=128, verbose_name='عنوان فارسی دسته بندی')
    menu = models.BooleanField(default=False, verbose_name='نمایش در منو سایت')
    ordering = models.PositiveSmallIntegerField(default=1, help_text='عدد ۱ بالاترین اولویت را دارد', verbose_name='اولویت نمایش')
    views = models.PositiveIntegerField(default=0, verbose_name='بازدیدها')
    code = models.CharField(max_length=30, null=True, blank=True)

    def __str__(self) -> str:
        return self.title
    
    class Meta:
        ordering = ('ordering', 'title')
        verbose_name = 'دسته بندی'
        verbose_name_plural = 'دسته بندی‌ها'

    def save(self, *args, **kwargs):
        if not self.slug :
            self.slug = slugify(self.title, allow_unicode=True)
        if not self.code :
            new_code = get_random_code()
            while Category.objects.only('code').values('code').filter(code=new_code).exists():
                new_code = get_random_code()
            self.code = new_code
        super().save(*args, **kwargs)

    def increment_views(self):
        self.views += 1
        self.save()

    @property
    def get_views(self):
        return self.views + 100 


class Tag(TimeGeneral):
    slug = models.SlugField(blank=True, null=True, unique=True, \
            allow_unicode=True, verbose_name='پیوند یکتا فارسی')
    title = models.CharField(max_length=128, verbose_name='عنوان فارسی دسته بندی')
    views = models.PositiveIntegerField(default=0, verbose_name='بازدیدها')
    code = models.CharField(max_length=30, null=True, blank=True)

    def __str__(self) -> str:
        return self.title
    
    class Meta:
        ordering = ('title', )
        verbose_name = 'هشتگ'
        verbose_name_plural = 'هشتگ ها'

    def save(self, *args, **kwargs):
        if not self.slug :
            self.slug = slugify(self.title, allow_unicode=True)
        if not self.code :
            new_code = get_random_code()
            while Tag.objects.only('code').values('code').filter(code=new_code).exists():
                new_code = get_random_code()
            self.code = new_code
        super().save(*args, **kwargs)

    def increment_views(self):
        self.views += 1
        self.save()

    @property
    def get_views(self):
        return self.views + 100 
    

class Article(SEO, TimeGeneral):
    AUDIENCE_CUSTOMER = 'customer'
    AUDIENCE_WORKSHOP = 'workshop'
    AUDIENCE_ALL = 'all'
    AUDIENCE_CHOICES = [
        (AUDIENCE_CUSTOMER, 'مشتری'),
        (AUDIENCE_WORKSHOP, 'مکانیک / کارگاه'),
        (AUDIENCE_ALL, 'همه'),
    ]

    publish = models.BooleanField(default=True, verbose_name="در سایت منتشر شود", \
        help_text="غیرفعال بودن این فیلد به معنی پیش نویس بودن مقاله و عدم انتشار آن در سایت می‌باشد.")
    audience = models.CharField(
        max_length=20,
        choices=AUDIENCE_CHOICES,
        default=AUDIENCE_ALL,
        verbose_name='مخاطب',
    )
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='articles')
    thumbnail = models.ImageField(null=True, upload_to='blogs/images/', \
        verbose_name="تصویر شاخص", help_text="ابعاد عکس مربعی و حجم آن کمتر از 1 مگابایت باشد.")
    title = models.CharField(max_length=225, null=True, verbose_name="عنوان مقاله")
    body = CKEditor5Field('Text', config_name='default')
    
    tags = models.ManyToManyField(Tag, related_name='articles', blank=True, verbose_name="هشتگ‌ها")
    reed_time = models.PositiveSmallIntegerField(null=True, default=3, verbose_name="مدت زمان خواندن متن")
    views = models.PositiveIntegerField (default=0, verbose_name="بازدیدها")
    slug = models.SlugField(max_length=225, blank=True, unique=True, allow_unicode=True, verbose_name="پیوند یکتا")
    code = models.CharField(max_length=30, null=True, blank=True)

    # Model managers
    objects = models.Manager()  # The default manager.
    published = PublishedManager()  # Our custom manager.

    def save(self, *args, **kwargs):
        if not self.slug :
            self.slug = slugify(self.title, allow_unicode=True)
        if not self.code :
            new_code = get_random_code()
            while Article.objects.only('code').values('code').filter(code=new_code).exists():
                new_code = get_random_code()
            self.code = new_code
        super().save(*args, **kwargs)

    def increment_views(self):
        self.views += 1
        self.save()

    @property
    def get_views(self):
        return self.views + 100 
    
    def __str__(self) -> str:
        return self.title
    
    class Meta:
        ordering = ('-created_at', )
        verbose_name = 'مقاله'
        verbose_name_plural = 'مقالات'

    @property
    def get_absolute_url(self):
        return reverse("blog:article-details", kwargs={"slug": self.slug})
    
    

