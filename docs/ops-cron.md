# Operations: reminder cron

Daily service-reminder SMS is sent by:

```bash
python manage.py send_service_reminders
```

## django-crontab (Linux)

`CRONJOBS` is defined in `config/settings.py` (08:15 daily).

```bash
python manage.py crontab add
python manage.py crontab show
```

## Windows Task Scheduler

Create a daily task that runs:

```bat
cd /d S:\mechanic_hamrah
env\Scripts\python.exe manage.py send_service_reminders
```

## Production checklist (growth / revenue)

- `ZARINPAL_MERCHANT_ID` — real merchant (empty = mock gateway)
- `ZARINPAL_SANDBOX=0` — production ZarinPal
- `KAVENEGAR_API_KEY` — platform invite/reminder SMS
- `ALLOWED_HOSTS` — public domain
- Absolute domain in reverse proxies so invite/public URLs are correct
- Confirm `/sitemap.xml` and `/robots.txt` are reachable
