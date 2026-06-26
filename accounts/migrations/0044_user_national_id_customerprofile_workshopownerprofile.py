# Generated manually for national_id, CustomerProfile, WorkshopOwnerProfile

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0043_user_has_access_to_sensitive_data'),
    ]

    operations = [
        migrations.AddField(
            model_name='user',
            name='national_id',
            field=models.CharField(
                blank=True,
                help_text='کد ملی ۱۰ رقمی',
                max_length=10,
                null=True,
                unique=True,
                verbose_name='کد ملی',
            ),
        ),
        migrations.CreateModel(
            name='CustomerProfile',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('phone', models.CharField(max_length=11, unique=True, verbose_name='تلفن همراه')),
                ('national_id', models.CharField(help_text='کد ملی ۱۰ رقمی', max_length=10, unique=True, verbose_name='کد ملی')),
                ('is_verified', models.BooleanField(default=False, verbose_name='تأیید شده')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='تاریخ ایجاد')),
                ('user', models.OneToOneField(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='customer_profile',
                    to=settings.AUTH_USER_MODEL,
                    verbose_name='کاربر',
                )),
            ],
            options={
                'verbose_name': 'پروفایل مشتری',
                'verbose_name_plural': 'پروفایل‌های مشتریان',
            },
        ),
        migrations.CreateModel(
            name='WorkshopOwnerProfile',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('phone', models.CharField(max_length=11, unique=True, verbose_name='تلفن همراه')),
                ('national_id', models.CharField(help_text='کد ملی ۱۰ رقمی', max_length=10, unique=True, verbose_name='کد ملی')),
                ('is_verified', models.BooleanField(default=False, verbose_name='تأیید شده')),
                ('is_workshop_owner', models.BooleanField(default=True, verbose_name='صاحب کسب‌وکار')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='تاریخ ایجاد')),
                ('user', models.OneToOneField(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='workshop_owner_profile',
                    to=settings.AUTH_USER_MODEL,
                    verbose_name='کاربر',
                )),
            ],
            options={
                'verbose_name': 'پروفایل صاحب کسب‌وکار',
                'verbose_name_plural': 'پروفایل‌های صاحبان کسب‌وکار',
            },
        ),
    ]
