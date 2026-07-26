from django.db import migrations


def _backfill_torob_queries(apps, schema_editor):
    from tools.part_catalog_data import DEFAULT_PART_CATALOG

    PartCatalog = apps.get_model('tools', 'PartCatalog')
    PartStoreQuote = apps.get_model('tools', 'PartStoreQuote')

    PartStoreQuote.objects.filter(source='manual').delete()

    slug_to_query = {
        row['slug']: row.get('torob_search_query') or row['name']
        for row in DEFAULT_PART_CATALOG
    }
    for part in PartCatalog.objects.all():
        query = slug_to_query.get(part.slug) or part.name
        if part.torob_search_query != query:
            part.torob_search_query = query
            part.save(update_fields=['torob_search_query', 'updated_at'])


class Migration(migrations.Migration):

    dependencies = [
        ('tools', '0003_torob_live_pricing'),
    ]

    operations = [
        migrations.RunPython(_backfill_torob_queries, migrations.RunPython.noop),
    ]
