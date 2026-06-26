# PreInvoice finance reconciliation fields (superseded by 0017 — kept for migration graph)

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('finance', '0015_preinvoice_payment_completed_at'),
    ]

    operations = [
        migrations.AddField(
            model_name='historicalpreinvoice',
            name='confirmed_settled_amount',
            field=models.BigIntegerField(
                default=0,
                help_text='Rials confirmed received by finance for this pre-invoice (partial or full).',
                verbose_name='مبلغ تسویه‌شده تأییدشده (ریال)',
            ),
        ),
        migrations.AddField(
            model_name='historicalpreinvoice',
            name='finance_payment_tracked',
            field=models.BooleanField(
                default=False,
                help_text='When set, open overdue months and outstanding Rials use confirmed settled vs receivable.',
                verbose_name='ثبت پرداخت توسط مدیر مالی',
            ),
        ),
        migrations.AddField(
            model_name='preinvoice',
            name='confirmed_settled_amount',
            field=models.BigIntegerField(
                default=0,
                help_text='Rials confirmed received by finance for this pre-invoice (partial or full).',
                verbose_name='مبلغ تسویه‌شده تأییدشده (ریال)',
            ),
        ),
        migrations.AddField(
            model_name='preinvoice',
            name='finance_payment_tracked',
            field=models.BooleanField(
                default=False,
                help_text='When set, open overdue months and outstanding Rials use confirmed settled vs receivable.',
                verbose_name='ثبت پرداخت توسط مدیر مالی',
            ),
        ),
    ]
