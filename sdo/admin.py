from ast import Sub
from django.contrib import admin
from .models import Atachment, Task, Project, SubTask, Comment, UnReedComment, TelegramMessage, OKRSettings, OKRItem



@admin.register(TelegramMessage)
class TelegramMessageAdmin(admin.ModelAdmin):
    list_display = ('chat_id', 'message_summary', 'is_sent')


class AtachmentInline(admin.TabularInline):
    model = Atachment
    extra = 0


@admin.register(Atachment)
class AtachmentAdmin(admin.ModelAdmin):
    list_display = ['task', 'file', 'get_created_at']
    list_filter = ['task', 'created_at']
    autocomplete_fields = ('task', )


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ["title", "created_date", "updated_date", "deadline", \
                        "is_completed", "priority", "important", "created_by", \
                            "assigned_to", "todo_list", "completed_date"]
    
    list_filter = ["is_completed", "important", "created_by", "assigned_to", "todo_list",\
                        "deadline", "created_date", "updated_date", "completed_date"]

    search_fields = ["title", "description", "id"]
    inlines = [AtachmentInline,]


@admin.register(SubTask)
class SubTaskAdmin(admin.ModelAdmin):
    list_display = [field.name for field in SubTask._meta.get_fields()]
    
    list_filter = ["taskid", "is_done", "assigned_to", "doer", "deadline",\
                        "created_date", "updated_date", "completed_date"]
    
    search_fields = ["subtask_description", "id"]
    readonly_fields = ['deadline', 'completed_date', 'editing_times']


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ["title" , "created_by" , "cost_target", "created_date" , "updated_date"]
    list_filter = ["created_by", "created_date", "updated_date"]
    search_fields = ["title", "description"]
    list_editable = ["cost_target", "created_by"]


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ["message", "user", "task", "get_created_at"]
    list_filter = ["user", "task", "created_at"]
    search_fields = ["message"]
    ordering = ['-created_at']


@admin.register(UnReedComment)
class UnReedCommentAdmin(admin.ModelAdmin):
    list_display = ["comment", "user", "sms_sent"]
    list_filter = ["comment", "user"]


class OKRItemInline(admin.TabularInline):
    model = OKRItem
    fields = ('user', 'kpi', 'target', 'deadline', 'wf', 'progress', 'achievment')


@admin.register(OKRSettings)
class OKRSettingsAdmin(admin.ModelAdmin):
    list_display = ('title', 'start_date', 'end_date')
    list_filter = ('start_date', 'end_date')
    search_fields = ('title', )
    inlines = (OKRItemInline, )
    