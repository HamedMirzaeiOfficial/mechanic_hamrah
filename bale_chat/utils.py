import requests
from django.utils import timezone
from .models import RequestLog


MAX_ATTEMPTS = 5     
RETRY_DELAY  = 60     

def _log_request(method, url, headers=None, body=None, status=None, response=None, error=None, success=False, attempts=0):
    return RequestLog.objects.create(
        method=method,
        url=url,
        headers=headers,
        body=body,
        status_code=status,
        response=response,
        error_msg=error,
        success=success,
        attempts=attempts,
        last_attempt=timezone.now(),
    )


def _send_and_log(method, url, *, json=None, data=None, headers=None, **kwargs):
    body = json or data
    try:
        resp = requests.request(method, url, json=json, data=data, headers=headers, timeout=10, **kwargs)
        resp.raise_for_status()

        try:
            resp_data = resp.json()
        except ValueError:
            resp_data = resp.text

        _log_request(
            method=method,
            url=url,
            headers=headers,
            body=body,
            status=resp.status_code,
            response=resp_data,
            success=True,
            attempts=1,
        )
        return resp
    except requests.RequestException as exc:
        err_msg = str(exc)
        
        _log_request(
            method=method,
            url=url,
            headers=headers,
            body=body,
            status=getattr(exc.response, 'status_code', None),
            error=err_msg,
            success=False,
            attempts=1,
        )
        return None