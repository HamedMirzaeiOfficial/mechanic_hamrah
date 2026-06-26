import re

PERSIAN_DIGITS = str.maketrans('۰۱۲۳۴۵۶۷۸۹', '0123456789')
ARABIC_DIGITS = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')

PLATE_LETTERS = (
    'ا', 'ب', 'پ', 'ت', 'ث', 'ج', 'چ', 'ح', 'خ', 'د', 'ذ', 'ر', 'ز', 'ژ',
    'س', 'ش', 'ص', 'ض', 'ط', 'ظ', 'ع', 'غ', 'ف', 'ق', 'ک', 'گ', 'ل', 'م',
    'ن', 'و', 'ه', 'ی',
)

PLATE_PATTERN = re.compile(
    r'^(?P<series>\d{2})(?P<letter>[' + ''.join(PLATE_LETTERS) + r'])(?P<mid>\d{3})-(?P<iran>\d{2})$'
)


def to_ascii_digits(value):
    if not value:
        return ''
    return str(value).translate(PERSIAN_DIGITS).translate(ARABIC_DIGITS)


def parse_plate(value):
    if not value:
        return None

    raw = to_ascii_digits(str(value).strip()).replace(' ', '').replace('_', '')
    raw = raw.replace('ي', 'ی').replace('ك', 'ک')

    match = PLATE_PATTERN.match(raw)
    if match:
        return match.groupdict()

    loose = re.match(
        r'^(?P<series>\d{2})(?P<letter>[' + ''.join(PLATE_LETTERS) + r'])(?P<mid>\d{3})(?P<iran>\d{2})$',
        raw,
    )
    if loose:
        return loose.groupdict()

    return None


def format_plate(parts):
    return f"{parts['series']}{parts['letter']}{parts['mid']}-{parts['iran']}"


def normalize_plate(value):
    parts = parse_plate(value)
    if not parts:
        return None, 'پلاک باید به صورت ۱۲ب۳۴۵-۶۷ وارد شود.'
    return format_plate(parts), ''


def plate_parts_or_empty(value):
    return parse_plate(value) or {
        'series': '',
        'letter': '',
        'mid': '',
        'iran': '',
    }
