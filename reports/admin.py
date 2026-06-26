from django.contrib import admin
from .models import DailyWorkReport, DailyWorkReportItem


class DailyWorkReportItemInline(admin.TabularInline):
    model = DailyWorkReportItem
    extra = 0
    fields = ("project", "title", "description", "time_spent")
    autocomplete_fields = ("project",)


@admin.register(DailyWorkReport)
class DailyWorkReportAdmin(admin.ModelAdmin):
    list_display = ("user", "get_report_date")
    list_filter = ("report_date", "user")
    search_fields = ("user__username",)
    date_hierarchy = "report_date"
    inlines = [DailyWorkReportItemInline]
    ordering = ("-report_date",)

    def get_report_date(self, obj):
        return obj.get_report_date()
    get_report_date.short_description = "تاریخ گزارش"


@admin.register(DailyWorkReportItem)
class DailyWorkReportItemAdmin(admin.ModelAdmin):
    list_display = ("report", "project", "time_spent")
    list_filter = ("project", "report__report_date")
    search_fields = ("project__title", "description")
    ordering = ("-report__report_date",)
