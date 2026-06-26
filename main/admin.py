from django.contrib import admin
from .models import *


admin.site.register(SiteSetting)


class ReadOnlyAdmin(admin.ModelAdmin):
    readonly_fields = []
    def get_readonly_fields(self, request, obj=None):
        return list(self.readonly_fields) + \
               [field.name for field in obj._meta.fields] + \
               [field.name for field in obj._meta.many_to_many]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(SmsLog)
class SmsLogAdmin(admin.ModelAdmin):
    list_display = ('user', 'subject', 'is_sent', 'status_code', 'get_created_at')
    list_filter = ('user', 'subject', 'is_sent', 'status_code', 'created_at')
    ordering = ('-created_at', )
    readonly_fields = ('status_code_str', )
    autocomplete_fields = ('user', )



@admin.register(Reward)
class RewardAdmin(admin.ModelAdmin):
    list_display = ('get_image', 'title', 'stock', 'max_coins', 'order', 'published', 'get_created_at')
    list_filter = ('max_coins', 'published', 'created_at')
    search_fields = ('title', 'max_coins')
    list_editable = ('stock', 'max_coins', 'order', 'published')


@admin.register(Version)
class VersionAdmin(admin.ModelAdmin):
    list_display = ('number', 'done_at', 'install_package', 'get_created_at', 'get_updated_at')
    list_filter = ('done_at', 'created_at', 'updated_at')