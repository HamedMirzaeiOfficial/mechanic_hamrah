from xml.parsers import expat
from django.contrib import messages
from django.shortcuts import redirect, render
from django.views import generic
from django.urls import reverse, reverse_lazy
from django.contrib.messages.views import SuccessMessageMixin
from django.contrib.auth.mixins import LoginRequiredMixin
from accounts.mixins import AdminAccessMixin
from main.models import Reward, SmsLog, Version
from sdo.models import *
from datetime import datetime, timedelta
from jdatetime import datetime as jdatetime
from jdatetime import timedelta as jtimedelta
import jdatetime as basejdatetime
from django.db.models import *
from django.db.models.functions import Coalesce
from accounts.models import Organization, UserCoinHistory, UserMoodHistory, UserRewardHistory
import math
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
import pandas as pd
from main.utils import get_persian_date, get_persian_month, get_current_week_range
from work.models import *



class SdoPwaView(generic.TemplateView):
    template_name = 'main/pwa/pwa_index.html'


class MobileMoreToolsView(LoginRequiredMixin, generic.TemplateView):
    """میانبرهای موبایل به بخش‌های دیگر سامانه."""
    template_name = 'main/mobile_more_tools.html'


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
        has_active_owned_project = Project.objects.filter(
            created_by=user,
            is_active=True
        ).exists()
        if has_active_owned_project:
            return self.ROLE_PROJECT_MANAGER

        # If user has no active owned project, then main-manager dashboard applies.
        if user.is_main_manager:
            return self.ROLE_MAIN_MANAGER

        return self.ROLE_MEMBER

    def get_template_names(self):
        role = self._get_dashboard_role()
        return [self.ROLE_TEMPLATES.get(role, self.template_name)]

    def _get_main_manager_context(self, current_user, today, last_7_days, last_30_days):
        context = {}
        # ----------------- Subtasks count -----------------
        subtasks_count = WorkTask.objects.filter(assigned_to__org=current_user.org).\
            exclude(Q(status='deleted') | Q(pm_status='rejected') | Q(admin_status='rejected') | Q(project__isnull=True)).count()
        completed_subtasks_count = WorkTask.objects.filter(assigned_to__org=current_user.org).\
            exclude(Q(status='deleted') | Q(pm_status='rejected') | Q(admin_status='rejected') | Q(project__isnull=True)).\
                filter(is_done=True).count()
        incompleted_subtasks_count = WorkTask.objects.filter(assigned_to__org=current_user.org).\
            exclude(Q(status__in=['past_date', 'deleted']) | Q(pm_status='rejected') | Q(admin_status='rejected') | Q(project__isnull=True)).\
                filter(is_done=False).count()

        if not incompleted_subtasks_count:
            incompleted_subtasks_count = 1

        if subtasks_count > 0:
            incompleted_subtasks_percent = (incompleted_subtasks_count / subtasks_count) * 100
            completed_subtasks_percent = (completed_subtasks_count / subtasks_count) * 100
            expired_subtasks_count = WorkTask.objects.filter(assigned_to__org=current_user.org).\
                exclude(Q(status='deleted') | Q(pm_status='rejected') | Q(admin_status='rejected') | Q(project__isnull=True)).\
                    filter(Q(status='past_date') & Q(is_done=False)).count()
            expired_subtasks_percent = (expired_subtasks_count / (incompleted_subtasks_count + expired_subtasks_count)) * 100
        else:
            incompleted_subtasks_percent = 0
            completed_subtasks_percent = 0
            expired_subtasks_count = 0
            expired_subtasks_percent = 0

        context["subtasks_count"] = subtasks_count
        context["incompleted_subtasks_count"] = incompleted_subtasks_count
        context["incompleted_subtasks_percent"] = round(incompleted_subtasks_percent)
        context["completed_subtasks_count"] = completed_subtasks_count
        context["completed_subtasks_percent"] = round(completed_subtasks_percent)
        context["expired_subtasks_count"] = expired_subtasks_count
        context["expired_subtasks_percent"] = round(expired_subtasks_percent)
        # ----------------- /Subtasks count -----------------

        # ----------------- Users count -----------------
        users_count = User.objects.filter(org=current_user.org).count()
        male_users_count = User.objects.values('gender').order_by().filter(org=current_user.org, gender='m').count()
        male_users_percent = (male_users_count / users_count) * 100

        female_users_count = User.objects.values('gender').order_by().filter(org=current_user.org, gender='f').count()
        female_users_percent = (female_users_count / users_count) * 100

        context["users_count"] = users_count
        context["male_users_count"] = male_users_count
        context["male_users_percent"] = round(male_users_percent)
        context["female_users_count"] = female_users_count
        context["female_users_percent"] = round(female_users_percent)
        # ----------------- /Users count -----------------

        # ----------------- Statistics count - Today -----------------
        context["new_projects"] = Project.objects.filter(created_by__org=current_user.org, created_date=today).count()
        context["new_subtasks"] = WorkTask.objects.filter(assigned_to__org=current_user.org, created_at__date=today).count()
        context["new_users"] = User.objects.filter(org=current_user.org, date_joined__date=today).count()

        # ----------------- Statistics count - Last Week (7 days ago) -----------------
        context["last_week_new_projects"] = Project.objects.values('id').filter(created_by__org=current_user.org, created_date__gte=last_7_days).count()
        context["last_week_new_subtasks"] = WorkTask.objects.values('id').filter(assigned_to__org=current_user.org, created_at__gte=last_7_days).count()
        context["last_week_new_users"] = User.objects.values('id').filter(org=current_user.org, date_joined__gte=last_7_days).count()

        # ----------------- Statistics count - Last Month (30 days ago) -----------------
        context["last_month_new_projects"] = Project.objects.values('id').filter(created_by__org=current_user.org, created_date__gte=last_30_days).count()
        context["last_month_new_subtasks"] = WorkTask.objects.values('id').filter(assigned_to__org=current_user.org, created_at__gte=last_30_days).count()
        context["last_month_new_users"] = User.objects.values('id').filter(org=current_user.org, date_joined__gte=last_30_days).count()
        # ----------------- /Statistics count -----------------

        # ----------------- Main manager action center -----------------
        org_tasks = WorkTask.objects.filter(assigned_to__org=current_user.org).exclude(status='deleted')
        context["main_admin_pending_tasks_count"] = org_tasks.filter(
            status='done',
            pm_status='approved',
            admin_status='open'
        ).count()
        context["main_pm_pending_my_tasks_count"] = org_tasks.filter(
            status='done',
            pm_status='open',
            admin_status='open',
            project__created_by=current_user
        ).count()

        context["main_overdue_tasks_count"] = org_tasks.exclude(
            Q(pm_status='rejected') | Q(admin_status='rejected')
        ).filter(status='past_date').count()

        context["main_added_tasks_count"] = org_tasks.filter(status='added').count()
        context["main_rejected_tasks_count"] = org_tasks.filter(
            Q(pm_status='rejected') | Q(admin_status='rejected')
        ).count()
        context["main_doing_tasks_count"] = org_tasks.filter(status='doing').count()
        context["main_check_need_tasks_count"] = org_tasks.filter(status='check_need').count()

        context["main_admin_finance_pending_count"] = 0
        context["main_pm_finance_pending_count"] = 0
        context["main_negative_projects_count"] = 0
        context["main_month_income_amount"] = 0
        context["main_month_total_cost_amount"] = 0
        context["main_avg_task_hours"] = 0
        context["main_today_total_task_hours"] = 0
        context["main_today_tasks_cost_amount"] = 0

        today_tasks_qs = org_tasks.filter(
            status='done',
            done_at__date=today
        ).exclude(priority__isnull=True)
        today_tasks_count = today_tasks_qs.count()
        today_total_hours = today_tasks_qs.aggregate(total=Sum('priority'))['total'] or 0
        context["main_today_total_task_hours"] = round(today_total_hours, 1)
        if today_tasks_count > 0:
            context["main_avg_task_hours"] = round(today_total_hours / today_tasks_count, 1)

        today_jalali = basejdatetime.date.fromgregorian(date=today)
        first_day_of_month_jalali = basejdatetime.date(
            year=today_jalali.year,
            month=today_jalali.month,
            day=1
        )
        month_start_gregorian = first_day_of_month_jalali.togregorian()
        month_end_gregorian = today_jalali.togregorian()
        try:
            from finance.models import FinancialEntry, ProjectFinancialStatus, UserSalaryHistory
            context["main_pm_finance_pending_count"] = FinancialEntry.objects.filter(
                project__created_by__org=current_user.org,
                pm_status='open'
            ).count()
            context["main_admin_finance_pending_count"] = FinancialEntry.objects.filter(
                project__created_by__org=current_user.org,
                pm_status='approved',
                admin_status='open'
            ).count()
            context["main_negative_projects_count"] = ProjectFinancialStatus.objects.filter(
                project__created_by__org=current_user.org,
                is_negative=True
            ).count()
            context["main_month_income_amount"] = FinancialEntry.objects.filter(
                project__created_by__org=current_user.org,
                entry_type='income',
                admin_status='approved',
                date__gte=first_day_of_month_jalali,
                date__lte=today_jalali
            ).aggregate(total=Sum('amount'))['total'] or 0

            # Monthly total cost = (approved PM tasks cost in current Jalali month) + (negative financial records)
            monthly_financial_expense = FinancialEntry.objects.filter(
                project__created_by__org=current_user.org,
                entry_type='expense',
                date__gte=first_day_of_month_jalali,
                date__lte=today_jalali
            ).aggregate(total=Sum('amount'))['total'] or 0

            monthly_pm_approved_tasks = WorkTask.objects.filter(
                assigned_to__org=current_user.org,
                assigned_to__isnull=False,
                pm_status='approved',
                deadline__isnull=False,
                deadline__gte=month_start_gregorian,
                deadline__lte=month_end_gregorian
            ).exclude(priority__isnull=True).values_list('assigned_to_id', 'priority', 'deadline')

            monthly_salary_cost = 0
            if monthly_pm_approved_tasks:
                user_ids = {t[0] for t in monthly_pm_approved_tasks if t[0]}
                users_dict = {u.id: u for u in User.objects.filter(id__in=user_ids)} if user_ids else {}
                user_date_pairs = [(t[0], t[2]) for t in monthly_pm_approved_tasks if t[0] and t[2]]
                salaries_dict = UserSalaryHistory.get_users_salaries_at_dates(user_date_pairs, users_dict)

                for assigned_to_id, priority, deadline in monthly_pm_approved_tasks:
                    if not assigned_to_id or not priority or not deadline:
                        continue
                    user_salary = salaries_dict.get((assigned_to_id, deadline))
                    if user_salary:
                        monthly_salary_cost += (priority * user_salary)

            today_done_tasks_qs = org_tasks.filter(
                status='done',
                assigned_to__isnull=False,
                done_at__date=today
            ).exclude(priority__isnull=True).values('assigned_to_id', 'priority', 'done_at')
            today_tasks_salary_cost = 0
            if today_done_tasks_qs:
                today_user_ids = {t['assigned_to_id'] for t in today_done_tasks_qs if t.get('assigned_to_id')}
                today_users_dict = {u.id: u for u in User.objects.filter(id__in=today_user_ids)} if today_user_ids else {}
                today_user_date_pairs = []
                today_salary_rows = []
                for task in today_done_tasks_qs:
                    assigned_to_id = task.get('assigned_to_id')
                    salary_date = task.get('done_at').date() if task.get('done_at') else None
                    if assigned_to_id and salary_date:
                        today_user_date_pairs.append((assigned_to_id, salary_date))
                        today_salary_rows.append((assigned_to_id, task.get('priority'), salary_date))
                today_salaries_dict = UserSalaryHistory.get_users_salaries_at_dates(today_user_date_pairs, today_users_dict)

                for assigned_to_id, priority, salary_date in today_salary_rows:
                    if not assigned_to_id or not priority or not salary_date:
                        continue
                    user_salary = today_salaries_dict.get((assigned_to_id, salary_date))
                    if user_salary:
                        today_tasks_salary_cost += (priority * user_salary)

            context["main_today_tasks_cost_amount"] = int(today_tasks_salary_cost)
            context["main_month_total_cost_amount"] = int(monthly_financial_expense + monthly_salary_cost)
        except Exception:
            pass
        # ----------------- /Main manager action center -----------------
        return context

    def _get_project_manager_context(self, today, last_7_days, last_30_days):
        context = {}
        context["new_subtasks"] = WorkTask.objects.values('id').exclude(status='deleted').filter(
            Q(created_at__date=today) & Q(assigned_to=self.request.user)
        ).count()
        context["last_week_new_subtasks"] = WorkTask.objects.values('id').exclude(status='deleted').filter(
            Q(created_at__gte=last_7_days) & Q(assigned_to=self.request.user)
        ).count()
        context["last_month_new_subtasks"] = WorkTask.objects.values('id').exclude(status='deleted').filter(
            Q(created_at__gte=last_30_days) & Q(assigned_to=self.request.user)
        ).count()

        pm_project_tasks = WorkTask.objects.filter(project__created_by=self.request.user).exclude(status='deleted')
        context["pm_awaiting_approval_tasks_count"] = WorkTask.objects.filter(
            awaiting_approval_user=self.request.user,
            status='done',
            pm_status='open'
        ).exclude(
            status='deleted'
        ).count()
        context["pm_overdue_project_tasks_count"] = pm_project_tasks.exclude(pm_status='rejected').exclude(admin_status='rejected').filter(
            status='past_date'
        ).count()
        context["pm_added_project_tasks_count"] = pm_project_tasks.filter(status='added').count()
        context["pm_rejected_project_tasks_count"] = pm_project_tasks.filter(
            Q(pm_status='rejected') | Q(admin_status='rejected')
        ).count()

        context["pm_pending_finance_approval_count"] = 0
        context["pm_admin_finance_pending_count"] = 0
        context["pm_negative_projects_count"] = 0
        try:
            from finance.models import FinancialEntry, ProjectFinancialStatus
            context["pm_pending_finance_approval_count"] = FinancialEntry.objects.filter(
                project__created_by=self.request.user,
                pm_status='open'
            ).count()
            context["pm_admin_finance_pending_count"] = FinancialEntry.objects.filter(
                project__created_by=self.request.user,
                pm_status='approved',
                admin_status='open'
            ).count()
            context["pm_negative_projects_count"] = ProjectFinancialStatus.objects.filter(
                project__created_by=self.request.user,
                is_negative=True
            ).count()
        except Exception:
            pass

        return context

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
        context['rejected_tasks_count'] = current_user.assigned_work_tasks.filter(deadline__gte=last_30_days).exclude(Q(status='deleted')).filter(Q(pm_status='rejected')| Q(admin_status='rejected')).count()

        user_week_subtasks = current_user.assigned_work_tasks.\
            exclude(Q(status='deleted') | Q(pm_status='rejected')| Q(admin_status='rejected')).\
            filter(Q(deadline__range=[start_date, end_of_week])).\
                values('deadline').annotate(free_times=user_work_time - Sum('priority'))
        if user_week_subtasks:
            r = pd.date_range(start_date, end_of_week, name='deadline').date
            df = pd.DataFrame(user_week_subtasks).set_index('deadline').\
                reindex(r, fill_value=user_work_time).reset_index()   
            
            results = {}
            for index, row in df[::-1].iterrows():
                results[row['deadline']] = row['free_times']
            context["user_week_subtasks"] = results


        all_tasks_data = current_user.assigned_work_tasks.\
            exclude(Q(status='deleted') | Q(pm_status='rejected') | Q(admin_status='rejected')).\
            filter(Q(deadline__range=[start_date, today])).\
                order_by('-deadline').\
                    values('deadline').annotate(total_priority=Sum('priority'))


        if all_tasks_data:
            r = pd.date_range(start_date, today, name='deadline')
            df = pd.DataFrame(all_tasks_data).set_index('deadline').\
                reindex(r, fill_value=0).reset_index()   
            
            
            results = {}
            for index, row in df[::-1].iterrows():
                results[row['deadline']] = row['total_priority']
            context["all_tasks_data"] = results
        
        done_tasks_data = current_user.assigned_work_tasks.filter(admin_status='approved').\
            filter(Q(is_done=True) & Q(deadline__range=[start_date, today])).\
                order_by('-deadline').\
                    values('deadline').annotate(total_priority=Sum('priority'))
        
        if done_tasks_data:
            r = pd.date_range(start_date, today, name='deadline')
            df = pd.DataFrame(done_tasks_data).set_index('deadline').\
                reindex(r, fill_value=0).reset_index()   
            
            
            results = {}
            for index, row in df[::-1].iterrows():
                results[row['deadline']] = row['total_priority']
            context["done_tasks_data"] = results
        context.update(self._get_role_context(dashboard_role, current_user, today, last_7_days, last_30_days))
        
        context["last_projects_invites"] = SmsLog.objects.\
            filter(Q(user=self.request.user) & \
                Q(subject='project_invite') & Q(description__isnull=False))[:4]

        context["active_users"] = User.objects.filter(Q(org=current_user.org)).values('pk', 'avatar').\
            filter(Q(assigned_work_tasks__is_done=True) & Q(assigned_work_tasks__deadline__gte=last_30_days) & Q(is_active=True)).annotate(
            full_name=Concat('first_name', V(' '), 'last_name'),
            total_priority=Sum('assigned_work_tasks__priority'),
        ).order_by('-total_priority')[:3]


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


        end_date = today + timedelta(days=12)
        user_work_times = self.request.user.assigned_work_tasks.exclude(status='deleted').filter(
            Q(deadline__range=[today, end_date])).order_by('deadline').\
                values('deadline').annotate(total_priority=Sum('priority'))
        if user_work_times.exists():
            overtime = 0
            work_time = 8
            for item in user_work_times:
                work_day = WorkDay.objects.filter(date=item['deadline'], user=self.request.user)
                if work_day.exists():
                    work_day = work_day.first()
                    work_time = work_day.work_time

                free_time = work_time - item['total_priority']
                
                if free_time < 0.0:
                    overtime += (free_time * -1)
            
            if overtime == int(overtime):
                overtime = int(overtime)
            context["user_overtime"] = overtime
        
        context["expired_subtasks"] = self.request.user.\
            assigned_work_tasks.exclude(Q(status='deleted') | Q(pm_status='rejected') | Q(admin_status='rejected') | Q(project__isnull=True)).\
                        filter(Q(status='past_date') & Q(is_done=False)).count()
        task_settings = TaskSettings.objects.first()
        context["minus_coins_for_past_date_tasks"] = (
            task_settings.minus_coins_for_past_date_tasks if task_settings else 30
        )
        
        context['self_subtasks_count'] = self.request.user.\
            subtask_assigned_to.filter(Q(is_done=False) & Q(deadline=today)).count()
        
        context["current_month_year"] = get_persian_month(today)
        today_jalali = basejdatetime.date.fromgregorian(date=today)
        current_year = today_jalali.year
        current_month = today_jalali.month
        first_of_the_month = basejdatetime.date(year=current_year, month=current_month, day=1)
        
        end_of_the_month = basejdatetime.date(year=current_year, month=current_month, day=1)
        while end_of_the_month.month == current_month:
            end_of_the_month = end_of_the_month + jtimedelta(days=1)
        end_of_the_month = end_of_the_month - jtimedelta(days=1)
        
        first_of_the_month = first_of_the_month.togregorian()
        end_of_the_month = end_of_the_month.togregorian()
        
        context['self_tasks_count'] = WorkTask.objects.exclude(status='deleted').filter(deadline=today, assigned_to=current_user).count()
        
        # for free hours widget
        start_date, end_date = get_current_week_range()
        workdays = WorkDay.objects.filter(user=self.request.user, date__range=(start_date, end_date))
        total_work_time = sum(workday.work_time for workday in workdays)
        tasks = WorkTask.objects.filter(assigned_to=self.request.user, deadline__range=(start_date, end_date)).exclude(status='deleted')
        total_task_time = sum(task.priority for task in tasks if task.priority)
        free_time = total_work_time - total_task_time
        context['total_work_time'] = int(total_work_time)
        context['free_time_for_7_days'] = int(free_time)
        

        context["current_month_priority"] = self.request.user.\
            assigned_work_tasks.filter(Q(deadline__range=[first_of_the_month,end_of_the_month]) & Q(is_done=True)).\
            aggregate(Sum('priority'))['priority__sum']
        
        context["current_month_priority_predict"] = self.request.user.\
            assigned_work_tasks.exclude(Q(status='deleted') | Q(pm_status='rejected') | Q(admin_status='rejected')).\
                filter(Q(deadline__range=[first_of_the_month,end_of_the_month])).\
            aggregate(Sum('priority'))['priority__sum']

        
        # Assuming today is already defined
        today = datetime.today().date()

        # Find the current Saturday (or the closest previous Saturday)
        days_to_saturday = (today.weekday() - 5) % 7  # 5 represents Saturday in Python's weekday() (Monday=0, Sunday=6)
        saturday = today - timedelta(days=days_to_saturday)

        date_list = [saturday + timedelta(days=x) for x in range(7)]  # 7 days from Saturday

        # Filter users based on the current user's org and pk
        context["users_work_time"] = User.objects.filter(Q(org=current_user.org), pk=current_user.pk).values('pk', 'work_time').order_by()
        context["date_list"] = date_list 
        return context

    def get(self, request, *args, **kwargs):
        if request.GET.get('export', None):
            context = self.get_context_data()
            return export_excel_dashboard(context["user_priority_data_table"])
        return super().get(request, *args, **kwargs)



