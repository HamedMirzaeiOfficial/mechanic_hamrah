from xml.parsers import expat
from django.contrib import messages
from django.shortcuts import redirect, render
from django.views import generic
from django.urls import reverse, reverse_lazy
from django.contrib.messages.views import SuccessMessageMixin
from django.contrib.auth.mixins import LoginRequiredMixin
from accounts.mixins import AdminAccessMixin
from main.models import Reward, SmsLog, Version
from datetime import datetime, timedelta
from jdatetime import datetime as jdatetime
from jdatetime import timedelta as jtimedelta
import jdatetime as basejdatetime
from django.db.models import *
from django.db.models.functions import Coalesce
from accounts.models import Organization, User, UserCoinHistory, UserMoodHistory, UserRewardHistory
from .utils import export_excel_dashboard, send_sms
import json
import mimetypes
import os

from django.http import Http404, HttpResponseRedirect, HttpResponse, JsonResponse
from django.utils.html import escape
from django.contrib.auth.decorators import login_required
from django.db.models import Value as V
from django.db.models.functions import Concat
from jalali_date import datetime2jalali, date2jalali
from main.utils import get_persian_date, get_persian_month, get_current_week_range


class SdoPwaView(generic.View):
    """Legacy download URL — redirect to Mechanic Hamrah landing."""

    def get(self, request, *args, **kwargs):
        return redirect('/')


class MobileMoreToolsView(LoginRequiredMixin, generic.View):
    """Legacy SDO mobile shortcuts — redirect into Mechanic Hamrah shell."""

    def get(self, request, *args, **kwargs):
        from accounts.mh_app import get_mh_app_home_url, is_mh_app_user
        if is_mh_app_user(request.user):
            return redirect(get_mh_app_home_url(request.user))
        return redirect('/')


class VersionView(LoginRequiredMixin, generic.ListView):
    model = Version
    template_name = 'main/versions.html'
    paginate_by = 10
    context_object_name = 'objects'


def pwa_install_package_open_in_browser(request):
    """اندروید: با intent:// و package=com.android.chrome همان URL در اپ کروم باز می‌شود (خارج از PWA/WebView)."""
    latest = Version.objects.first()
    if not latest or not latest.install_package or not latest.install_package.name:
        raise Http404()
    target = request.build_absolute_uri(reverse('main:pwa-install-package-download'))
    cfg_json = json.dumps({'targetUrl': target}, ensure_ascii=True)
    html = f"""<!DOCTYPE html>
<html lang="fa" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>دانلود</title>
</head>
<body>
  <noscript><p><a href="{escape(target)}">ادامهٔ دانلود</a></p></noscript>
  <script type="application/json" id="pwa-open-cfg">{cfg_json}</script>
  <script>
  (function() {{
    var cfg = JSON.parse(document.getElementById('pwa-open-cfg').textContent);
    var t = cfg.targetUrl;
    function isAndroid() {{ return /Android/i.test(navigator.userAgent || ''); }}
    /** باز کردن URL در اپ کروم (خارج از وب‌اپ/TWA). اگر کروم نباشد، browser_fallback_url همان https را باز می‌کند. */
    function openInChromeOutsideWebApp(url) {{
      try {{
        var u = new URL(url);
        var hostPath = u.host + u.pathname + (u.search || '');
        var fb = encodeURIComponent(url);
        window.location.href =
          'intent://' + hostPath +
          '#Intent;scheme=https;action=android.intent.action.VIEW;' +
          'package=com.android.chrome;S.browser_fallback_url=' + fb + ';end';
      }} catch (e) {{
        window.location.replace(url);
      }}
    }}
    if (isAndroid()) {{
      openInChromeOutsideWebApp(t);
    }} else {{
      window.location.replace(t);
    }}
  }})();
  </script>
</body>
</html>"""
    return HttpResponse(html, content_type='text/html; charset=utf-8')


def pwa_install_package_download(request):
    """دانلود فایل نصب؛ WebView با باینری به‌جای attachment اغلب صفحهٔ سیاه می‌دهد — HTML + fetch + فایل."""
    latest = Version.objects.first()
    if not latest or not latest.install_package or not latest.install_package.name:
        raise Http404()

    field = latest.install_package
    basename = os.path.basename(field.name)
    file_url = request.build_absolute_uri(f'{request.path}?file=1')
    page_url = request.build_absolute_uri(request.path)

    if request.GET.get('file') != '1':
        cfg_json = json.dumps({'fileUrl': file_url}, ensure_ascii=True)
        href_page = escape(page_url)
        html = f"""<!DOCTYPE html>
<html lang="fa" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>دانلود فایل نصب</title>
<style>
  *{{box-sizing:border-box;}}
  body{{
    font-family:Tahoma,"Segoe UI",sans-serif;margin:0;min-height:100vh;color:#e8eef7;
    display:flex;flex-direction:column;align-items:center;justify-content:center;padding:1.25rem;
    padding-bottom:max(1.25rem, env(safe-area-inset-bottom));text-align:center;
    background:radial-gradient(120% 80% at 50% -20%, #1e3a5f 0%, #0c1222 45%, #070b12 100%);
  }}
  .glow{{position:fixed;inset:auto;width:min(100vw,28rem);height:14rem;bottom:-4rem;left:50%;
    transform:translateX(-50%);background:radial-gradient(ellipse,#0ea5e955 0%,transparent 70%);
    pointer-events:none;z-index:0;}}
  .card{{
    position:relative;z-index:1;max-width:22.5rem;width:100%;
    background:linear-gradient(165deg, rgba(30,41,59,.94) 0%, rgba(15,23,42,.92) 100%);
    border:1px solid rgba(148,163,184,.18);border-radius:1.25rem;padding:1.75rem 1.35rem 1.6rem;
    box-shadow:0 4px 6px rgba(0,0,0,.15), 0 24px 48px rgba(0,0,0,.45);
    backdrop-filter:blur(12px);
  }}
  .brand{{font-size:.72rem;letter-spacing:.12em;text-transform:uppercase;color:#64748b;margin-bottom:.85rem;}}
  .spinner{{
    width:48px;height:48px;margin:0 auto 1.1rem;border:3px solid rgba(56,189,248,.2);
    border-top-color:#38bdf8;border-radius:50%;animation:pwaSpin .88s linear infinite;
  }}
  @keyframes pwaSpin{{to{{transform:rotate(360deg)}}}}
  .msg{{font-size:.94rem;line-height:1.7;color:#94a3b8;margin:.45rem 0;}}
  .msg strong{{color:#e2e8f0;font-weight:700;}}
  .msg.ok{{color:#a7f3d0;margin-top:.25rem;font-size:1rem;}}
  .msg.err{{color:#fecaca;}}
  .hide{{display:none!important;}}
  .btn{{
    display:inline-flex;align-items:center;justify-content:center;gap:.4rem;margin-top:1rem;
    padding:.65rem 1.15rem;border-radius:.75rem;font-size:.88rem;font-weight:600;text-decoration:none;
    border:none;cursor:pointer;width:100%;max-width:100%;transition:transform .15s ease, box-shadow .15s ease;
  }}
  .btn:active{{transform:scale(.98);}}
  .btn-primary{{
    background:linear-gradient(135deg,#0ea5e9,#0369a1);color:#fff;
    box-shadow:0 4px 14px rgba(14,165,233,.35);
  }}
  .icon{{width:52px;height:52px;margin:0 auto .9rem;color:#38bdf8;opacity:.95;}}
  .check{{width:56px;height:56px;margin:0 auto .75rem;color:#34d399;}}
</style>
</head>
<body>
  <div class="glow" aria-hidden="true"></div>
  <div class="card">
    <div class="brand">به‌روزرسانی اپ</div>
    <div id="state-loading">
      <svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true">
        <path d="M12 3v12m0 0l4-4m-4 4l-4-4"/><path d="M4 17h16" stroke-linecap="round"/>
      </svg>
      <div class="spinner"></div>
      <p class="msg">در حال اتصال به سرور برای دریافت فایل…</p>
    </div>
    <div id="state-done" class="hide">
      <svg class="check" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
        <path d="M20 6L9 17l-5-5" stroke-linecap="round" stroke-linejoin="round"/>
      </svg>
      <p class="msg ok"><strong>درخواست دانلود فرستاده شد</strong></p>
      <p class="msg">فایل معمولاً در پوشهٔ <strong>دانلودها</strong> (Downloads) ذخیره می‌شود؛ کشوی اعلان‌ها را هم پایین بکشید.</p>
      <p class="msg" style="font-size:.8rem;opacity:.88">اگر چیزی نمی‌بینید، دکمهٔ زیر را بزنید.</p>
      <button type="button" class="btn btn-primary" id="retry-open">دانلود دوباره</button>
      <p class="msg" style="font-size:.78rem;margin-top:1rem;opacity:.75">بعد از نصب این صفحه را ببندید و به اپ برگردید.</p>
    </div>
    <div id="state-err" class="hide">
      <p class="msg err" id="err-text"></p>
      <a class="btn btn-primary" href="{href_page}" target="_blank" rel="noopener noreferrer">تلاش دوباره</a>
    </div>
  </div>
  <script type="application/json" id="pwa-dl-cfg">{cfg_json}</script>
  <script>
  (function() {{
    var cfg = JSON.parse(document.getElementById('pwa-dl-cfg').textContent);
    var loading = document.getElementById('state-loading');
    var done = document.getElementById('state-done');
    var errBox = document.getElementById('state-err');
    function showDone() {{
      loading.classList.add('hide');
      done.classList.remove('hide');
    }}
    function fail(msg) {{
      loading.classList.add('hide');
      errBox.classList.remove('hide');
      document.getElementById('err-text').textContent = msg || 'خطا در شروع دانلود.';
    }}
    function openDownloadTab() {{
      try {{
        var w = window.open(cfg.fileUrl, '_blank', 'noopener,noreferrer');
        if (w) {{ try {{ w.opener = null; }} catch (e) {{}} }}
        return !!(w && typeof w.closed !== 'undefined');
      }} catch (e) {{
        return false;
      }}
    }}
    function runIframeFallback() {{
      var ifr = document.createElement('iframe');
      ifr.setAttribute('aria-hidden', 'true');
      ifr.style.cssText = 'position:fixed;width:0;height:0;border:0;left:0;top:0;opacity:0;pointer-events:none';
      ifr.src = cfg.fileUrl;
      document.body.appendChild(ifr);
      setTimeout(function() {{ try {{ ifr.remove(); }} catch (e) {{}} }}, 90000);
    }}
    var opened = openDownloadTab();
    if (!opened) {{
      runIframeFallback();
    }}
    setTimeout(showDone, 2300);
    document.getElementById('retry-open').addEventListener('click', function() {{
      if (!openDownloadTab()) runIframeFallback();
    }});
  }})();
  </script>
</body>
</html>"""
        return HttpResponse(html, content_type='text/html; charset=utf-8')

    ext = os.path.splitext(basename)[1].lower()
    if ext == '.apk':
        content_type = 'application/vnd.android.package-archive'
    else:
        content_type = mimetypes.guess_type(basename)[0] or 'application/octet-stream'

    try:
        field.open('rb')
        try:
            data = field.read()
        finally:
            field.close()
    except (FileNotFoundError, OSError, ValueError):
        raise Http404()

    if not data:
        raise Http404()

    user = request.user
    user.pwa_acknowledged_version = latest.number
    user.has_updated_version = True
    user.save(update_fields=['pwa_acknowledged_version', 'has_updated_version'])

    response = HttpResponse(data, content_type=content_type)
    safe_name = basename.replace('"', '').replace('\r', '').replace('\n', '')
    response['Content-Disposition'] = f'attachment; filename="{safe_name}"'
    response['Content-Length'] = str(len(data))
    response['Cache-Control'] = 'no-store'
    response['X-Content-Type-Options'] = 'nosniff'
    return response


@login_required()
def add_teammate_gift_view(request):
    request.session['current_url'] = request.META.get('HTTP_REFERER')
    if request.method == 'POST':
        gift = request.POST.get('gift', None)
        teammate = request.POST.get('teammate', None)
        description = request.POST.get('description', None)
        error = False

        if gift not in ["heart", "5", "10", "15", "20", "50"]:
            if not request.user.is_main_manager:
                messages.error(request, "هدیه نامعتبر است")
                error = True
        
        if teammate:
            if teammate.isdigit():
                the_user = User.objects.filter(Q(pk=teammate))
        
        else:
            messages.error(request, "همکار خود را انتخاب کنید")
            error = True

        if teammate and the_user.count() != 1:
            messages.error(request, "همکار یافت نشد")
            error = True
        
        if not error:
            current_user = request.user
            the_user = the_user.first()

            if current_user.is_main_manager:
                type = int(request.POST.get('type', '1'))
                coins = int(request.POST.get('coins', '0'))
                new_history = UserCoinHistory(type=type, subject='admin_coin')
                new_history.user = the_user
                new_history.from_user = current_user
                new_history.message = gift
                new_history.coins = int(coins)
                if description:
                    new_history.description = description
                new_history.save()
                messages.success(request, "سکه مدیریت با موفقیت ثبت گردید.")

                current_user.teammate_gifts -= int(coins)
                current_user.save()
                if type == 1:
                    data = {
                            "receptor": the_user.phone,
                            "token": the_user.first_name.replace(' ', '-'),
                            "token2": int(coins),
                            "token3": current_user.first_name.replace(' ', '-'),
                            "template": 'sdo-admin-coin-up'
                    } 
                elif type == 0:
                    data = {
                        "receptor": the_user.phone,
                        "token": the_user.first_name.replace(' ', '-'),
                        "token2": int(coins),
                        "token3": current_user.first_name.replace(' ', '-'),
                        "template": 'sdo-admin-coin-down'
                    }         
                if the_user.valid_phone:
                    pass
                    # send_sms(data, 'admin_coin', the_user)
            else:

                today = basejdatetime.datetime.today().date()
                first_day_of_month = basejdatetime.datetime(year=today.year, month=today.month, day=1).date()
                if the_user == current_user:
                    messages.info(request, "هدیه به خود هم کار خوبیه ولی ما معذوریم")
                else:
                    if gift.isdigit():
                        if current_user.teammate_gifts >= int(gift):
                            total_coins = current_user.gift_coins_history.\
                                filter(user=the_user, created_at__gte=first_day_of_month).\
                                    aggregate(total_coins=Sum('coins'))['total_coins']
                            if total_coins is None:
                                total_coins = 0
                                
                            if total_coins >= 50 or total_coins + int(gift) > 50 and not request.user.is_main_manager:
                                max_coins = 50 - total_coins
                                messages.error(request, f"سقف هدیه سکه به همکار موردنظر {max_coins} است")
                                error = True
                            else:
                                new_history = UserCoinHistory(type=1, subject='gift')
                                new_history.user = the_user
                                new_history.from_user = current_user
                                new_history.coins = int(gift)
                                if description:
                                    new_history.description = description
                                new_history.save()  
                                current_user.teammate_gifts -= int(gift)
                                current_user.save()
                                messages.success(request, "هدیه ثبت گردید. باتشکر از قدردانی شما")
                                data = {
                                    "receptor": the_user.phone,
                                    "token": the_user.first_name.replace(' ', '-'),
                                    "token2": gift,
                                    "token3": current_user.first_name.replace(' ', '-'),
                                    "template": 'sdo-teammate-gift'
                                }            
                                if the_user.valid_phone:
                                    pass
                                    # send_sms(data, 'teammate_gift', the_user)
                        else:
                            messages.error(request, "موجودی کافی نیست")
                            error = True

                    else:
                        new_history = UserCoinHistory(type=1, subject='gift')
                        new_history.user = the_user
                        new_history.from_user = current_user
                        new_history.message = gift
                        if description:
                            new_history.description = description
                        new_history.save()
                        messages.success(request, "هدیه ثبت گردید. باتشکر از قدردانی شما")

    return HttpResponseRedirect(request.session['current_url'])


class CoinHistoryView(LoginRequiredMixin, generic.ListView):
    template_name = 'main/coins/coins_history.html'
    model = UserCoinHistory
    context_object_name = 'objects'
    paginate_by = 600

    def get_queryset(self):
        return super().get_queryset().filter(Q(user=self.request.user))


class GiftHistoryView(LoginRequiredMixin, generic.ListView):
    template_name = 'main/coins/gifts_history.html'
    model = UserCoinHistory
    context_object_name = 'objects'
    paginate_by = 600

    def get_queryset(self):
        return super().get_queryset().filter(Q(from_user=self.request.user))


class RewardView(LoginRequiredMixin, generic.ListView):
    template_name = 'main/coins/rewards.html'
    model = Reward
    queryset = Reward.published_objects.all()
    context_object_name = 'rewards'


class RewardDoneView(LoginRequiredMixin, generic.TemplateView):
    template_name = 'main/coins/reward-done.html'


class RewardRequestView(LoginRequiredMixin, SuccessMessageMixin ,generic.CreateView):
    template_name = 'main/coins/rewards.html'
    model = UserRewardHistory
    fields = ('reward', )
    success_message = 'پاداش مبارکتون باشه'
    success_url = reverse_lazy('main:rewards')

    def form_valid(self, form, *args, **kwargs):
        form.instance.user = self.request.user
        reward_id = self.request.POST.get('reward', None)
        if reward_id:
            try:
                reward = Reward.published_objects.get(Q(pk=reward_id))
            except:
                messages.error(self.request, "پاداش یافت نشد")
                return redirect('main:rewards')
            
            else:
                user = self.request.user
                if reward.max_coins > user.coins:
                    messages.error(self.request, "موجودی ناکافی")
                    return redirect('main:rewards')
                form.instance.user = user
                form.instance.reward = reward
                new_history = UserCoinHistory(type=0, subject='reward')
                new_history.user = user
                new_history.coins = reward.max_coins
                new_history.description = f"کد پیگیری: {form.instance.code}"
                new_history.save()

                data = {
                        "receptor": user.phone,
                        "token": user.first_name.replace(' ', '-'),
                        "token2": form.instance.code,
                        "template": 'sdo-reward'
                    }            
                if user.valid_phone:
                    pass
                    # send_sms(data, 'reward', user)
                
                try:
                    abyar_admin = User.objects.get(Q(pk=72))
                    admin_sms_data = {
                            "receptor": abyar_admin.phone,
                            "token": user.first_name.replace(' ', '-'),
                            "template": 'sdo-reward-admin'
                        } 
                    # send_sms(admin_sms_data, 'reward-admin', abyar_admin)
                except:
                    pass

        return super().form_valid(form)


class AddDailyModdView(LoginRequiredMixin, SuccessMessageMixin, generic.CreateView):
    template_name = 'main/dashboard.html'
    model = UserMoodHistory
    fields = ('mood', )
    success_url = reverse_lazy('main:dashboard')

    def form_valid(self, form, *args, **kwargs):
        form.instance.user = self.request.user
        now = datetime.now()
        today = datetime.today().date()

        if now.hour <= 12:
            form.instance.start_of_day = True
            existed_moods = self.model.objects.filter(Q(user=self.request.user) & Q(created_at__date=today) & Q(start_of_day=True))
            if existed_moods.exists():
                existed_moods.delete()
        else:
            form.instance.end_of_day = True
            existed_moods = self.model.objects.filter(Q(user=self.request.user) & Q(created_at__date=today) & Q(end_of_day=True))
            if existed_moods.exists():
                existed_moods.delete()

        # Save mood; coins are awarded via accounts.signals.save_user_mood_coins
        return super().form_valid(form)


class DashboardView(LoginRequiredMixin, generic.TemplateView):
    template_name = 'main/dashboards/member_dashboard.html'

    def dispatch(self, request, *args, **kwargs):
        from accounts.mh_app import get_mh_app_home_url, is_mh_app_user
        if is_mh_app_user(request.user):
            return redirect(get_mh_app_home_url(request.user))
        return redirect('/')

    ROLE_MAIN_MANAGER = 'main_manager'
    ROLE_PROJECT_MANAGER = 'project_manager'
    ROLE_MEMBER = 'member'

    ROLE_TEMPLATES = {
        ROLE_MAIN_MANAGER: 'main/dashboards/main_manager_dashboard.html',
        ROLE_PROJECT_MANAGER: 'main/dashboards/project_manager_dashboard.html',
        ROLE_MEMBER: 'main/dashboards/member_dashboard.html',
    }

    def _get_dashboard_role(self):
        user = self.request.user
        if user.is_main_manager:
            return self.ROLE_MAIN_MANAGER
        return self.ROLE_MEMBER

    def get_template_names(self):
        role = self._get_dashboard_role()
        return [self.ROLE_TEMPLATES.get(role, self.template_name)]

    def _get_main_manager_context(self, current_user, today, last_7_days, last_30_days):
        context = {}
        users_count = User.objects.filter(org=current_user.org).count() or 1
        male_users_count = User.objects.filter(org=current_user.org, gender='m').count()
        female_users_count = User.objects.filter(org=current_user.org, gender='f').count()

        context["subtasks_count"] = 0
        context["incompleted_subtasks_count"] = 0
        context["incompleted_subtasks_percent"] = 0
        context["completed_subtasks_count"] = 0
        context["completed_subtasks_percent"] = 0
        context["expired_subtasks_count"] = 0
        context["expired_subtasks_percent"] = 0
        context["users_count"] = users_count
        context["male_users_count"] = male_users_count
        context["male_users_percent"] = round((male_users_count / users_count) * 100)
        context["female_users_count"] = female_users_count
        context["female_users_percent"] = round((female_users_count / users_count) * 100)
        context["new_projects"] = 0
        context["new_subtasks"] = 0
        context["new_users"] = User.objects.filter(org=current_user.org, date_joined__date=today).count()
        context["last_week_new_projects"] = 0
        context["last_week_new_subtasks"] = 0
        context["last_week_new_users"] = User.objects.filter(org=current_user.org, date_joined__gte=last_7_days).count()
        context["last_month_new_projects"] = 0
        context["last_month_new_subtasks"] = 0
        context["last_month_new_users"] = User.objects.filter(org=current_user.org, date_joined__gte=last_30_days).count()
        context["main_admin_pending_tasks_count"] = 0
        context["main_pm_pending_my_tasks_count"] = 0
        context["main_overdue_tasks_count"] = 0
        context["main_added_tasks_count"] = 0
        context["main_rejected_tasks_count"] = 0
        context["main_doing_tasks_count"] = 0
        context["main_check_need_tasks_count"] = 0
        context["main_admin_finance_pending_count"] = 0
        context["main_pm_finance_pending_count"] = 0
        context["main_negative_projects_count"] = 0
        context["main_month_income_amount"] = 0
        context["main_month_total_cost_amount"] = 0
        context["main_avg_task_hours"] = 0
        context["main_today_total_task_hours"] = 0
        context["main_today_tasks_cost_amount"] = 0
        return context

    def _get_project_manager_context(self, today, last_7_days, last_30_days):
        return {
            "new_subtasks": 0,
            "last_week_new_subtasks": 0,
            "last_month_new_subtasks": 0,
            "pm_awaiting_approval_tasks_count": 0,
            "pm_overdue_project_tasks_count": 0,
            "pm_added_project_tasks_count": 0,
            "pm_rejected_project_tasks_count": 0,
            "pm_pending_finance_approval_count": 0,
            "pm_admin_finance_pending_count": 0,
            "pm_negative_projects_count": 0,
        }

    def _get_member_context(self, today, last_7_days, last_30_days):
        return self._get_project_manager_context(today, last_7_days, last_30_days)

    def _get_role_context(self, role, current_user, today, last_7_days, last_30_days):
        if role == self.ROLE_MAIN_MANAGER:
            return self._get_main_manager_context(current_user, today, last_7_days, last_30_days)
        if role == self.ROLE_PROJECT_MANAGER:
            return self._get_project_manager_context(today, last_7_days, last_30_days)
        return self._get_member_context(today, last_7_days, last_30_days)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        today = datetime.today().date()
        last_7_days = today - timedelta(7)
        last_30_days = today - timedelta(30)
        current_user = self.request.user
        dashboard_role = self._get_dashboard_role()
        context["dashboard_role"] = dashboard_role
        
        if today.weekday() == 5:
            start_date = today
        else:
            start_date = today
            while start_date.weekday() !=5:
                start_date = start_date - timedelta(days=1)
        end_of_week = start_date + timedelta(days=6)
        user_work_time = 8
        user_work_time = current_user.work_time
        context['user_work_time'] = user_work_time
        context['user_month_work_time'] = current_user.week_priority_target * 4
        context['negetive_user_work_time'] = user_work_time * -1
        context["today"] = today
        context['rejected_tasks_count'] = 0
        context.update(self._get_role_context(dashboard_role, current_user, today, last_7_days, last_30_days))
        
        context["last_projects_invites"] = SmsLog.objects.\
            filter(Q(user=self.request.user) & \
                Q(subject='project_invite') & Q(description__isnull=False))[:4]

        context["active_users"] = User.objects.filter(
            org=current_user.org,
            is_active=True,
        ).values('pk', 'avatar').annotate(
            full_name=Concat('first_name', V(' '), 'last_name'),
        ).order_by('-date_joined')[:3]


        context["top_users"] = UserCoinHistory.objects.\
            filter(Q(subject='gift') & Q(created_at__gte=last_30_days) & Q(user__org=current_user.org) \
                & Q(from_user__is_active=True) & Q(user__is_active=True) ).\
            values('user__pk', 'user__avatar').annotate(
            full_name=Concat('user__first_name', V(' '), 'user__last_name'),
            coins=Sum('coins')
        ).order_by('-coins')[:3]


        main_manager = User.objects.filter(is_main_manager=True).first()
        context["kindest_users"] = UserCoinHistory.objects.\
            exclude(from_user=main_manager).filter(Q(from_user__isnull=False) & Q(from_user__is_active=True) \
                & Q(user__is_active=True) & Q(created_at__gte=last_30_days) & Q(from_user__org=current_user.org)).\
                values('from_user', 'from_user__avatar').annotate(
                    full_name=Concat('from_user__first_name', V(' '), 'from_user__last_name'), \
                        coins=Sum('coins'),
        ).order_by('-coins')[:3]


        context["negative_users"] = UserCoinHistory.objects.\
            filter(~Q(subject__in=['reward', 'admin_coin']) & Q(type=0) & Q(created_at__gte=last_30_days) \
                & Q(user__is_active=True) & Q(user__org=current_user.org)).\
                values('user', 'user__avatar').annotate(
                    full_name=Concat('user__first_name', V(' '), 'user__last_name'), \
                        coins=Sum('coins'),
        ).order_by('-coins')[:3]
        
        context["start_date"] = date2jalali(last_30_days).strftime("%Y/%m/%d")
        context["end_date"] = date2jalali(today).strftime("%Y/%m/%d")

        context["last_coins_history"] = UserCoinHistory.objects.\
            filter(Q(user=self.request.user))[:5]
        user_mood = UserMoodHistory.objects.filter(Q(user=self.request.user) & Q(created_at__date=datetime.today().date()))
        if user_mood.exists():
            context["today_user_mood"] = user_mood.first().mood
        
        context["now"] = datetime.now()
        user_start_day_mood= UserMoodHistory.objects.\
                filter(Q(user=self.request.user) & Q(created_at__date=today) & Q(start_of_day=True))
        user_end_day_mood = UserMoodHistory.objects.\
                filter(Q(user=self.request.user) & Q(created_at__date=today) & Q(end_of_day=True))

        if user_start_day_mood.exists():
            user_mood = user_start_day_mood.first()
            context["user_start_day_mood"] = user_mood

        if user_end_day_mood.exists():
            user_mood = user_end_day_mood.first()
            context["user_end_day_mood"] = user_mood


        context['self_subtasks_count'] = 0
        
        context["current_month_year"] = get_persian_month(today)
        context['self_tasks_count'] = 0
        context['total_work_time'] = int(user_work_time * 7)
        context['free_time_for_7_days'] = int(user_work_time * 7)
        context["current_month_priority"] = 0
        context["current_month_priority_predict"] = 0
        context["expired_subtasks"] = 0
        context["minus_coins_for_past_date_tasks"] = 30

        days_to_saturday = (today.weekday() - 5) % 7
        saturday = today - timedelta(days=days_to_saturday)
        date_list = [saturday + timedelta(days=x) for x in range(7)]
        context["users_work_time"] = User.objects.filter(org=current_user.org, pk=current_user.pk).values('pk', 'work_time').order_by()
        context["date_list"] = date_list
        return context

    def get(self, request, *args, **kwargs):
        if request.GET.get('export', None):
            context = self.get_context_data()
            return export_excel_dashboard(context["user_priority_data_table"])
        return super().get(request, *args, **kwargs)



