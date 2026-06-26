from django.core.management.base import BaseCommand

from workshop.services import process_due_reminders


class Command(BaseCommand):
    help = 'Send SMS reminders for due service reminders and vehicle service plans'

    def handle(self, *args, **options):
        sent = process_due_reminders()
        self.stdout.write(self.style.SUCCESS(f'Sent {sent} reminder SMS messages'))
