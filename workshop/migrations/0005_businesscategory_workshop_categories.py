from django.db import migrations, models


DEFAULT_CATEGORIES = [
    ('mechanic', 'مکانیک عمومی', 'fa-wrench', 10),
    ('oil', 'تعویض روغن', 'fa-oil-can', 20),
    ('bodywork', 'جلوبندی و صافکاری', 'fa-car-burst', 30),
    ('engine', 'تعمیر موتور', 'fa-gears', 35),
    ('electric', 'برق و دیاگ', 'fa-bolt', 40),
    ('gearbox', 'گیربکس', 'fa-gear', 45),
    ('tire', 'لاستیک و آپاراتی', 'fa-circle-dot', 50),
    ('ac', 'کولر و بخاری', 'fa-snowflake', 55),
    ('exhaust', 'اگزوز', 'fa-smog', 60),
    ('parts', 'لوازم یدکی', 'fa-box', 70),
]


def seed_categories_and_link_workshops(apps, schema_editor):
    BusinessCategory = apps.get_model('workshop', 'BusinessCategory')
    Workshop = apps.get_model('workshop', 'Workshop')

    slug_map = {}
    for slug, title, icon, ordering in DEFAULT_CATEGORIES:
        cat, _ = BusinessCategory.objects.get_or_create(
            slug=slug,
            defaults={'title': title, 'icon': icon, 'ordering': ordering, 'is_active': True},
        )
        slug_map[slug] = cat

    legacy_map = {
        'oil': ['oil'],
        'mechanic': ['mechanic'],
        'both': ['oil', 'mechanic'],
    }
    for workshop in Workshop.objects.all():
        slugs = legacy_map.get(workshop.service_type, ['mechanic'])
        for slug in slugs:
            if slug in slug_map:
                workshop.categories.add(slug_map[slug])


class Migration(migrations.Migration):

    dependencies = [
        ('workshop', '0004_appointment_sms_reminder_fields'),
    ]

    operations = [
        migrations.CreateModel(
            name='BusinessCategory',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('slug', models.SlugField(max_length=40, unique=True, verbose_name='شناسه')),
                ('title', models.CharField(max_length=80, verbose_name='عنوان')),
                ('icon', models.CharField(blank=True, default='fa-store', max_length=40, verbose_name='آیکون')),
                ('ordering', models.PositiveSmallIntegerField(default=0, verbose_name='ترتیب')),
                ('is_active', models.BooleanField(default=True, verbose_name='فعال')),
            ],
            options={
                'verbose_name': 'دسته کسب\u200cوکار',
                'verbose_name_plural': 'دسته\u200cهای کسب\u200cوکار',
                'ordering': ('ordering', 'title'),
            },
        ),
        migrations.AddField(
            model_name='workshop',
            name='categories',
            field=models.ManyToManyField(
                blank=True,
                related_name='workshops',
                to='workshop.businesscategory',
                verbose_name='دسته\u200cهای کسب\u200cوکار',
            ),
        ),
        migrations.RunPython(seed_categories_and_link_workshops, migrations.RunPython.noop),
    ]
