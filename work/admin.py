from django.contrib import admin
from . models import * 
from simple_history.admin import SimpleHistoryAdmin
from . utils import get_changed_fields
from django.utils.html import format_html



@admin.register(TaskSettings)
class TaskSettings(admin.ModelAdmin):
    list_display = ('minus_coins_for_past_date_tasks', )



@admin.register(WorkDay)
class WorkDayAdmin(admin.ModelAdmin):
    list_display = ('get_date', 'user', 'work_time')
    list_filter = ('date', 'user', 'work_time')
    autocomplete_fields = ('user', )



@admin.register(WorkTask)
class WorkTaskAdmin(SimpleHistoryAdmin):
    list_display = ('title', 'status', 'project', 'status', 'admin_status', 'pm_status', 'created_by', 'assigned_to', 'priority', 'get_deadline_shamsi_date')
    search_fields = ('title', )
    list_filter = ('is_done', 'status', 'pm_status', 'admin_status', 'project', 'created_by', \
                   'assigned_to', 'project_manager', 'awaiting_approval_user', \
                    'deadline', 'is_auto', )
    autocomplete_fields = ('project', 'created_by', 'assigned_to', 'project_manager', 'awaiting_approval_user', 'labels')

    def has_changed(self, obj):
        if obj.prev_record:
            changed_fields = get_changed_fields(obj, obj.prev_record)
            return ", ".join(changed_fields)
        return "-"
    has_changed.short_description = 'Changed Fields'
    
    history_list_display = ["has_changed"]



@admin.register(Label)
class LabelAdmin(SimpleHistoryAdmin):
    list_display = ('title', 'is_tech', 'get_color_code', 'org')
    list_filter = ('org', 'is_tech')
    search_fields = ('title', )
    
    def get_color_code(self, obj):
        return format_html(f'<span style="color:{obj.text_color}; padding:5px; border-radius:.25rem;background-color:{obj.bg_color}">{obj.bg_color}</span>')