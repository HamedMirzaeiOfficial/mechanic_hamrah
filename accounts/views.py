from re import template
from django.http import HttpResponse, HttpResponseRedirect, HttpResponseForbidden, JsonResponse
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.views import LoginView as BaseLoginView
from django.urls import reverse_lazy
from django.contrib.messages.views import SuccessMessageMixin
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.decorators import login_required
from django.views import generic
from django.contrib.auth.views import PasswordChangeView
from .models import *
from .mixins import *
from main.models import *
from django.db.models import *
from django.contrib import messages
from django import forms
import requests
from config.settings import KAVENEGAR_API_KEY
from .forms import *
from django.core.mail import EmailMessage
from django.template.loader import get_template
from datetime import datetime, timedelta
from django.template.loader import render_to_string
from main.utils import *
from django.contrib.auth import authenticate, login
from django.core.cache import cache
from django.utils import timezone
import os


# ------------------------------ Login View ------------------------------
class LoginView(BaseLoginView):
    template_name = 'accounts/login.html'
    success_url = '/'

    def get_success_url(self):
        if 'next' in self.request.session:
            return self.request.session['next']
        return self.success_url

    def get(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return HttpResponseRedirect('/dashboard/')

        if 'next' in request.GET:
            request.session['next'] = request.GET['next']

        if os.getenv('PRODUCTION') == 'True' or 1:
            return redirect('accounts:sms-login')
        return self.render_to_response(self.get_context_data())


def sms_login_view(request):
    template_name = 'accounts/sms_login_form.html'
    context = {}
    context["login_with_email"] = False
    context["login_with_sms"] = True
    context["login_with_username_password"] = False
    
    if request.method == 'POST':
        phone = request.POST.get('phone', None)

        if phone:
            the_user = User.objects.filter(Q(phone=phone))
            if the_user.exists():
                the_user = the_user.first()

                try:
                    new_vertify_code = VerifyCode.objects.create(user=the_user, subject="login")
                except Exception as e:
                    context['error'] =  "خطا در ایجاد رمز ورود!"
                    return render(request, template_name, context)

                
                data = {
                    "receptor": the_user.phone,
                    "token": new_vertify_code.code,
                    "template": 'sdo-login'
                }            
                
                if send_sms(data, 'phone_verify', the_user):
                    return redirect('accounts:sms-login-verification', phone=the_user.phone)
                else:
                    context['error'] =  "خطا در ارسال پیامک رمز ورود!"
                    return redirect('accounts:sms-login-verification', phone=the_user.phone)
            else:
                context['error'] =  "کاربر یافت نشد!"
        else:
            context['error'] =  "کاربر یافت نشد!"
    return render(request, template_name, context)


def email_login_view(request):
    template_name = 'accounts/sms_login_form.html'
    context = {}
    context["login_with_email"] = True
    context["login_with_sms"] = False
    context["login_with_username_password"] = False
    
    if request.method == 'POST':
        email = request.POST.get('email', None)

        if email:
            the_user = User.objects.filter(Q(email=email))
            if the_user.exists():
                the_user = the_user.first()

                try:
                    new_vertify_code = VerifyCode.objects.create(user=the_user, subject="login")
                except Exception as e:
                    context['error'] =  "خطا در ایجاد رمز ورود!"
                    return render(request, template_name, context)
                else:
                     data = {
                "user": the_user,
                "code": new_vertify_code.code,
                "domain": 'sdo.ir'
                }
                email_message = get_template('accounts/email_login_txt.html').render(data)
                try:
                    msg = EmailMessage(
                        f"ورود به اس دو",
                        email_message,
                        'Sdo <info@sdo.ir>',
                        [the_user.email]
                    )
                    msg.content_subtype = "html"
                    msg.send()
                    return redirect('accounts:sms-login-verification', phone=the_user.phone)

                except Exception as e:
                    context['error'] = e

            else:
                context['error'] =  "کاربر یافت نشد!"
        else:
            context['error'] =  "کاربر یافت نشد!"
    return render(request, template_name, context)


def username_password_login_view(request):
    template_name = 'accounts/sms_login_form.html'
    context = {}
    context["login_with_email"] = False
    context["login_with_sms"] = False
    context["login_with_username_password"] = True

    if request.method == 'POST':
        username = request.POST.get('username', None)
        password = request.POST.get('password', None)

        if username and password:
            user = authenticate(request, username=username, password=password)
            if user is not None:
                login(request, user)
                if 'next' in request.session:
                    return redirect(request.session['next'])
                return redirect("main:dashboard")
            
            else:
                context['error'] = "نام کاربری یا رمز عبور اشتباه است!"
        else:
            context['error'] = "لطفاً نام کاربری و رمز عبور را وارد کنید!"

    return render(request, template_name, context)


def sms_login_verification_view(request, phone):
    template_name = 'accounts/sms_login_confirm.html'
    context = {}

    if request.method == 'POST':
        the_user = User.objects.get(Q(phone=phone))
        verify_code = request.POST.get('verify_code', None)
        if verify_code:
            verify = VerifyCode.objects.filter(user=the_user, subject='login', status=1)
            if verify.exists():
                verify = verify.last()
                if verify.code == verify_code:
                    verify.attempts += 1
                    verify.status = 2
                    verify.save()
                    login(request, the_user)
                    if 'next' in request.session:
                        return redirect(request.session['next'])
                    return redirect("main:dashboard")
                else:
                    verify.attempts += 1
                    if verify.attempts >= 5:
                        verify.status = 0
                    verify.save()
                    context['error'] =  "رمز ورود نامعتبر است!"
                    return render(request, template_name, context)
            else:
                context['error'] =  "رمز ورود منقضی شده است!"
                return render(request, template_name, context)
    return render(request, template_name, context)


# ------------------------------ User SignUp View ------------------------------
class SignUpView(SuccessMessageMixin, generic.CreateView):
  template_name = 'accounts/signup.html'
  success_url = reverse_lazy('accounts:login')
  form_class = UserSignUpForm
  success_message = "ثبت نام شما با موفقیت انجام شد."


# ------------------------------ Password Change View ------------------------------
class PasswordChangeView(LoginRequiredMixin, SuccessMessageMixin, PasswordChangeView):
    template_name = 'accounts/password_change.html'
    model = User
    success_url = reverse_lazy('accounts:password-change')
    success_message = 'کلمه‌عبور جدید با موفقیت ثبت گردید.'

    def get_form(self, form_class=None):
        form = super().get_form(form_class=form_class)
        form.fields["old_password"].label = 'کلمه عبور فعلی'
        form.fields["new_password1"].label = 'کلمه عبور جدید'
        form.fields["new_password2"].label = 'تایید کلمه عبور جدید'
        form.fields["old_password"].widget.attrs['title'] = ''
        form.fields["new_password1"].widget.attrs['title']  = ''
        form.fields["new_password2"].widget.attrs['title']  = ''
        return form


# ------------------------------ Users View ------------------------------
class UsersView(LoginRequiredMixin, AdminAccessMixin, generic.ListView):
    model = User
    template_name = 'accounts/users.html'
    context_object_name = 'user_list'
    
    def get_queryset(self):
        if self.request.user.is_superuser:
            return User.objects.filter(org=self.request.user.org).order_by('-is_main_manager', '-is_manager', '-date_joined')
        return User.objects.exclude(is_superuser=True)

@login_required
def switch_user_view(request):
    if request.user.username.lower() != 'hamed':
        return HttpResponseForbidden("دسترسی ندارید.")

    users_qs = User.objects.filter(is_active=True)
    users_qs = users_qs.order_by('first_name', 'last_name', 'username')

    if request.method != 'POST':
        return render(request, 'accounts/switch_user.html', {"switch_users": users_qs})

    target_user_id = request.POST.get('target_user', None)
    if not target_user_id:
        messages.error(request, "کاربر مقصد انتخاب نشده است.")
        return render(request, 'accounts/switch_user.html', {"switch_users": users_qs})

    target_user = users_qs.filter(pk=target_user_id).first()
    if not target_user:
        messages.error(request, "کاربر انتخاب شده معتبر نیست.")
        return render(request, 'accounts/switch_user.html', {"switch_users": users_qs})

    login(request, target_user, backend='django.contrib.auth.backends.ModelBackend')
    messages.success(request, f"با حساب {target_user.username} وارد شدید.")

    next_url = request.POST.get('next_url', None) or '/dashboard/'
    return redirect(next_url)


@login_required
def update_user_priority_cost(request, user_id):
    """Update user priority_cost via AJAX"""
    if not request.user.is_main_manager and not request.user.is_superuser:
        return JsonResponse({'success': False, 'message': 'دسترسی ندارید'}, status=403)
    
    if request.method == 'POST':
        try:
            user = get_object_or_404(User, id=user_id)
            priority_cost = request.POST.get('priority_cost', None)
            
            if priority_cost is None:
                return JsonResponse({'success': False, 'message': 'مقدار هزینه ارسال نشده'}, status=400)
            
            try:
                priority_cost = int(priority_cost)
                if priority_cost < 0:
                    return JsonResponse({'success': False, 'message': 'مقدار هزینه نمی‌تواند منفی باشد'}, status=400)
            except ValueError:
                return JsonResponse({'success': False, 'message': 'مقدار هزینه نامعتبر است'}, status=400)
            
            user.priority_cost = priority_cost
            user.save()
            
            return JsonResponse({
                'success': True, 
                'message': f'هزینه ساعت کاری {user.get_full_name()} با موفقیت به‌روزرسانی شد',
                'priority_cost': user.priority_cost
            })
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)}, status=500)
    
    return JsonResponse({'success': False, 'message': 'فقط POST مجاز است'}, status=405)


class AddUserView(LoginRequiredMixin,AdminAccessMixin, SuccessMessageMixin, generic.CreateView):
    template_name = 'accounts/add_user.html'
    model = User
    fields = ['username', 'password', 'first_name', 'last_name', 'phone', 'email', 'is_active', 'is_manager', 'org']
    submit_input = ""

    def _get_locked_org(self):
        """For this page, always lock created user's org to request.user.org."""
        return getattr(self.request.user, 'org', None)

    def get_form(self, form_class=None):
        form = super().get_form(form_class=form_class)
        for field in form.fields.values():
            field.widget.attrs['title'] = ""
            field.widget.attrs.update({'autocomplete': 'off'})

        user_org = self._get_locked_org()
        if user_org:
            # Always lock org. No org selection dropdown on UI.
            form.fields['org'].initial = user_org
            form.fields['org'].queryset = Organization.objects.filter(pk=user_org.pk)
            form.fields['org'].disabled = True

        return form

    def get_success_message(self, *args, **kwargs):
        return f"{self.object.username} با موفقیت ثبت گردید."

    def get_success_url(self):
        if self.submit_input == 'ثبت':
            return reverse_lazy('accounts:users')
        elif self.submit_input == 'ثبت و ایجاد یکی دیگر':
            return reverse_lazy('accounts:add-user')

    def form_valid(self, form):
        print(self.request.POST.get('submit', None))
        self.submit_input = self.request.POST.get('submit', 'ثبت')
        form.instance.created_by = self.request.user
        form.instance.set_password(form.cleaned_data['password'])

        user_org = self._get_locked_org()
        if not user_org:
            form.add_error('org', 'سازمان کاربر مشخص نیست.')
            return self.form_invalid(form)

        # Force org regardless of any tampered POST payload.
        form.instance.org = user_org

        return super(AddUserView, self).form_valid(form)


class EditUserView(LoginRequiredMixin, AdminAccessMixin, SuccessMessageMixin, generic.UpdateView):
    template_name = 'accounts/edit_user.html'
    model = User
    fields = ['username', 'first_name', 'last_name', 'phone', 'email', 'is_active', 'is_manager', 'org']
    submit_input = ""
    slug_field = 'username'
    slug_url_kwarg = 'username'

    def get_form(self, form_class=None):
        form = super().get_form(form_class=form_class)
        for field in form.fields.values():
            field.widget.attrs['title'] = ""
        form.fields['phone'].widget = forms.NumberInput(attrs={'placeholder': '0912*******'})
        return form

    def get_success_message(self, *args, **kwargs):
        return f"{self.object.username} با موفقیت به‌روزرسانی گردید."

    def get_success_url(self):
        if self.submit_input == 'ثبت':
            return reverse_lazy('accounts:users')
        elif self.submit_input == 'ثبت و ادامه ویرایش':
            return reverse_lazy('accounts:edit-user', kwargs={"username": self.object.username})

    def form_valid(self, form):
        self.submit_input = self.request.POST['submit']
        return super(EditUserView, self).form_valid(form)


class DeleteUserView(LoginRequiredMixin, AdminAccessMixin, SuccessMessageMixin, generic.UpdateView):
    model = User
    success_url = reverse_lazy('accounts:users')
    slug_field = 'username'
    slug_url_kwarg = 'username'

    def get(self, request, *args, **kwargs):
        obj = self.get_object()
        messages.success(self.request, f"{obj.username} با موفقیت حذف گردید.")
        obj.delete()
        return HttpResponseRedirect(self.success_url)        


class ProfileView(LoginRequiredMixin, SuccessMessageMixin, generic.UpdateView):
    model = User
    template_name = 'accounts/profile.html'
    success_url = reverse_lazy('accounts:profile')
    success_message = 'به‌روزرسانی انجام گردید.'
    form_class = ProfileForm

    def get_object(self):
        return self.request.user


# ------------------------------ User verifications ------------------------------
# ------------------------------ Phone verification ------------------------------
@login_required()
def phone_verification(request):
    template_name = 'accounts/phone_verification.html'
    context = {}

    if request.method == 'POST':
        the_user = request.user
        if not the_user.phone:
            messages.error(request, "تلفن همراه خود را در مشخصات فردی ثبت نمایید!")
            return redirect('accounts:phone-verification')
        
        send_verify_code = request.POST.get('send_verify_code', None)
        if send_verify_code == '1':
            try:
                new_vertify_code = VerifyCode.objects.create(user=the_user, subject="phone")
            except Exception as e:
                messages.error(request, "خطا در ایجاد کد تایید!")
                return redirect('accounts:phone-verification')
            
            data = {
                "receptor": the_user.phone,
                "token": new_vertify_code.code,
                "template": 'sdo-verify'
            }            
            
            if send_sms(data, 'phone_verify', the_user):
                return redirect('accounts:phone-verification-check')
            else:
                messages.error(request, "خطا در ارسال پیامک کد تایید!")
                return redirect('accounts:phone-verification')
                
    return render(request, template_name, context)


@login_required()
def phone_verification_check(request):
    template_name = 'accounts/phone_verification_check.html'
    context = {}

    if request.method == 'POST':
        verify_code = request.POST.get('verify_code', None)
        if verify_code:
            the_user = request.user
            verify = VerifyCode.objects.filter(user=the_user, subject='phone', status=1)
            if verify.exists():
                verify = verify.last()
                if verify.code == verify_code:
                    the_user.valid_phone = True
                    the_user.save()
                    verify.attempts += 1
                    verify.status = 2
                    verify.save()
                    return redirect("accounts:phone-verification")
                else:
                    verify.attempts += 1
                    if verify.attempts >= 5:
                        verify.status = 0
                    verify.save()
                    messages.error(request, "کد تایید نامعتبر است!")
                    return render(request, template_name, context)
            else:
                messages.error(request, "کد تایید منقضی شده است!")
                return redirect('accounts:phone-verification-check')
    return render(request, template_name, context)


# ------------------------------ Email verification ------------------------------
@login_required()
def email_verification(request):
    template_name = 'accounts/email_verification.html'
    context = {}

    if request.method == 'POST':
        the_user = request.user
        if not the_user.email:
            messages.error(request, "ایمیل خود را در مشخصات فردی ثبت نمایید!")
            return redirect('accounts:email-verification')
        
        send_verify_code = request.POST.get('send_verify_code', None)
        if send_verify_code == '1':
            try:
                new_vertify_code = VerifyCode.objects.create(user=the_user, subject="email")
            except Exception as e:
                messages.error(request, "خطا در ایجاد کد تایید!")
                return redirect('accounts:email-verification')
            
            data = {
                "user": the_user,
                "code": new_vertify_code.code,
                "domain": 'sdopro.sdata.ir'
            }
            email_message = get_template('accounts/email_verification_txt.html').render(data)
            try:
                msg = EmailMessage(
                    f"تایید ایمیل در اس دو",
                    email_message,
                    'Sdo <info@sdo.ir>',
                    [the_user.email]
                )
                msg.content_subtype = "html"
                msg.send()
            except Exception as e:
                messages.error(request, "خطا در ارسال ایمیل!")
                return redirect('accounts:email-verification') 
            else:
                return redirect('accounts:email-verification-check')
    return render(request, template_name, context)


@login_required()
def email_verification_check(request):
    template_name = 'accounts/email_verification_check.html'
    context = {}

    if request.method == 'POST':
        verify_code = request.POST.get('verify_code', None)
        if verify_code:
            the_user = request.user
            verify = VerifyCode.objects.filter(user=the_user, subject='email', status=1)
            if verify.exists():
                verify = verify.last()
                if verify.code == verify_code:
                    the_user.valid_email = True
                    the_user.save()
                    verify.attempts += 1
                    verify.status = 2
                    verify.save()
                    return redirect("accounts:email-verification")
                else:
                    verify.attempts += 1
                    if verify.attempts >= 5:
                        verify.status = 0
                    verify.save()
                    messages.error(request, "کد تایید نامعتبر است!")
                    return render(request, template_name, context)
            else:
                messages.error(request, "کد تایید منقضی شده است!")
                return redirect('accounts:email-verification-check')
    return render(request, template_name, context)


@login_required
def user_version_update_view(request):
    if request.method != 'POST':
        return HttpResponse('only post method allowed', status=405)
    user = request.user
    latest = Version.objects.first()
    if latest:
        user.pwa_acknowledged_version = latest.number
    user.has_updated_version = True
    user.save()
    return HttpResponse('done')


# ------------------------------ OTP Verification Views (همراه مکانیک) ------------------------------

# تعداد حداکثر تلاش‌های ناموفق قبل از قفل شدن
OTP_MAX_ATTEMPTS = 5
# مدت قفل شدن (ثانیه) — 10 دقیقه
OTP_LOCK_DURATION = 10 * 60
# مدت اعتبار OTP (ثانیه) — 3 دقیقه
OTP_EXPIRY_SECONDS = 3 * 60


def _get_otp_lock_cache_key(user_id: int) -> str:
    """کلید cache برای قفل OTP کاربر"""
    return f"otp_lock_{user_id}"


def _get_otp_attempts_cache_key(user_id: int) -> str:
    """کلید cache برای شمارش تلاش‌های ناموفق OTP در پنجره ۱۰ دقیقه‌ای"""
    return f"otp_attempts_{user_id}"


def _is_otp_locked(user_id: int) -> bool:
    """بررسی می‌کند که آیا کاربر در حال حاضر قفل شده است"""
    return cache.get(_get_otp_lock_cache_key(user_id)) is not None


def _get_remaining_lock_seconds(user_id: int) -> int:
    """تعداد ثانیه‌های باقی‌مانده تا رفع قفل را برمی‌گرداند"""
    ttl = cache.ttl(_get_otp_lock_cache_key(user_id))
    return ttl if ttl and ttl > 0 else 0


def _record_failed_attempt(user_id: int) -> int:
    """
    یک تلاش ناموفق ثبت می‌کند.
    اگر تعداد تلاش‌ها به حداکثر رسید، کاربر را قفل می‌کند.
    تعداد تلاش‌های باقی‌مانده را برمی‌گرداند.
    """
    attempts_key = _get_otp_attempts_cache_key(user_id)
    # اگر کلید وجود نداشت، از صفر شروع می‌کنیم با TTL ده دقیقه
    attempts = cache.get(attempts_key, 0) + 1
    cache.set(attempts_key, attempts, OTP_LOCK_DURATION)

    if attempts >= OTP_MAX_ATTEMPTS:
        # قفل کردن کاربر برای ۱۰ دقیقه
        cache.set(_get_otp_lock_cache_key(user_id), True, OTP_LOCK_DURATION)
        # پاک کردن شمارنده تلاش‌ها (قفل جدید شروع می‌شود)
        cache.delete(attempts_key)
        return 0

    return OTP_MAX_ATTEMPTS - attempts


def _clear_otp_state(user_id: int):
    """پس از تأیید موفق، وضعیت OTP کاربر را پاک می‌کند"""
    cache.delete(_get_otp_lock_cache_key(user_id))
    cache.delete(_get_otp_attempts_cache_key(user_id))


def _resolve_user_from_session_token(session_token: str):
    """
    از روی session_token، کاربر و نوع جریان را پیدا می‌کند.
    session_token به شکل "temp_cust_<user_id>" یا "temp_ws_<user_id>" است.
    برمی‌گرداند: (user, subject) یا (None, None) در صورت خطا
    """
    if not session_token:
        return None, None

    if session_token.startswith("temp_cust_"):
        subject = "customer_login"
        try:
            user_id = int(session_token[len("temp_cust_"):])
        except (ValueError, TypeError):
            return None, None
    elif session_token.startswith("temp_ws_"):
        subject = "workshop_login"
        try:
            user_id = int(session_token[len("temp_ws_"):])
        except (ValueError, TypeError):
            return None, None
    else:
        return None, None

    try:
        user = User.objects.get(pk=user_id)
    except User.DoesNotExist:
        return None, None

    return user, subject


def verify_otp_view(request, flow_type):
    """
    view تأیید OTP برای هر دو جریان Customer و Workshop_Owner.
    flow_type: 'customer' یا 'workshop'
    """
    template_name = 'accounts/verify_otp.html'
    context = {
        'flow_type': flow_type,
    }

    if flow_type == 'customer':
        subject_expected = 'customer_login'
        success_redirect = '/tools/'
        context['flow_title'] = 'تأیید هویت مشتری'
        context['back_url'] = '/auth/customer/register/'
    elif flow_type == 'workshop':
        subject_expected = 'workshop_login'
        success_redirect = '/workshop/'
        context['flow_title'] = 'تأیید هویت کسب‌وکار'
        context['back_url'] = '/auth/workshop/register/'
    else:
        return HttpResponseForbidden("جریان نامعتبر است.")

    if request.method == 'POST':
        session_token = request.POST.get('session_token', '').strip()
        otp_code = request.POST.get('otp', '').strip()

        # اعتبارسنجی ورودی‌ها
        if not session_token or not otp_code:
            context['error'] = "لطفاً کد تأیید و توکن جلسه را وارد کنید."
            context['session_token'] = session_token
            return render(request, template_name, context)

        # پیدا کردن کاربر از session_token
        user, subject = _resolve_user_from_session_token(session_token)
        if user is None or subject != subject_expected:
            context['error'] = "توکن جلسه نامعتبر است. لطفاً دوباره ثبت‌نام کنید."
            context['session_token'] = session_token
            return render(request, template_name, context)

        # بررسی قفل بودن کاربر
        if _is_otp_locked(user.pk):
            remaining = _get_remaining_lock_seconds(user.pk)
            remaining_minutes = (remaining + 59) // 60  # گرد کردن به بالا
            context['error'] = (
                f"حساب شما به دلیل تلاش‌های ناموفق متعدد به مدت {remaining_minutes} دقیقه قفل شده است. "
                f"لطفاً بعد از این مدت دوباره تلاش کنید."
            )
            context['session_token'] = session_token
            context['is_locked'] = True
            context['lock_remaining_seconds'] = remaining
            return render(request, template_name, context)

        # پیدا کردن آخرین کد تأیید معتبر
        verify_qs = VerifyCode.objects.filter(
            user=user,
            subject=subject,
            status=1,  # معتبر
        ).order_by('-created_at')

        if not verify_qs.exists():
            context['error'] = "کد تأیید یافت نشد یا منقضی شده است. لطفاً دوباره درخواست کد دهید."
            context['session_token'] = session_token
            return render(request, template_name, context)

        verify = verify_qs.first()

        # بررسی انقضای OTP (۳ دقیقه)
        otp_age = (timezone.now() - verify.created_at).total_seconds()
        if otp_age > OTP_EXPIRY_SECONDS:
            # کد منقضی شده — وضعیت را نامعتبر کنیم
            verify.status = 0
            verify.save(update_fields=['status'])
            context['error'] = "کد تأیید منقضی شده است. لطفاً دوباره درخواست کد دهید."
            context['session_token'] = session_token
            return render(request, template_name, context)

        # بررسی صحت کد OTP
        if verify.code == otp_code:
            # تأیید موفق
            verify.status = 2  # اعمال شده
            verify.attempts += 1
            verify.save(update_fields=['status', 'attempts'])

            # پاک کردن وضعیت rate limiting
            _clear_otp_state(user.pk)

            # فعال‌سازی پروفایل کاربر
            if subject == 'customer_login':
                try:
                    profile = user.customer_profile
                    profile.is_verified = True
                    profile.save(update_fields=['is_verified'])
                except CustomerProfile.DoesNotExist:
                    context['error'] = "پروفایل مشتری یافت نشد."
                    context['session_token'] = session_token
                    return render(request, template_name, context)
            elif subject == 'workshop_login':
                try:
                    profile = user.workshop_owner_profile
                    profile.is_verified = True
                    profile.save(update_fields=['is_verified'])
                except WorkshopOwnerProfile.DoesNotExist:
                    context['error'] = "پروفایل کسب‌وکار یافت نشد."
                    context['session_token'] = session_token
                    return render(request, template_name, context)

            # فعال‌سازی session کاربر
            login(request, user, backend='django.contrib.auth.backends.ModelBackend')

            return redirect(success_redirect)

        else:
            # کد اشتباه — ثبت تلاش ناموفق
            verify.attempts += 1
            verify.save(update_fields=['attempts'])

            remaining_attempts = _record_failed_attempt(user.pk)

            if remaining_attempts == 0:
                context['error'] = (
                    "کد تأیید اشتباه است. حساب شما به دلیل تلاش‌های ناموفق متعدد "
                    f"به مدت ۱۰ دقیقه قفل شد."
                )
                context['is_locked'] = True
                context['lock_remaining_seconds'] = OTP_LOCK_DURATION
            else:
                context['error'] = (
                    f"کد تأیید اشتباه است. "
                    f"{remaining_attempts} تلاش دیگر باقی مانده است."
                )

            context['session_token'] = session_token
            return render(request, template_name, context)

    else:
        # GET — نمایش فرم
        session_token = request.GET.get('session_token', '')
        context['session_token'] = session_token

    return render(request, template_name, context)


def customer_verify_otp_view(request):
    """تأیید OTP برای مشتری — POST /auth/customer/verify/"""
    return verify_otp_view(request, flow_type='customer')


def workshop_verify_otp_view(request):
    """تأیید OTP برای کسب‌وکار — POST /auth/workshop/verify/"""
    return verify_otp_view(request, flow_type='workshop')
