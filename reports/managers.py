from django.db import models


class ReportsManager(models.Manager):
    def get_queryset(self):
        return super(ReportsManager, self).get_queryset().using('reports_db')