from django.db import migrations, models


def seed_ack_from_has_updated(apps, schema_editor):
    User = apps.get_model('accounts', 'User')
    Version = apps.get_model('main', 'Version')
    latest = Version.objects.order_by('-done_at', '-id').first()
    if not latest:
        return
    User.objects.filter(has_updated_version=True).update(pwa_acknowledged_version=latest.number)


def noop_reverse(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0041_user_is_finance_manager'),
        ('main', '0031_version_install_package'),
    ]

    operations = [
        migrations.AddField(
            model_name='user',
            name='pwa_acknowledged_version',
            field=models.CharField(
                blank=True,
                default='',
                help_text='با آخرین رکورد ورژن در ادمین هم‌خوان باشد تا اعلان بروزرسانی موبایل نمایش داده نشود.',
                max_length=20,
                verbose_name='نسخهٔ تأییدشدهٔ اپ',
            ),
        ),
        migrations.RunPython(seed_ack_from_has_updated, noop_reverse),
    ]
