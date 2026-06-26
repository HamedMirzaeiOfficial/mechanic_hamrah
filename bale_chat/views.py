import json
from django.http import JsonResponse, HttpRequest
from django.shortcuts import render, redirect
from django.contrib import messages as django_messages
from django.urls import reverse
from .services import get_online_bale_users_for_org
from accounts.models import User
from django.db.models import Q
from .services import send_message
from .models import BaleUserBinding
from .services import (
    get_user,
    start_chat,
    today_tasks,
    handle_message,
    disconnect,
    maybe_handle_phone_onboarding,
)
from django.views.decorators.csrf import csrf_exempt
from django.views.generic import TemplateView, View
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from accounts.mixins import AdminAccessMixin

@csrf_exempt
def webhook(request):
    print("🔥 HIT")

    try:
        data = json.loads(request.body)
        print("DATA:", data)
    except Exception as e:
        print("JSON ERROR:", e)
        return JsonResponse({"error": "bad json"})

    message = data.get("message", data)

    bale_id = str(message.get('from', {}).get('id', ''))
    text = message.get('text') or ""

    print("USER:", bale_id, "TEXT:", text)

    user = get_user(bale_id)

    if text == "/start":
        start_chat(user)

    elif text == "/today_tasks":
        today_tasks(user)

    else:
        # onboarding: if user should send phone, do it here
        if not maybe_handle_phone_onboarding(user, text):
            handle_message(user, text)

    return JsonResponse({"status": "ok"})


class BaleBotDashboardView(AdminAccessMixin, TemplateView):
    template_name = "bale_chat/bale_bot_dashboard.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        org = getattr(self.request.user, "org", None)

        if not org:
            context.update(
                {
                    "org_users": [],
                    "selected_user": None,
                    "started_users": [],
                    "not_started_users": [],
                }
            )
            return context

        org_users = (
            User.objects.filter(is_active=True).filter(org=org)
            .exclude(phone__isnull=True)
            .exclude(phone__exact="")
            .prefetch_related("bale_bindings")
        )

        started_users = org_users.filter(bale_bindings__isnull=False)
        not_started_users = org_users.filter(bale_bindings__isnull=True)

        selected_user_id = (
            self.request.POST.get("selected_user_id")
            or self.request.GET.get("selected_user_id")
        )
        selected_user = None
        if selected_user_id:
            selected_user = org_users.filter(id=selected_user_id).first()

        context.update(
            {
                "org_users": org_users,
                "selected_user": selected_user,
                "started_users": started_users,
                "not_started_users": not_started_users,
            }
        )
        return context


class SendBroadcastView(AdminAccessMixin, View):
    def post(self, request: HttpRequest, *args, **kwargs):
        org = getattr(request.user, "org", None)
        if not org:
            return redirect(reverse("bale_chat:dashboard"))

        message = (request.POST.get("message") or "").strip()
        if not message:
            django_messages.error(request, "پیام نمی‌تواند خالی باشد.")
            return redirect(reverse("bale_chat:dashboard"))

        bindings = BaleUserBinding.objects.select_related("bale_user", "user").filter(
            user__org=org
        )
        sent = 0
        for b in bindings.iterator():
            send_message(b.bale_user.bale_id, message)
            sent += 1

        django_messages.success(request, f"پیام به {sent} کاربر ارسال شد.")
        return redirect(reverse("bale_chat:dashboard"))


class SendToUserView(AdminAccessMixin, View):
    def post(self, request: HttpRequest, *args, **kwargs):
        org = getattr(request.user, "org", None)
        if not org:
            return redirect(reverse("bale_chat:dashboard"))

        message = (request.POST.get("message") or "").strip()
        selected_user_id = request.POST.get("selected_user_id") or ""
        if not message or not selected_user_id:
            django_messages.error(request, "پیام و کاربر باید انتخاب شوند.")
            return redirect(reverse("bale_chat:dashboard"))

        selected_user = User.objects.filter(id=selected_user_id, org=org).first()
        if not selected_user:
            django_messages.error(request, "کاربر نامعتبر است.")
            return redirect(reverse("bale_chat:dashboard"))

        binding = BaleUserBinding.objects.select_related("bale_user").filter(user=selected_user).first()
        if not binding:
            django_messages.error(request, "این کاربر هنوز bale-id خود را وصل نکرده است.")
            return redirect(reverse("bale_chat:dashboard"))

        send_message(binding.bale_user.bale_id, message)
        django_messages.success(request, "پیام ارسال شد.")
        return redirect(reverse("bale_chat:dashboard"))