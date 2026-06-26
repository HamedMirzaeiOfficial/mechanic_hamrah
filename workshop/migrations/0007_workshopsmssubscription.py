from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('workshop', '0006_sms_panel_customer_segments'),
    ]

    operations = [
        migrations.CreateModel(
            name='WorkshopSmsSubscription',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('plan_id', models.CharField(max_length=40, verbose_name='شناسه پلن')),
                ('status', models.CharField(
                    choices=[
                        ('pending', 'در انتظار پرداخت'),
                        ('active', 'فعال'),
                        ('expired', 'منقضی'),
                        ('cancelled', 'لغو شده'),
                    ],
                    default='pending',
                    max_length=20,
                    verbose_name='وضعیت',
                )),
                ('monthly_sms_limit', models.PositiveIntegerField(verbose_name='سقف ماهانه')),
                ('monthly_price', models.PositiveIntegerField(verbose_name='قیمت ماهانه (تومان)')),
                ('paid_until', models.DateField(blank=True, null=True, verbose_name='پرداخت تا تاریخ')),
                ('activated_at', models.DateTimeField(blank=True, null=True, verbose_name='تاریخ فعال‌سازی')),
                ('payment_note', models.CharField(blank=True, max_length=200, verbose_name='یادداشت پرداخت')),
                ('requested_at', models.DateTimeField(auto_now_add=True, verbose_name='تاریخ درخواست')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='آخرین ویرایش')),
                ('workshop', models.OneToOneField(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='sms_subscription',
                    to='workshop.workshop',
                    verbose_name='کارگاه',
                )),
            ],
            options={
                'verbose_name': 'اشتراک پیامک کارگاه',
                'verbose_name_plural': 'اشتراک‌های پیامک کارگاه‌ها',
            },
        ),
    ]
