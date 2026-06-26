"""Organization-scoped helpers for finance (org is not exposed in forms)."""
from django.db.models import Q

from sdo.models import Project

from .models import FinancialAccount, FinancialTag, PreInvoice


def get_user_org(user):
    return getattr(user, 'org', None)


def assign_org_from_user(instance, user, project=None):
    """Set organization on models that have an org FK (from user, then project)."""
    if not hasattr(instance, 'org'):
        return instance
    org = get_user_org(user)
    if org:
        instance.org = org
    elif project is not None:
        creator = getattr(project, 'created_by', None)
        if creator and getattr(creator, 'org', None):
            instance.org = creator.org
    return instance


def get_financial_tags_queryset(user):
    org = get_user_org(user)
    if user.is_superuser and not org:
        return FinancialTag.objects.all()
    if not org:
        return FinancialTag.objects.none()
    return FinancialTag.objects.filter(org=org)


def get_accounts_queryset(user):
    org = get_user_org(user)
    if user.is_superuser and not org:
        return FinancialAccount.objects.all()
    if not org:
        return FinancialAccount.objects.none()
    return FinancialAccount.objects.filter(org=org)


def get_accounts_for_financial_entry_forms(user):
    return get_accounts_queryset(user).order_by('title')


def get_preinvoice_projects_queryset(user):
    user_org = get_user_org(user)
    qs = Project.objects.filter(is_active=True)

    if user.is_superuser and not user_org:
        return qs

    if not user_org:
        return Project.objects.none()

    qs = qs.filter(created_by__org=user_org)
    if user.is_superuser or user.is_main_manager:
        return qs

    is_project_manager = qs.filter(created_by=user).exists()
    if is_project_manager:
        return qs.filter(Q(created_by=user) | Q(invited_users=user)).distinct()

    return qs.filter(invited_users=user).distinct()


def get_preinvoice_queryset(user):
    user_org = get_user_org(user)

    if user.is_superuser and not user_org:
        return PreInvoice.objects.all()

    if not user_org:
        return PreInvoice.objects.none()

    qs = PreInvoice.objects.filter(org=user_org)
    if user.is_superuser or user.is_main_manager:
        return qs

    is_project_manager = Project.objects.filter(
        is_active=True,
        created_by=user,
        created_by__org=user_org,
    ).exists()
    if is_project_manager:
        return qs.filter(
            Q(project__created_by=user) | Q(project__invited_users=user)
        ).distinct()

    return qs.filter(
        Q(created_by=user) | Q(project__invited_users=user)
    ).distinct()
