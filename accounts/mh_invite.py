"""Capture and apply workshop invite refs during customer auth."""

from django.contrib import messages


MH_INVITE_REF_SESSION = 'mh_invite_ref'
MH_AUTH_NEXT_SESSION = 'mh_auth_next'


def _safe_next_path(value):
    value = (value or '').strip()
    if value.startswith('/') and not value.startswith('//'):
        return value
    return None


def capture_mh_invite_params(request):
    ref = (request.GET.get('ref') or '').strip()
    if ref:
        request.session[MH_INVITE_REF_SESSION] = ref
    next_path = _safe_next_path(request.GET.get('next'))
    if next_path:
        request.session[MH_AUTH_NEXT_SESSION] = next_path


def consume_mh_invite_after_login(request, user, flow_type):
    """
    Apply pending invite ref and return an optional redirect path.
    """
    if flow_type != 'customer' or not user:
        return None

    from workshop.services import apply_workshop_invite_ref, get_workshop_public_url

    ref = request.session.pop(MH_INVITE_REF_SESSION, None)
    next_path = request.session.pop(MH_AUTH_NEXT_SESSION, None)
    workshop = None
    if ref:
        workshop, _customer, _created = apply_workshop_invite_ref(user, ref)
        if workshop:
            messages.success(
                request,
                f'به کارگاه «{workshop.name}» وصل شدید. می‌توانید نوبت رزرو کنید.',
            )

    next_path = _safe_next_path(next_path)
    if next_path:
        return next_path
    if workshop:
        return get_workshop_public_url(workshop)
    return None


def default_customer_success_url():
    return '/tools/'
