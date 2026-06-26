from django.db.models import Q

AUDIENCE_CUSTOMER = 'customer'
AUDIENCE_WORKSHOP = 'workshop'
AUDIENCE_ALL = 'all'

AUDIENCE_LABELS = {
    AUDIENCE_CUSTOMER: 'مشتری',
    AUDIENCE_WORKSHOP: 'مکانیک / کارگاه',
    AUDIENCE_ALL: 'همه',
}


def filter_articles_by_audience(queryset, audience):
    audience = (audience or AUDIENCE_CUSTOMER).strip().lower()
    if audience == AUDIENCE_WORKSHOP:
        return queryset.filter(audience__in=[AUDIENCE_WORKSHOP, AUDIENCE_ALL])
    return queryset.filter(audience__in=[AUDIENCE_CUSTOMER, AUDIENCE_ALL])


def resolve_audience_from_request(request, explicit=None):
    if explicit in (AUDIENCE_CUSTOMER, AUDIENCE_WORKSHOP):
        return explicit

    user = getattr(request, 'user', None)
    if user and getattr(user, 'is_authenticated', False):
        is_customer = getattr(user, 'is_verified_customer', False)
        is_workshop = getattr(user, 'is_verified_workshop_owner', False)
        if is_workshop and not is_customer:
            return AUDIENCE_WORKSHOP

    return AUDIENCE_CUSTOMER


def allowed_audiences_for_user(user):
    if user and getattr(user, 'is_authenticated', False):
        is_customer = getattr(user, 'is_verified_customer', False)
        is_workshop = getattr(user, 'is_verified_workshop_owner', False)
        audiences = []
        if is_customer:
            audiences.extend([AUDIENCE_CUSTOMER, AUDIENCE_ALL])
        if is_workshop:
            audiences.extend([AUDIENCE_WORKSHOP, AUDIENCE_ALL])
        if audiences:
            return list(dict.fromkeys(audiences))

    return [AUDIENCE_CUSTOMER, AUDIENCE_ALL]


def get_blog_list_url_name(audience):
    if audience == AUDIENCE_WORKSHOP:
        return 'blog:workshop-articles'
    return 'blog:customer-articles'
