# Generated manually for Torob live pricing integration

from django.db import migrations, models


def _populate_quote_store_names(apps):
    PartStoreQuote = apps.get_model('tools', 'PartStoreQuote')
    labels = {
        'torob': 'ترب',
        'digikala': 'دیجی‌کالا',
        'snappshop': 'اسنپ‌مارکت',
        'basalam': 'باسلام',
    }
    for quote in PartStoreQuote.objects.all():
        quote.store_name = labels.get(quote.store_key, quote.store_key)
        quote.source = 'manual'
        quote.save(update_fields=['store_name', 'source'])


class Migration(migrations.Migration):

    dependencies = [
        ('tools', '0002_partcatalog_partstorequote'),
    ]

    operations = [
        migrations.AddField(
            model_name='partcatalog',
            name='last_torob_sync_at',
            field=models.DateTimeField(blank=True, null=True, verbose_name='آخرین همگام‌سازی ترب'),
        ),
        migrations.AddField(
            model_name='partcatalog',
            name='torob_prk',
            field=models.CharField(blank=True, max_length=80, verbose_name='کلید محصول ترب'),
        ),
        migrations.AddField(
            model_name='partcatalog',
            name='torob_product_name',
            field=models.CharField(blank=True, max_length=300, verbose_name='نام محصول در ترب'),
        ),
        migrations.AddField(
            model_name='partcatalog',
            name='torob_product_url',
            field=models.URLField(blank=True, verbose_name='لینک محصول در ترب'),
        ),
        migrations.AddField(
            model_name='partcatalog',
            name='torob_search_id',
            field=models.CharField(blank=True, max_length=32, verbose_name='شناسه جستجوی ترب'),
        ),
        migrations.AddField(
            model_name='partcatalog',
            name='torob_search_query',
            field=models.CharField(blank=True, max_length=250, verbose_name='عبارت جستجوی ترب'),
        ),
        migrations.AddField(
            model_name='partcatalog',
            name='torob_sync_error',
            field=models.CharField(blank=True, max_length=500, verbose_name='خطای آخرین همگام‌سازی'),
        ),
        migrations.AddField(
            model_name='partstorequote',
            name='source',
            field=models.CharField(
                choices=[('manual', 'دستی'), ('torob', 'ترب')],
                default='manual',
                max_length=10,
                verbose_name='منبع',
            ),
        ),
        migrations.AddField(
            model_name='partstorequote',
            name='store_name',
            field=models.CharField(default='ترب', max_length=120, verbose_name='نام فروشگاه'),
        ),
        migrations.RunPython(
            code=lambda apps, schema_editor: _populate_quote_store_names(apps),
            reverse_code=migrations.RunPython.noop,
        ),
        migrations.AlterField(
            model_name='partstorequote',
            name='store_name',
            field=models.CharField(max_length=120, verbose_name='نام فروشگاه'),
        ),
        migrations.AlterField(
            model_name='partstorequote',
            name='store_key',
            field=models.CharField(max_length=80, verbose_name='شناسه فروشگاه'),
        ),
    ]
