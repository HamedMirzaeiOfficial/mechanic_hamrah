from datetime import date, datetime

from jalali_date import date2jalali, datetime2jalali
from jdatetime import date as jdate


def format_jalali_date(value, fmt='%Y/%m/%d'):
    if value is None or value == '':
        return ''

    if isinstance(value, str):
        value = value.strip()
        if not value:
            return ''
        if value[0:1].isdigit():
            year_part = value.replace('/', '-').split('-')[0]
            try:
                if int(year_part) >= 1300:
                    return value.replace('-', '/')
            except ValueError:
                pass
        try:
            value = datetime.strptime(value[:10], '%Y-%m-%d').date()
        except ValueError:
            return value.replace('-', '/')

    if hasattr(value, 'togregorian'):
        return value.strftime(fmt.replace('%Y', '%Y').replace('%m', '%m').replace('%d', '%d'))

    if isinstance(value, datetime):
        return datetime2jalali(value).strftime(fmt)

    if isinstance(value, date):
        return date2jalali(value).strftime(fmt)

    return str(value).replace('-', '/')


def format_jalali_datetime(value, fmt='%H:%M - %Y/%m/%d'):
    if value is None or value == '':
        return ''
    if isinstance(value, datetime):
        return datetime2jalali(value).strftime(fmt)
    if isinstance(value, date):
        return date2jalali(value).strftime('%Y/%m/%d')
    if hasattr(value, 'hour'):
        return datetime2jalali(value).strftime(fmt)
    return format_jalali_date(value)


def jalali_today_str():
    return jdate.today().strftime('%Y/%m/%d')


def parse_jalali_date(value):
    if not value:
        return None
    try:
        parts = str(value).replace('-', '/').split('/')
        return jdate(int(parts[0]), int(parts[1]), int(parts[2]))
    except (TypeError, ValueError, IndexError):
        return None


def parse_jalali_date_to_gregorian(value):
    parsed = parse_jalali_date(value)
    if parsed is None:
        return None
    return parsed.togregorian()


def parse_filter_date(value):
    if not value:
        return None

    raw = str(value).strip()
    jalali = parse_jalali_date(raw)
    if jalali is not None and int(str(raw).replace('-', '/').split('/')[0]) >= 1300:
        return jalali.togregorian()

    for fmt in ('%Y-%m-%d', '%Y/%m/%d'):
        try:
            return datetime.strptime(raw[:10], fmt).date()
        except ValueError:
            continue
    return None
