from django.core.management.base import BaseCommand, no_translations
from accounts.models import UserMoodHistory
from django.db.models import F


class Command(BaseCommand):

    @no_translations
    def handle(self, *args, **options):
        moods_dict = {
            "happy": "5",
            "sleep": "4",
            "poker": "3",
            "sick": "2",
            "sad": "1",
            "angry": "0"
        }

        for item in UserMoodHistory.objects.all():
            try:
                item.mood = moods_dict[item.mood]
                item.save()
            except:
                pass