from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import redirect
from accounts.models import WorkshopOwnerProfile, CustomerProfile


class WorkshopOwnerRequiredMixin(LoginRequiredMixin):
    login_url = '/auth/workshop/login/'

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        if not WorkshopOwnerProfile.objects.filter(user=request.user, is_verified=True).exists():
            return redirect('mh_auth:workshop-register')
        return super().dispatch(request, *args, **kwargs)


class CustomerRequiredMixin(LoginRequiredMixin):
    login_url = '/auth/customer/login/'

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        if not CustomerProfile.objects.filter(user=request.user, is_verified=True).exists():
            return redirect('mh_auth:customer-register')
        return super().dispatch(request, *args, **kwargs)


class MhToolsUserMixin(LoginRequiredMixin):
    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        is_customer = CustomerProfile.objects.filter(user=request.user, is_verified=True).exists()
        is_workshop = WorkshopOwnerProfile.objects.filter(user=request.user, is_verified=True).exists()
        if not is_customer and not is_workshop:
            return redirect('mh_auth:customer-login')
        return super().dispatch(request, *args, **kwargs)
