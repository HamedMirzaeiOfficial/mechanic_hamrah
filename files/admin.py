from django.contrib import admin
from . models import *


@admin.register(Folder)
class FolderAdmin(admin.ModelAdmin):
    pass



@admin.register(File)
class FileAdmin(admin.ModelAdmin):
    pass