from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('finance', '0016_preinvoice_finance_tracking'),
    ]

    operations = [
        migrations.RemoveField(
            model_name='preinvoice',
            name='finance_payment_tracked',
        ),
        migrations.RemoveField(
            model_name='preinvoice',
            name='confirmed_settled_amount',
        ),
        migrations.RemoveField(
            model_name='historicalpreinvoice',
            name='finance_payment_tracked',
        ),
        migrations.RemoveField(
            model_name='historicalpreinvoice',
            name='confirmed_settled_amount',
        ),
    ]
