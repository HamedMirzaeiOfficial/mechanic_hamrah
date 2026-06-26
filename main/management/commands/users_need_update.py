from django.core.management.base import BaseCommand, no_translations
from accounts.models import User


class Command(BaseCommand):

    @no_translations
    def handle(self, *args, **options):
        print('Starting ...')
        User.objects.update(has_updated_version=False, pwa_acknowledged_version='')
        print('Done')