from django.core.management.base import BaseCommand, no_translations
from accounts.models import User
import time
from main.utils import send_sms



class Command(BaseCommand):

    @no_translations
    def handle(self, *args, **options):
        users = User.objects.filter(valid_phone=True)
        for user in users:
            data = {
                    "receptor": user.phone,
                    "token": user.first_name.replace(" ", "-"),
                    "template": 'sdo-happy-new-year'
            }
            send_sms(data, 'project_invite', user)

            print("message send to: ", user.phone)
        print("Done.")