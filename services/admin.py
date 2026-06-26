from django.contrib import admin
from .models import (
    LiaraBalanceHisory,
    KavenegarBalanceHisory,
    LiaraDatabase,
    LiaraProject,
)

@admin.register(LiaraBalanceHisory)
class LiaraBalanceHisoryAdmin(admin.ModelAdmin):
    list_display = ('balance', 'get_created_at')
    list_filter = ('created_at', )
    readonly_fields = ('balance', )


@admin.register(KavenegarBalanceHisory)
class KavenegarBalanceHisoryAdmin(admin.ModelAdmin):
    list_display = ('balance', 'get_created_at')
    list_filter = ('created_at', )
    readonly_fields = ('balance', )


@admin.register(LiaraProject)
class LiaraProjectAdmin(admin.ModelAdmin):
    list_display = ('title', 'status', 'type', 'project_created_at', 'get_updated_at','is_deployed',)
    list_filter = ('status', 'type', 'is_deployed', 'project_created_at', 'updated_at')
    readonly_fields = ('title', 'status', 'project_created_at', 'type', 'is_deployed',)


@admin.register(LiaraDatabase)
class LiaraDatabaseAdmin(admin.ModelAdmin):
    list_display = ('title', 'status', 'type', 'db_created_at', 'get_updated_at')
    list_filter = ('status', 'type', 'db_created_at', 'updated_at')
    readonly_fields = ('title', 'status', 'db_created_at', 'type', 'db_id')
