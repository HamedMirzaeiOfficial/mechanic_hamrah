from django.core.management.base import BaseCommand, no_translations
from services.models import (
    LiaraDatabase,
    LiaraProject,
)
from django.conf import settings
from accounts.models import Organization
import requests


class Command(BaseCommand):

    @no_translations
    def handle(self, *args, **options):
        # Services integration is currently global (single API keys),
        # so we associate rows to the 'sdata' org to avoid cross-org data leakage.
        sdata_org = Organization.objects.filter(title__iexact='sdata').first()

        liara_headers = {'Authorization': f'Bearer {settings.LIARA_API_KEY}'}
        
        try:
            liara_url_projects = 'https://api.iran.liara.ir/v1/projects'
            lp_items = []
            liara_results = requests.get(url=liara_url_projects, headers=liara_headers)
            liara_data = liara_results.json()
            liara_projects = liara_data['projects']
            for project in liara_projects:
                new_ls = LiaraProject()
                new_ls.title = project['project_id']
                new_ls.type = project['type']
                new_ls.status = project['status']
                new_ls.project_created_at = project['created_at']
                new_ls.is_deployed = project['isDeployed']
                new_ls.org = sdata_org
                lp_items.append(new_ls)
                
        except Exception as e:
            print('Error Get Liara Projects', e)
        else:
            LiaraProject.objects.all().delete()
            LiaraProject.objects.bulk_create(lp_items, ignore_conflicts=True)

        try:
            liara_url_databases = 'https://api.iran.liara.ir/v1/databases'
            ld_items = []
            liara_results = requests.get(url=liara_url_databases, headers=liara_headers)
            liara_data = liara_results.json()
            liara_databases = liara_data['databases']
            for database in liara_databases:
                new_ld = LiaraDatabase()
                new_ld.title = database['hostname']
                new_ld.type = database['type']
                new_ld.status = database['status']
                new_ld.db_created_at = database['created_at']
                new_ld.db_id = database['id']
                new_ld.org = sdata_org
                ld_items.append(new_ld)
                
        except Exception as e:
            print('Error Get Liara Databases', e)
        else:
            LiaraDatabase.objects.all().delete()
            LiaraDatabase.objects.bulk_create(ld_items, ignore_conflicts=True)