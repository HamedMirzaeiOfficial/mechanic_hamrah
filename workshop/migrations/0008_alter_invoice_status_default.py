from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('workshop', '0007_workshopsmssubscription'),
    ]

    operations = [
        migrations.AlterField(
            model_name='invoice',
            name='status',
            field=models.CharField(
                choices=[('paid', 'پرداخت\u200cشده'), ('pending', 'در انتظار')],
                default='paid',
                max_length=20,
            ),
        ),
    ]
