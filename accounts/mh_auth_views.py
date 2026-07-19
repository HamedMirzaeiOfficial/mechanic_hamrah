from django.http import HttpResponseForbidden, JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views import View
from django.views.generic import FormView

from .forms import MHPasswordLoginForm, MHPhoneForm, MHRegisterForm, MHWorkshopRegisterForm
from .mh_auth_services import (
    login_with_password,
    request_otp_login,
    request_otp_register,
    resend_otp,
    resolve_user_from_session_token,
    verify_otp_and_login,
)
from accounts.mh_invite import (
    MH_INVITE_REF_SESSION,
    capture_mh_invite_params,
    consume_mh_invite_after_login,
    default_customer_success_url,
)


def _log_register_ref(request, user):
    from workshop.services import log_funnel_event, parse_workshop_invite_ref
    from workshop.models import Workshop

    ref = request.session.get(MH_INVITE_REF_SESSION)
    workshop_id = parse_workshop_invite_ref(ref) if ref else None
    workshop = Workshop.objects.filter(pk=workshop_id).first() if workshop_id else None
    if ref:
        log_funnel_event(
            'register_with_ref',
            workshop=workshop,
            user=user,
            metadata={'ref': ref},
        )


class MHRegisterOrLoginView(FormView):
    flow_type = 'customer'
    is_register = True

    def dispatch(self, request, *args, **kwargs):
        capture_mh_invite_params(request)
        if request.user.is_authenticated:
            from accounts.mh_app import get_mh_app_home_url, is_mh_app_user
            if is_mh_app_user(request.user):
                if self.flow_type == 'customer':
                    invite_redirect = consume_mh_invite_after_login(
                        request, request.user, 'customer',
                    )
                    if invite_redirect:
                        return redirect(invite_redirect)
                return redirect(get_mh_app_home_url(request.user))
        return super().dispatch(request, *args, **kwargs)

    def get_template_names(self):
        if self.is_register:
            return ['accounts/register.html']
        return ['accounts/mh_login.html']

    def get_form_class(self):
        if self.is_register:
            if self.flow_type == 'workshop':
                return MHWorkshopRegisterForm
            return MHRegisterForm
        if self.request.method == 'POST' and self.request.POST.get('login_method') == 'password':
            return MHPasswordLoginForm
        return MHPhoneForm

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['user_type'] = self.flow_type
        context['login_method'] = self.request.POST.get('login_method') or self.request.GET.get('login_method') or 'password'
        if 'error' in kwargs:
            context['error'] = kwargs['error']
        return context

    def form_valid(self, form):
        if not self.is_register and self.request.POST.get('login_method') == 'password':
            result = login_with_password(
                self.request,
                self.flow_type,
                form.cleaned_data.get('username', ''),
                form.cleaned_data.get('password', ''),
            )
            if not result.get('success'):
                return self.render_to_response(
                    self.get_context_data(form=form, error=result.get('error', 'خطا در ورود.'))
                )
            if self.flow_type == 'workshop':
                return redirect('/workshop/')
            _log_register_ref(self.request, result.get('user'))
            invite_redirect = consume_mh_invite_after_login(
                self.request, result.get('user'), 'customer',
            )
            return redirect(invite_redirect or default_customer_success_url())

        if self.is_register:
            result = request_otp_register(self.flow_type, self.request.POST)
        else:
            result = request_otp_login(self.flow_type, self.request.POST)

        if not result.get('success'):
            return self.render_to_response(
                self.get_context_data(form=form, error=result.get('error', 'خطا در ارسال کد.'))
            )

        verify_url = reverse(f'mh_auth:{self.flow_type}-verify')
        return redirect(f'{verify_url}?session_token={result["session_token"]}')


class CustomerRegisterView(MHRegisterOrLoginView):
    flow_type = 'customer'
    is_register = True


class WorkshopRegisterView(MHRegisterOrLoginView):
    flow_type = 'workshop'
    is_register = True


class CustomerLoginView(MHRegisterOrLoginView):
    flow_type = 'customer'
    is_register = False


class WorkshopLoginView(MHRegisterOrLoginView):
    flow_type = 'workshop'
    is_register = False


class VerifyOTPView(View):
    template_name = 'accounts/verify.html'
    flow_type = 'customer'

    def dispatch(self, request, *args, **kwargs):
        if self.flow_type not in ('customer', 'workshop'):
            return HttpResponseForbidden('جریان نامعتبر است.')
        return super().dispatch(request, *args, **kwargs)

    def get_success_url(self):
        if self.flow_type == 'workshop':
            return '/workshop/'
        return default_customer_success_url()

    def get_register_url_name(self):
        if self.flow_type == 'workshop':
            return 'mh_auth:workshop-register'
        return 'mh_auth:customer-register'

    def get_session_token(self):
        return self.request.GET.get('session_token', '') or self.request.POST.get('session_token', '')

    def build_context(self, **extra):
        token = self.get_session_token()
        user, _ = resolve_user_from_session_token(token)
        return {
            'user_type': self.flow_type,
            'phone': (user.phone or '') if user else '',
            'session_token': token,
            **extra,
        }

    def get(self, request, *args, **kwargs):
        capture_mh_invite_params(request)
        if not self.get_session_token():
            return redirect(self.get_register_url_name())
        return render(request, self.template_name, self.build_context())

    def post(self, request, *args, **kwargs):
        capture_mh_invite_params(request)
        token = self.get_session_token()
        result = verify_otp_and_login(
            request,
            self.flow_type,
            token,
            request.POST.get('otp', '').strip(),
        )
        if result.get('success'):
            if self.flow_type == 'customer':
                _log_register_ref(request, result.get('user'))
            invite_redirect = consume_mh_invite_after_login(
                request, result.get('user'), self.flow_type,
            )
            return redirect(invite_redirect or self.get_success_url())

        context = self.build_context(
            error=result.get('error', 'خطا در تأیید کد.'),
            is_locked=result.get('is_locked', False),
        )
        if result.get('user'):
            context['phone'] = result['user'].phone or ''
        return render(request, self.template_name, context)


class CustomerVerifyOTPView(VerifyOTPView):
    flow_type = 'customer'


class WorkshopVerifyOTPView(VerifyOTPView):
    flow_type = 'workshop'


class ResendOTPView(View):
    flow_type = 'customer'
    http_method_names = ['post', 'options']

    def post(self, request, *args, **kwargs):
        result = resend_otp(self.flow_type, request.POST.get('session_token', '').strip())
        status_code = result.pop('status', 200)
        return JsonResponse(result, status=status_code)


class CustomerResendOTPView(ResendOTPView):
    flow_type = 'customer'


class WorkshopResendOTPView(ResendOTPView):
    flow_type = 'workshop'
