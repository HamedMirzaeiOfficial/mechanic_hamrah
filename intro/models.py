from django.db import models
from main.models import General
from config.base_models import TimeGeneral

class CompanyBrand(General):
    title = models.CharField(max_length=100)
    image = models.ImageField(verbose_name='لوگو برند', upload_to='intro/customer_companies/')
    ordering = models.PositiveSmallIntegerField(default=1, help_text='عدد کمتر اولویت نمایش بالاتری دارد')

    class Meta:
        verbose_name = 'شرکت'
        verbose_name_plural = 'برند شرکت‌ها'
        ordering = ('ordering', )
    
    def __str__(self):
        return self.title



class License(General):
    title = models.CharField(max_length=100)
    image = models.ImageField(verbose_name='تصویر مجوز', upload_to='intro/licenses/')
    ordering = models.PositiveSmallIntegerField(default=1, help_text='عدد کمتر اولویت نمایش بالاتری دارد')

    class Meta:
        verbose_name = 'مجوز'
        verbose_name_plural = 'مجوزهای اس دو'
        ordering = ('ordering', )
    
    def __str__(self):
        return self.title



class ContactUs(TimeGeneral):
    full_name = models.CharField(max_length=128)
    message = models.TextField()
    email = models.EmailField()

    class Meta:
        ordering = ('-created_at', )
        verbose_name = 'ارتباط با ما'
        verbose_name_plural = 'ارتباط با ما'


    def __str__(self) -> str:
        return self.full_name