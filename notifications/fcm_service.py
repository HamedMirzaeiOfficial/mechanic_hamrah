import json
import logging
import os

from django.conf import settings

logger = logging.getLogger(__name__)

_firebase_ready = False


def _ensure_firebase():
    global _firebase_ready
    if _firebase_ready:
        return True

    raw = getattr(settings, 'FCM_SERVICE_ACCOUNT_JSON', '') or ''
    if not raw.strip():
        return False

    try:
        import firebase_admin
        from firebase_admin import credentials

        if firebase_admin._apps:
            _firebase_ready = True
            return True

        if raw.strip().startswith('{'):
            cred = credentials.Certificate(json.loads(raw))
        elif os.path.isfile(raw):
            cred = credentials.Certificate(raw)
        else:
            logger.warning('FCM_SERVICE_ACCOUNT_JSON is not a valid path or JSON blob.')
            return False

        firebase_admin.initialize_app(cred)
        _firebase_ready = True
        return True
    except Exception:
        logger.exception('Failed to initialize Firebase Admin SDK')
        return False


def _user_tokens(user):
    from .models import FCMDeviceToken

    if not user or not getattr(user, 'pk', None):
        return []
    return list(
        FCMDeviceToken.objects.filter(user=user, is_active=True).values_list('token', flat=True),
    )


def _deactivate_tokens(tokens):
    from .models import FCMDeviceToken

    if tokens:
        FCMDeviceToken.objects.filter(token__in=tokens).update(is_active=False)


def send_push_to_user(user, *, title, body, data=None):
    tokens = _user_tokens(user)
    if not tokens:
        return {'sent': 0, 'failed': 0, 'skipped': True}

    if not _ensure_firebase():
        logger.info('FCM skipped (not configured). user=%s title=%s', user.pk, title)
        return {'sent': 0, 'failed': len(tokens), 'skipped': True}

    from firebase_admin import messaging

    payload = {key: str(value) for key, value in (data or {}).items()}
    invalid_tokens = []
    sent = 0
    failed = 0

    for chunk_start in range(0, len(tokens), 500):
        chunk = tokens[chunk_start:chunk_start + 500]
        message = messaging.MulticastMessage(
            notification=messaging.Notification(title=title, body=body),
            data=payload,
            tokens=chunk,
            android=messaging.AndroidConfig(priority='high'),
            apns=messaging.APNSConfig(
                payload=messaging.APNSPayload(
                    aps=messaging.Aps(sound='default'),
                ),
            ),
        )
        response = messaging.send_each_for_multicast(message)
        sent += response.success_count
        failed += response.failure_count
        for idx, item in enumerate(response.responses):
            if item.success:
                continue
            exc = item.exception
            code = getattr(exc, 'code', '') or str(exc)
            if 'not-found' in str(code).lower() or 'registration-token-not-registered' in str(code).lower():
                invalid_tokens.append(chunk[idx])

    _deactivate_tokens(invalid_tokens)
    return {'sent': sent, 'failed': failed, 'skipped': False}


def register_device_token(user, token, *, platform='android', device_name=''):
    from .models import FCMDeviceToken

    token = (token or '').strip()
    if not token:
        return None, 'توکن الزامی است.'

    platform = (platform or FCMDeviceToken.PLATFORM_ANDROID).strip().lower()
    if platform not in dict(FCMDeviceToken.PLATFORM_CHOICES):
        platform = FCMDeviceToken.PLATFORM_ANDROID

    existing = FCMDeviceToken.objects.filter(token=token).first()
    if existing:
        existing.user = user
        existing.platform = platform
        existing.device_name = (device_name or '').strip()
        existing.is_active = True
        existing.save(update_fields=['user', 'platform', 'device_name', 'is_active', 'updated_at'])
        return existing, None

    device = FCMDeviceToken.objects.create(
        user=user,
        token=token,
        platform=platform,
        device_name=(device_name or '').strip(),
    )
    return device, None


def unregister_device_token(user, token):
    from .models import FCMDeviceToken

    token = (token or '').strip()
    if not token:
        return False
    updated = FCMDeviceToken.objects.filter(user=user, token=token).update(is_active=False)
    return updated > 0
