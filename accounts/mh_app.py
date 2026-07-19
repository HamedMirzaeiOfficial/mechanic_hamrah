from django.urls import reverse

WORKSHOP_PANEL_KEYS = frozenset({
    'dashboard', 'customers', 'invite', 'vehicles', 'invoices', 'accounting',
    'reports', 'expenses', 'reminders', 'appointments', 'sms', 'settings',
})


def is_mh_app_user(user):
    if not user.is_authenticated:
        return False
    is_mh = user.is_verified_customer or user.is_verified_workshop_owner
    if not is_mh:
        return False
    if user.org_id and (user.is_manager or user.is_main_manager):
        return False
    return True


def get_mh_app_home_url(user):
    if user.is_verified_workshop_owner:
        from workshop.services import get_user_workshop, should_force_onboarding
        workshop = get_user_workshop(user)
        if workshop and should_force_onboarding(workshop):
            return reverse('workshop:onboarding')
        return reverse('workshop:dashboard')
    if user.is_verified_customer:
        return reverse('tools:index')
    return '/'


def get_mh_blog_url(user):
    from blog.services import get_blog_list_url_name, resolve_audience_from_request

    class _Req:
        pass

    req = _Req()
    req.user = user
    audience = resolve_audience_from_request(req)
    return reverse(get_blog_list_url_name(audience))


def resolve_mh_landing_nav(request):
    path = request.path.rstrip('/') or '/'
    if path == '/':
        return 'home'
    if path.startswith('/about'):
        return 'about'
    if path.startswith('/contact'):
        return 'contact'
    if path.startswith('/blog/customer'):
        return 'blog_customer'
    if path.startswith('/blog/workshop'):
        return 'blog_workshop'
    return ''


def resolve_mh_panel_nav(request):
    path = request.path
    if path.startswith('/workshop/'):
        # More specific paths must be checked before parent prefixes
        # (e.g. /workshop/accounting/expenses before /workshop/accounting).
        for segment, key in (
            ('invite', 'invite'),
            ('customers', 'customers'),
            ('vehicles', 'vehicles'),
            ('invoices', 'invoices'),
            ('accounting/expenses', 'expenses'),
            ('accounting/reports', 'reports'),
            ('accounting', 'accounting'),
            ('reminders', 'reminders'),
            ('appointments', 'appointments'),
            ('sms', 'sms'),
            ('settings', 'settings'),
            ('onboarding', 'dashboard'),
        ):
            if f'/workshop/{segment}' in path:
                return key
        return 'dashboard'
    if '/tools/gps' in path:
        return 'gps'
    if path.startswith('/tools/'):
        return 'tools'
    if path.startswith('/accounts/me/vehicles'):
        return 'vehicles'
    if path.startswith('/accounts/verification') or path.startswith('/accounts/me'):
        return 'profile'
    if path.startswith('/blog/workshop'):
        return 'blog'
    if path.startswith('/blog/customer'):
        return 'blog'
    return ''


def _mh_nav_context(request):
    landing_nav = resolve_mh_landing_nav(request)
    panel_nav = resolve_mh_panel_nav(request)
    return {
        'mh_landing_nav': landing_nav,
        'mh_panel_nav': panel_nav,
        'mh_app_panel_active': bool(panel_nav) and panel_nav != 'profile',
        'mh_profile_active': panel_nav == 'profile',
        'mh_tools_nav_active': panel_nav in ('tools', 'gps'),
        'mh_workshop_nav_active': panel_nav in WORKSHOP_PANEL_KEYS,
        'mh_blog_customer_active': landing_nav == 'blog_customer',
        'mh_blog_workshop_active': landing_nav == 'blog_workshop',
    }


def mh_app_context(request):
    user = request.user
    nav = _mh_nav_context(request)
    appointment_alerts = {}
    if user.is_authenticated and user.is_verified_workshop_owner and request.path.startswith('/workshop/'):
        from workshop.services import get_user_workshop, get_workshop_appointment_alerts

        workshop = get_user_workshop(user)
        if workshop:
            appointment_alerts = get_workshop_appointment_alerts(workshop)

    if not user.is_authenticated:
        return {
            'is_mh_app_user': False,
            'mh_app_home_url': '/',
            'mh_user_display_name': '',
            'mh_blog_url': reverse('blog:customer-articles'),
            'mh_workshop_blog_url': reverse('blog:workshop-articles'),
            'mh_customer_blog_url': reverse('blog:customer-articles'),
            **nav,
            **appointment_alerts,
        }
    return {
        'is_mh_app_user': is_mh_app_user(user),
        'mh_app_home_url': get_mh_app_home_url(user),
        'mh_user_display_name': user.first_name or user.phone or '',
        'mh_blog_url': get_mh_blog_url(user),
        'mh_workshop_blog_url': reverse('blog:workshop-articles'),
        'mh_customer_blog_url': reverse('blog:customer-articles'),
        **nav,
        **appointment_alerts,
    }
