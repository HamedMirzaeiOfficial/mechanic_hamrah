# Generated manually: add monthly insurance to user salary history

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('finance', '0012_financialaccount_and_entry_account'),
    ]

    operations = [
        migrations.AddField(
            model_name='usersalaryhistory',
            name='monthly_insurance',
            field=models.PositiveIntegerField(default=0, help_text='مبلغ بیمه ماهانه به ریال', verbose_name='مبلغ بیمه ماهانه (ریال)'),
        ),
    ]
