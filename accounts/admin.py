from django.contrib import admin
from django.contrib.admin.decorators import register
from django.contrib.auth.admin import UserAdmin as AbstractUserAdmin
from .models import *
from django.contrib.auth.models import Group
from main.admin import ReadOnlyAdmin
from import_export.admin import ImportExportModelAdmin


# ----------------------------- Unregister Group ---------------------------
admin.site.unregister(Group)


# ----------------------------- User Moods History ---------------------------------------
@register(UserMoodHistory)
class UserMoodHistoryAdmin(admin.ModelAdmin):
    list_display = ("user", "mood", "start_of_day", "end_of_day", "get_created_at", "get_updated_at")
    list_filter = ("user", "mood", "start_of_day", "end_of_day", "created_at", "updated_at")
    search_fields = ("user__username", )
    autocomplete_fields = ('user', )


# ----------------------------- User Rewards History ---------------------------------------
@register(UserRewardHistory)
class UserRewardHistoryAdmin(admin.ModelAdmin):
    list_display = ("user" ,"reward" ,"code", 'is_given', 'get_created_at', 'get_updated_at')
    list_filter = ("user", "reward", "is_given", "created_at")
    search_fields = ("user__username", "code")
    autocomplete_fields = ('user', 'reward')


# ----------------------------- User Coins History ---------------------------------------
@register(UserCoinHistory)
class UserCoinHistoryAdmin(ImportExportModelAdmin, admin.ModelAdmin):
    list_display = ("user", "from_user", "coins", "message", "description", "type", "subject", "get_created_at")
    list_filter = ("user", "from_user", "type", "subject", "created_at")
    search_fields = ("user__username", )
    autocomplete_fields = ("user", "from_user")


# ----------------------------- Organization ---------------------------------------
@register(Organization)
class OrganizationAdmin(admin.ModelAdmin):
    list_display = ("title", "is_active", "get_created_at")
    list_filter = ("is_active", "created_at")
    search_fields = ("title", )


# ----------------------------- Role ---------------------------------------
@register(Role)
class RoleAdmin(admin.ModelAdmin):
    list_display = ("title","get_created_at")
    list_filter = ("created_at", )
    search_fields = ("title", )


# ----------------------------- Verify Code ---------------------------------------
@register(VerifyCode)
class VerifyCodeAdmin(admin.ModelAdmin):
    list_display = ("user", "subject" ,"code" ,"attempts" ,"status", "get_created_at")
    list_filter = ("user", "status", "subject", "created_at")
    search_fields = ("code", )
    readonly_fields = ('code', )
    autocomplete_fields = ('user', )


# ----------------------------- User ---------------------------------------
@register(User)
class UserAdmin(ImportExportModelAdmin, AbstractUserAdmin):
    list_display = ['username', 'first_name', 'last_name', 'is_super_admin', 'is_crm_admin',
                    'priority_cost', 'week_priority_target', 'role', 'phone', 'email',\
                        'valid_phone', 'valid_email', 'email_alerts', 'get_date_joined', \
                             'org', 'role', 'coins', 'teammate_gifts',\
                            'is_active', 'is_superuser', 'is_manager', 'is_main_manager', 
                            'is_content_creator', 'is_finance_manager'
                    ]

    list_filter = ['org', 'is_active', 'is_super_admin', 'is_crm_admin', 'is_superuser', 'is_manager', 'is_main_manager', 'is_finance_manager', 'valid_phone', 'valid_email']
    search_fields = ['username', 'first_name', 'last_name', 'email']
    readonly_fields = ['get_date_joined',
                       'get_last_update', 'get_last_login', 'coins']
    list_display_links = ['username']
    list_editable = ['priority_cost', 'week_priority_target', 'role']
    autocomplete_fields = ('role', 'org', )

    fieldsets = (
        ('اطلاعات ورود', {
            'fields': ('username', 'password')
        }),

        ('اطلاعات شخصی', {
            'fields': ('first_name', 'last_name', 'gender', 'birth_date', 'phone', 'email', 'avatar', 'coins', 'teammate_gifts')
        }),

        ('دسترسی‌ها', {
            'fields': (
                'is_super_admin',
                'is_crm_admin',
                'is_content_creator',
                'can_assign_tasks_to_others',
                'work_time',
                'role',
                'org',
                'priority_cost', 
                'week_priority_target', 
                'valid_phone',
                'valid_email',
                'email_alerts',
                'is_active',
                'is_staff',
                'is_superuser',
                'is_manager',
                'is_main_manager',
                'is_finance_manager',
                'is_reward_payer',
                'user_permissions',
                'has_updated_version',
                'pwa_acknowledged_version',
            )
        }),

        ('تاریخ‌های مهم', {'fields': ('get_date_joined',
                                      'get_last_update', 'get_last_login')})
    )

    add_fieldsets = (
        ('اطلاعات ورود', {
            'fields': ('username', 'password1', 'password2')
        }),

        ('اطلاعات شخصی', {
            'fields': ('first_name', 'last_name', 'gender', 'phone', 'email', 'avatar', 'coins')
        }),

        ('دسترسی‌ها', {
            'fields': (
                'is_super_admin',
                'is_crm_admin',
                'is_content_creator',
                'can_assign_tasks_to_others',
                'work_time',
                'role',
                'org',
                'priority_cost', 
                'week_priority_target', 
                'valid_phone',
                'valid_email',
                'email_alerts',
                'is_active',
                'is_staff',
                'is_superuser',
                'is_manager',
                'is_main_manager',
                'is_finance_manager',
                'user_permissions',
            )
        })
    )
