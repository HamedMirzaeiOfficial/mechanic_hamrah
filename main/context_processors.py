from django.conf import settings

from .models import SiteSetting, Version
from accounts.models import User
from django.db.models import Q, Count, F, Sum
from chat.models import Message, ChatRoom


def site_settings(request):
    context = {}
    context["site_settings"] = SiteSetting.objects.last()
    context["WORKSHOP_MONTHLY_SMS_QUOTA"] = getattr(settings, 'WORKSHOP_MONTHLY_SMS_QUOTA', 30)
    return context

def others(request):
    context = {}
    latest = Version.objects.first()
    context['last_version'] = latest.number if latest else '1.0.0'
    context['pwa_latest_version_obj'] = latest
    context['pwa_needs_update_prompt'] = False
    if request.user.is_authenticated and latest:
        ack = (getattr(request.user, 'pwa_acknowledged_version', None) or '').strip()
        context['pwa_needs_update_prompt'] = ack != latest.number


    user = request.user
    user_org = getattr(user, 'org', None)
    if user.is_authenticated and user_org:
        context["my_teammates"] = User.objects.filter(is_active=True, org=user_org).order_by('last_name')
    return context
