from django.core.management.base import BaseCommand, no_translations
from sdo.models import Project
import pandas as pd
import os, csv, io
from config import settings
from django.templatetags.static import static
from django.db.models import Q

class Command(BaseCommand):

    @no_translations
    def handle(self, *args, **options):
        file_path = os.path.join(settings.STATIC_ROOT, 'sdo_project.xlsx')
        with open(file_path, 'rb') as file:
            dbframe = pd.read_excel(file)
            dbframe.fillna('', inplace=True)    
            projects_list = [] 
            for column in dbframe.itertuples():
                project = Project.objects.filter(Q(pk=column.id))
                if project.exists():
                    project = project.first()
                    project.title = column.title
                    project.save()
                    print(column.id, "added.")

                else:
                    print(f"project with id {column.id} not found")
            Project.objects.bulk_update(projects_list, ['title'])