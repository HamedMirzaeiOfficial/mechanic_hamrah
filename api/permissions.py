from rest_framework.permissions import BasePermission

from accounts.models import CustomerProfile, WorkshopOwnerProfile


class IsCustomer(BasePermission):
    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        return CustomerProfile.objects.filter(user=request.user, is_verified=True).exists()


class IsWorkshopOwner(BasePermission):
    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        return WorkshopOwnerProfile.objects.filter(user=request.user, is_verified=True).exists()


class IsMhToolsUser(BasePermission):
    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        if CustomerProfile.objects.filter(user=request.user, is_verified=True).exists():
            return True
        return WorkshopOwnerProfile.objects.filter(user=request.user, is_verified=True).exists()
