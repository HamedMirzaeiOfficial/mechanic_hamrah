# Generated manually for FinancialEntryAttachment

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models

import sdo.validators


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('finance', '0019_financialentry_to_account_and_more'),
    ]

    operations = [
        migrations.CreateModel(
            name='FinancialEntryAttachment',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='تاریخ ایجاد')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='تاریخ ویرایش')),
                ('file', models.FileField(upload_to='finance/attachments/', validators=[sdo.validators.limit_file_size], verbose_name='فایل')),
                ('description', models.TextField(blank=True, null=True, verbose_name='توضیحات')),
                ('entry', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='attachments', to='finance.financialentry', verbose_name='ورودی مالی')),
                ('user', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='financial_entry_attachments', to=settings.AUTH_USER_MODEL, verbose_name='کاربر')),
            ],
            options={
                'verbose_name': 'پیوست ورودی مالی',
                'verbose_name_plural': 'پیوست‌های ورودی مالی',
                'ordering': ('-created_at',),
            },
        ),
    ]
