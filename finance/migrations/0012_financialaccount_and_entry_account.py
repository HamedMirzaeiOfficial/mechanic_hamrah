# Generated manually: FinancialAccount and FinancialEntry.account

from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('accounts', '0039_user_can_assign_tasks_to_others_and_more'),
        ('finance', '0011_preinvoice_official_type'),
    ]

    operations = [
        migrations.CreateModel(
            name='FinancialAccount',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='تاریخ ایجاد')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='تاریخ ویرایش')),
                ('title', models.CharField(max_length=255, verbose_name='عنوان حساب')),
                ('account_type', models.CharField(
                    choices=[('company_bank', 'حساب بانکی شرکت'), ('petty_cash', 'تنخواه گردان')],
                    default='company_bank', max_length=20, verbose_name='نوع حساب'
                )),
                ('account_number', models.CharField(blank=True, max_length=100, null=True, verbose_name='شماره حساب')),
                ('description', models.TextField(blank=True, null=True, verbose_name='توضیحات')),
                ('is_active', models.BooleanField(default=True, verbose_name='فعال')),
                ('holder_user', models.ForeignKey(
                    blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL,
                    related_name='financial_accounts_held', to=settings.AUTH_USER_MODEL, verbose_name='تنخواه‌گردان / صاحب حساب'
                )),
                ('org', models.ForeignKey(
                    null=True, on_delete=django.db.models.deletion.CASCADE, to='accounts.organization', verbose_name='سازمان'
                )),
            ],
            options={
                'verbose_name': 'حساب بانکی / تنخواه گردان',
                'verbose_name_plural': 'حساب‌ها و تنخواه گردان‌ها',
                'ordering': ('account_type', 'title'),
            },
        ),
        migrations.AddField(
            model_name='financialentry',
            name='account',
            field=models.ForeignKey(
                blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL,
                related_name='financial_entries', to='finance.financialaccount', verbose_name='حساب'
            ),
        ),
        migrations.AddField(
            model_name='historicalfinancialentry',
            name='account',
            field=models.ForeignKey(
                blank=True, db_constraint=False, null=True,
                on_delete=django.db.models.deletion.DO_NOTHING, related_name='+',
                to='finance.financialaccount', verbose_name='حساب'
            ),
        ),
    ]
