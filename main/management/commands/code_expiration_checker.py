from django.core.management.base import BaseCommand, no_translations
from jdatetime import timedelta as jtimedelta
from jdatetime import datetime as jdatetime
from django.db.models import Q, Count, Sum
from accounts.models import VerifyCode


class Command(BaseCommand):

    @no_translations
    def handle(self, *args, **options):
        valid_time = jdatetime.now() - jtimedelta(minutes=5)
        veify_codes = VerifyCode.objects.filter(Q(status=1) & Q(created_at__lt=valid_time))
        if veify_codes.exists():
            veify_codes.update(status=0)