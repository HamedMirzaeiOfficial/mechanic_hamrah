from django.core.management.base import BaseCommand

from tools import torob_sync
from tools.models import PartCatalog


class Command(BaseCommand):
    help = 'Sync part prices from Torob API into the local catalog'

    def add_arguments(self, parser):
        parser.add_argument('--force', action='store_true', help='Ignore cache TTL and sync all parts')
        parser.add_argument('--limit', type=int, default=None, help='Limit number of parts to sync')
        parser.add_argument('--slug', type=str, default=None, help='Sync a single part slug')

    def handle(self, *args, **options):
        if options['slug']:
            part = PartCatalog.objects.filter(slug=options['slug']).first()
            if not part:
                self.stderr.write(self.style.ERROR(f"Part not found: {options['slug']}"))
                return
            part, ok = torob_sync.sync_part_from_torob(part, force=options['force'])
            if ok:
                self.stdout.write(self.style.SUCCESS(f'Synced {part.slug} with {part.quotes.count()} offers'))
            else:
                self.stdout.write(self.style.WARNING(f'Failed {part.slug}: {part.torob_sync_error or "unknown"}'))
            return

        result = torob_sync.sync_all_parts(force=options['force'], limit=options['limit'])
        self.stdout.write(self.style.SUCCESS(
            f"Torob sync finished: {result['synced']} synced, {result['failed']} failed, {result['total']} total"
        ))
