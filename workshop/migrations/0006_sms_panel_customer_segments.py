# Generated manually

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('workshop', '0005_businesscategory_workshop_categories'),
    ]

    operations = [
        migrations.CreateModel(
            name='WorkshopCustomerSegment',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=60, verbose_name='نام دسته')),
                ('description', models.TextField(blank=True, verbose_name='توضیح')),
                ('color', models.CharField(blank=True, default='#2563eb', max_length=7, verbose_name='رنگ')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='تاریخ ثبت')),
                ('workshop', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='customer_segments', to='workshop.workshop', verbose_name='کارگاه')),
            ],
            options={
                'verbose_name': 'دسته مشتری',
                'verbose_name_plural': 'دسته\u200cهای مشتری',
                'ordering': ('name',),
            },
        ),
        migrations.AddConstraint(
            model_name='workshopcustomersegment',
            constraint=models.UniqueConstraint(fields=('workshop', 'name'), name='workshop_customer_segment_unique'),
        ),
        migrations.CreateModel(
            name='WorkshopSmsConfig',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('provider', models.CharField(choices=[('kavenegar', 'کاوه\u200cنگار'), ('melipayamak', 'ملی\u200cپیامک'), ('smsir', 'SMS.ir'), ('ippanel', 'IPPanel')], default='kavenegar', max_length=20, verbose_name='پنل پیامک')),
                ('api_key', models.CharField(blank=True, max_length=120, verbose_name='کلید API')),
                ('api_secret', models.CharField(blank=True, max_length=120, verbose_name='رمز / Secret')),
                ('username', models.CharField(blank=True, max_length=80, verbose_name='نام کاربری')),
                ('sender_line', models.CharField(blank=True, max_length=20, verbose_name='خط ارسال')),
                ('is_enabled', models.BooleanField(default=False, verbose_name='فعال')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='آخرین ویرایش')),
                ('workshop', models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='sms_config', to='workshop.workshop', verbose_name='کارگاه')),
            ],
            options={
                'verbose_name': 'تنظیمات پیامک کارگاه',
                'verbose_name_plural': 'تنظیمات پیامک کارگاه\u200cها',
            },
        ),
        migrations.AddField(
            model_name='workshopcustomer',
            name='segments',
            field=models.ManyToManyField(blank=True, related_name='customers', to='workshop.workshopcustomersegment', verbose_name='دسته\u200cهای مشتری'),
        ),
    ]
