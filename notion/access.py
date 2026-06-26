"""Organization-scoped query helpers for Notion (no form fields)."""
from django.db.models import Q

from .models import Document, Tag


def get_user_org(user):
    return getattr(user, 'org', None)


def get_tags_queryset(user):
    org = get_user_org(user)
    if user.is_superuser and not org:
        return Tag.objects.all()
    if not org:
        return Tag.objects.none()
    # SECURITY / correctness: some legacy rows might have organization=NULL.
    # Still keep org isolation by checking created_by.org when organization is missing.
    return Tag.objects.filter(
        Q(organization=org) | Q(organization__isnull=True, created_by__org=org)
    )


def get_documents_org_queryset(user):
    org = get_user_org(user)
    if user.is_superuser and not org:
        return Document.objects.all()
    if not org:
        return Document.objects.none()
    # Same approach for legacy documents.
    return Document.objects.filter(
        Q(organization=org) | Q(organization__isnull=True, author__org=org)
    )


def get_accessible_documents_queryset(user):
    qs = get_documents_org_queryset(user)
    if user.is_superuser and not get_user_org(user):
        return qs
    if user.is_superuser or getattr(user, 'is_main_manager', False) or getattr(user, 'is_content_creator', False):
        return qs
    return qs.filter(author=user)
