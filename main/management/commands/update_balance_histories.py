from django.core.management.base import BaseCommand, no_translations
from django.conf import settings
import requests
from services.models import (
    LiaraBalanceHisory,
    KavenegarBalanceHisory,
)
from accounts.models import Organization

class Command(BaseCommand):

    @no_translations
    def handle(self, *args, **options):
        # Services integration is currently global (single API keys),
        # so we associate rows to the 'sdata' org to avoid cross-org data leakage.
        sdata_org = Organization.objects.filter(title__iexact='sdata').first()

        liara_url_me = 'https://api.iran.liara.ir/v1/me'
        liara_headers = {'Authorization': f'Bearer {settings.LIARA_API_KEY}'}
        try:
            liara_results = requests.get(url=liara_url_me, headers=liara_headers)
            liara_data = liara_results.json()
            liara_user = liara_data['user']
            liara_balance = int(round(liara_user['balance'], -3)) - 1000
        except Exception as e:
            print('Error Get Liara Balance', e)
        else:
            LiaraBalanceHisory.objects.all().delete()
            LiaraBalanceHisory.objects.create(balance=liara_balance, org=sdata_org)
        
        try:
            kavenegar_url = f'https://api.kavenegar.com/v1/{settings.KAVENEGAR_API_KEY}/account/info.json'
            kavenegar_results = requests.get(url=kavenegar_url)
            kavenegar_data = kavenegar_results.json()['entries']
            kavenegar_balance = int(round(kavenegar_data['remaincredit'] / 10, -3)) - 1000
        except Exception as e:
            print('Error Get Kavenegar Balance', e)
        else:
            KavenegarBalanceHisory.objects.all().delete()
            KavenegarBalanceHisory.objects.create(balance=kavenegar_balance, org=sdata_org)