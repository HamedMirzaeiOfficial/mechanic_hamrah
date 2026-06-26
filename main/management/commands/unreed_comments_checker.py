from django.core.management.base import BaseCommand, no_translations
from sdo.models import UnReedComment
from accounts.models import User
from main.utils import send_sms
from datetime import datetime
import jdatetime
from django.db.models import *


class Command(BaseCommand):

    @no_translations
    def handle(self, *args, **options):
        today = jdatetime.datetime.today()
        unsent_phones = []
        if True:
            max_time = today - jdatetime.timedelta(seconds=300)
            unreed_comments = UnReedComment.objects.filter(Q(created_at__lt=max_time) & Q(sms_sent=0))
            if unreed_comments.exists():
                unreed_comments = unreed_comments.values('user__pk', 'user__phone', 'user__first_name', 'user__valid_phone')\
                    .annotate(comments_count=Count('pk'))
                for comment in unreed_comments:
                    if comment['user__valid_phone']:
                        data = {
                            "receptor": comment['user__phone'],
                            "token": comment['user__first_name'].replace(" ", "-"),
                            "token2": comment['comments_count'],
                            "template": 'sdo-unreed-comments'
                        }
                    
                    user_id = comment['user__pk']
                    the_user = User.objects.filter(pk=user_id)
                    if the_user.exists():
                        the_user = the_user.first()

                        if not send_sms(data, 'unreed_comments', the_user):
                            unsent_phones.append(comment['user__phone'])
                
                if unsent_phones:
                    unreed_comments = unreed_comments.exclude(user__phone__in=unsent_phones)
                unreed_comments.update(sms_sent=F('sms_sent')+1)