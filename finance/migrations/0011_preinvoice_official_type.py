# Generated manually for official_type on PreInvoice

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('finance', '0010_alter_historicalpreinvoice_fiscal_year_and_more'),
    ]

    operations = [
        migrations.AddField(
            model_name='preinvoice',
            name='official_type',
            field=models.CharField(choices=[('official', 'رسمی'), ('unofficial', 'غیر رسمی')], default='official', max_length=20, verbose_name='نوع فاکتور'),
        ),
        migrations.AddField(
            model_name='historicalpreinvoice',
            name='official_type',
            field=models.CharField(choices=[('official', 'رسمی'), ('unofficial', 'غیر رسمی')], default='official', max_length=20, verbose_name='نوع فاکتور'),
        ),
    ]
