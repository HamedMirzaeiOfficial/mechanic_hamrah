from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


def populate_preinvoice_org(apps, schema_editor):
    PreInvoice = apps.get_model('finance', 'PreInvoice')
    HistoricalPreInvoice = apps.get_model('finance', 'HistoricalPreInvoice')

    for invoice in PreInvoice.objects.select_related('project__created_by', 'created_by').all():
        org_id = None
        project = getattr(invoice, 'project', None)
        created_by = getattr(invoice, 'created_by', None)
        if project and getattr(project, 'created_by_id', None):
            org_id = getattr(project.created_by, 'org_id', None)
        if not org_id and created_by:
            org_id = getattr(created_by, 'org_id', None)
        if org_id:
            PreInvoice.objects.filter(pk=invoice.pk).update(org_id=org_id)

    for invoice in HistoricalPreInvoice.objects.select_related('project__created_by', 'created_by').all():
        org_id = None
        project = getattr(invoice, 'project', None)
        created_by = getattr(invoice, 'created_by', None)
        if project and getattr(project, 'created_by_id', None):
            org_id = getattr(project.created_by, 'org_id', None)
        if not org_id and created_by:
            org_id = getattr(created_by, 'org_id', None)
        if org_id:
            HistoricalPreInvoice.objects.filter(history_id=invoice.history_id).update(org_id=org_id)


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0043_user_has_access_to_sensitive_data'),
        ('finance', '0020_financialentryattachment'),
    ]

    operations = [
        migrations.AddField(
            model_name='preinvoice',
            name='org',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name='pre_invoices', to='accounts.organization', verbose_name='سازمان'),
        ),
        migrations.AddField(
            model_name='historicalpreinvoice',
            name='org',
            field=models.ForeignKey(blank=True, db_constraint=False, null=True, on_delete=django.db.models.deletion.DO_NOTHING, related_name='+', to='accounts.organization', verbose_name='سازمان'),
        ),
        migrations.RunPython(populate_preinvoice_org, migrations.RunPython.noop),
    ]
