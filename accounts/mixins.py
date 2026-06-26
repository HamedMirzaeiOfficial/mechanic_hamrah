from django.contrib.auth.mixins import AccessMixin
from django.shortcuts import redirect, render


# Only superusers, managers
class AdminAccessMixin(AccessMixin):
    def dispatch(self, request, *args, **kwargs):
        user = request.user
        if not (user.is_manager or user.is_main_manager or user.is_superuser):
            return render(request, 'error_pages/page_403.html',status=403)
        return super().dispatch(request, *args, **kwargs)


# Only superusers, crm admins
class CrmAccessMixin(AccessMixin):
    def dispatch(self, request, *args, **kwargs):
        user = request.user
        if not (user.is_manager or user.is_main_manager or user.is_crm_admin):
            return render(request, 'error_pages/page_403.html',status=403)
        return super().dispatch(request, *args, **kwargs)



# Only superusers, managers and users who are members of the organization that has access to the report.
class DashboardAccessMixin(AccessMixin):
    def dispatch(self, request, *args, **kwargs):
        user = request.user
        if not (user.is_manager or user.is_main_manager):
            if user.is_active:
                if request.path not in user.dashboards.values_list('path', flat=True):
                        return render(request, 'error_pages/page_403.html',status=403)
            else:
                return render(request, 'error_pages/page_403.html',status=403)
        return super().dispatch(request, *args, **kwargs)


class UserVerificationMixin(AccessMixin):
    def dispatch(self, request, *args, **kwargs):
        user = request.user
        if not (user.is_manager or user.is_main_manager) and not user.verified_email:
            return redirect('accounts:verification')

        return super().dispatch(request, *args, **kwargs)



class ContentCreatorAccessMixin(AccessMixin):
    def dispatch(self, request, *args, **kwargs):
        user = request.user
        if not (user.is_manager or user.is_main_manager or user.is_superuser or user.is_content_creator):
            return render(request, 'error_pages/page_403.html',status=403)

        return super().dispatch(request, *args, **kwargs)

          

class SensitiveDataAccessMixin(AccessMixin):
    def dispatch(self, request, *args, **kwargs):
        user = request.user
        if not user.has_access_to_sensitive_data:
            return render(request, 'error_pages/page_403.html',status=403)
        return super().dispatch(request, *args, **kwargs)