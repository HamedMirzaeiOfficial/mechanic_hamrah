# Generated manually for parts search feature

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('tools', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='PartCatalog',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=200, verbose_name='نام قطعه')),
                ('slug', models.SlugField(max_length=220, unique=True, verbose_name='اسلاگ')),
                ('keywords', models.TextField(blank=True, verbose_name='کلیدواژه جستجو')),
                ('category', models.CharField(
                    choices=[
                        ('oil', 'روغن و فیلتر روغن'),
                        ('brake', 'ترمز'),
                        ('filter', 'فیلتر'),
                        ('spark', 'شمع و وایر'),
                        ('belt', 'تسمه'),
                        ('battery', 'باتری'),
                        ('fluid', 'مایعات'),
                        ('other', 'سایر'),
                    ],
                    default='other',
                    max_length=20,
                    verbose_name='دسته',
                )),
                ('vehicle_models', models.CharField(blank=True, max_length=300, verbose_name='خودروهای سازگار')),
                ('labor_price_min', models.PositiveIntegerField(default=0, verbose_name='حداقل دستمزد نصب')),
                ('labor_price_max', models.PositiveIntegerField(default=0, verbose_name='حداکثر دستمزد نصب')),
                ('is_popular', models.BooleanField(default=False, verbose_name='پرجستجو')),
                ('is_active', models.BooleanField(default=True, verbose_name='فعال')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
            options={
                'verbose_name': 'قطعه کاتالوگ',
                'verbose_name_plural': 'کاتالوگ قطعات',
                'ordering': ['name'],
            },
        ),
        migrations.CreateModel(
            name='PartStoreQuote',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('store_key', models.CharField(
                    choices=[
                        ('torob', 'ترب'),
                        ('digikala', 'دیجی‌کالا'),
                        ('snappshop', 'اسنپ‌مارکت'),
                        ('basalam', 'باسلام'),
                    ],
                    max_length=20,
                    verbose_name='فروشگاه',
                )),
                ('product_title', models.CharField(blank=True, max_length=300, verbose_name='عنوان محصول')),
                ('price', models.PositiveIntegerField(verbose_name='قیمت (تومان)')),
                ('product_url', models.URLField(verbose_name='لینک محصول')),
                ('is_active', models.BooleanField(default=True, verbose_name='فعال')),
                ('last_synced_at', models.DateTimeField(auto_now=True, verbose_name='آخرین به‌روزرسانی')),
                ('part', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='quotes',
                    to='tools.partcatalog',
                    verbose_name='قطعه',
                )),
            ],
            options={
                'verbose_name': 'قیمت فروشگاه',
                'verbose_name_plural': 'قیمت‌های فروشگاه',
                'ordering': ['price'],
            },
        ),
        migrations.AddConstraint(
            model_name='partstorequote',
            constraint=models.UniqueConstraint(
                fields=('part', 'store_key'),
                name='tools_part_store_quote_unique',
            ),
        ),
    ]
