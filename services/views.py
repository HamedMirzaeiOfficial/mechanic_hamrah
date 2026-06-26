from django.shortcuts import render
from accounts.mixins import AdminAccessMixin
from django.views import generic
from django.urls import reverse_lazy
from django.contrib.messages.views import SuccessMessageMixin
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import HttpResponseRedirect, HttpResponse, JsonResponse
import requests
from django.conf import settings
from .models import (
    LiaraBalanceHisory,
    KavenegarBalanceHisory,
    LiaraDatabase,
    LiaraProject,
)


class ServiceView(LoginRequiredMixin, AdminAccessMixin ,generic.TemplateView):
    template_name = 'services/services.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        user_org = getattr(self.request.user, 'org', None)

        liara_balance_qs = LiaraBalanceHisory.objects.all()
        kavenegar_balance_qs = KavenegarBalanceHisory.objects.all()
        liara_projects_qs = LiaraProject.objects.all()
        liara_databases_qs = LiaraDatabase.objects.all()

        # SECURITY: show only same-organization service rows.
        # Note: service data is populated by management commands; we associate rows to org 'sdata'.
        # Even superusers must not see cross-org service rows.
        if user_org:
            liara_balance_qs = liara_balance_qs.filter(org=user_org)
            kavenegar_balance_qs = kavenegar_balance_qs.filter(org=user_org)
            liara_projects_qs = liara_projects_qs.filter(org=user_org)
            liara_databases_qs = liara_databases_qs.filter(org=user_org)
        else:
            # If org is missing, do not leak global service data.
            liara_balance_qs = liara_balance_qs.none()
            kavenegar_balance_qs = kavenegar_balance_qs.none()
            liara_projects_qs = liara_projects_qs.none()
            liara_databases_qs = liara_databases_qs.none()

        context['liara_balance'] = liara_balance_qs.first()
        context['kavenegar_balance'] = kavenegar_balance_qs.first()
        context['liara_projects'] = liara_projects_qs
        context['liara_databases'] = liara_databases_qs

        return context