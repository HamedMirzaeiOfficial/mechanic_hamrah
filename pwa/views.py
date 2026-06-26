from django.conf import settings
from django.http import HttpResponse, HttpResponseNotFound, JsonResponse
from django.shortcuts import render

from . import app_settings


def service_worker(request):
    response = HttpResponse(open(app_settings.PWA_SERVICE_WORKER_PATH).read(), content_type='application/javascript')
    return response


def manifest(request):
    return render(request, 'manifest.json', {
        setting_name: getattr(app_settings, setting_name)
        for setting_name in dir(app_settings)
        if setting_name.startswith('PWA_')
    }, content_type='application/json')


def offline(request):
    return render(request, "offline.html")


def assetlinks(request):
    """Digital Asset Links for Trusted Web Activity / Play Store domain verification."""
    package = getattr(settings, 'TWA_ANDROID_PACKAGE_NAME', '') or ''
    fingerprints = getattr(settings, 'TWA_ANDROID_SHA256_CERT_FINGERPRINTS', None) or []
    if not package or not fingerprints:
        return HttpResponseNotFound()
    payload = [
        {
            'relation': ['delegate_permission/common.handle_all_urls'],
            'target': {
                'namespace': 'android_app',
                'package_name': package,
                'sha256_cert_fingerprints': list(fingerprints),
            },
        }
    ]
    return JsonResponse(payload, safe=False, json_dumps_params={'ensure_ascii': False})
