# Generated manually for PreInvoice.payment_completed_at

import django_jalali.db.models
from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('finance', '0014_alter_historicalpreinvoice_fiscal_year_and_more'),
    ]

    operations = [
        migrations.AddField(
            model_name='historicalpreinvoice',
            name='payment_completed_at',
            field=django_jalali.db.models.jDateField(
                blank=True,
                help_text='When payment is marked paid; used for payment delay (months) vs invoice date.',
                null=True,
                verbose_name='تاریخ تکمیل پرداخت',
            ),
        ),
        migrations.AddField(
            model_name='preinvoice',
            name='payment_completed_at',
            field=django_jalali.db.models.jDateField(
                blank=True,
                help_text='When payment is marked paid; used for payment delay (months) vs invoice date.',
                null=True,
                verbose_name='تاریخ تکمیل پرداخت',
            ),
        ),
    ]
