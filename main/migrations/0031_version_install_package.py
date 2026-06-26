from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('main', '0030_alter_smslog_subject'),
    ]

    operations = [
        migrations.AddField(
            model_name='version',
            name='install_package',
            field=models.FileField(
                blank=True,
                help_text='اختیاری: APK یا بستهٔ نصب برای لینک دانلود در اعلان موبایل',
                null=True,
                upload_to='pwa/releases/',
                verbose_name='فایل نصب',
            ),
        ),
    ]
