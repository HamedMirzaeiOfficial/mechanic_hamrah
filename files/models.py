from typing import Iterable
from django.db import models
from work.models import TimeGeneral
from jalali_date import datetime2jalali, date2jalali
from work.utils import get_shamsi_date
from datetime import *
import uuid
from django.utils.text import slugify
from accounts.models import User
from sdo.models import Project
import humanize
import os


class Folder(TimeGeneral):
    is_private = models.BooleanField(default=True, verbose_name='خصوصی است')
    title = models.CharField(max_length=128, verbose_name='نام پوشه')
    slug = models.SlugField(null=True, blank=True, verbose_name='پیوند یکتا')
    created_by = models.ForeignKey(User, null=True, on_delete=models.SET_NULL, verbose_name='ایجاد توسط')
    project = models.ForeignKey(Project, on_delete=models.PROTECT, null=True, blank=True, verbose_name='پروژه')


    def save(self, *args, **kwargs) -> None:
        if not self.slug:
            new_uuid = uuid.uuid4()
            while Folder.objects.filter(slug=new_uuid):
                new_uuid = uuid.uuid4()
            self.slug = slugify(new_uuid, allow_unicode=True)

        super().save( *args, **kwargs)



class File(TimeGeneral):
    folder = models.ForeignKey(Folder, on_delete=models.CASCADE, verbose_name='پوشه', null=True)
    name = models.CharField(max_length=128, null=True, blank=True, verbose_name='نام فایل')
    file = models.FileField()
    size = models.PositiveBigIntegerField(default=0)
    natural_size = models.CharField(max_length=60, null=True, blank=True)
    slug = models.SlugField(null=True, blank=True, verbose_name='پیوند یکتا')
    created_by = models.ForeignKey(User, null=True, on_delete=models.SET_NULL, verbose_name='ایجاد توسط')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.__pre_file = self.file

    def save(self, *args, **kwargs) -> None:
        # self.size = self.file.size
        # self.natural_size = humanize.naturalsize(self.size)
    
        if not self.name:
            self.name = self.file.name
        if not self.slug:
            new_uuid = uuid.uuid4()
            while File.objects.filter(slug=new_uuid):
                new_uuid = uuid.uuid4()
            self.slug = slugify(new_uuid, allow_unicode=True)

        super().save( *args, **kwargs)
        if self.__pre_file != self.file:
            self.__pre_file.delete(save=False)
            print(self.__pre_file)




