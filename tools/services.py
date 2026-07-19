VEHICLE_PRICES = {
    'sedan': {'oil': (850_000, 1_400_000), 'brake': (1_200_000, 2_500_000), 'filter': (350_000, 750_000), 'spark': (600_000, 1_100_000)},
    'suv': {'oil': (1_100_000, 1_800_000), 'brake': (1_800_000, 3_500_000), 'filter': (450_000, 900_000), 'spark': (800_000, 1_400_000)},
    'pickup': {'oil': (1_000_000, 1_600_000), 'brake': (1_500_000, 3_000_000), 'filter': (400_000, 850_000), 'spark': (700_000, 1_200_000)},
    'hatchback': {'oil': (750_000, 1_200_000), 'brake': (1_000_000, 2_200_000), 'filter': (300_000, 650_000), 'spark': (550_000, 1_000_000)},
}

DEFAULT_ONLINE_PRICES = {
    ('sedan', 'oil'): (520_000, 920_000, 280_000, 420_000),
    ('sedan', 'brake'): (850_000, 1_850_000, 350_000, 650_000),
    ('sedan', 'filter'): (220_000, 580_000, 100_000, 170_000),
    ('sedan', 'spark'): (380_000, 750_000, 220_000, 350_000),
    ('hatchback', 'oil'): (480_000, 820_000, 250_000, 380_000),
    ('hatchback', 'brake'): (720_000, 1_650_000, 300_000, 550_000),
    ('hatchback', 'filter'): (190_000, 520_000, 90_000, 150_000),
    ('hatchback', 'spark'): (350_000, 680_000, 200_000, 320_000),
    ('suv', 'oil'): (680_000, 1_150_000, 320_000, 520_000),
    ('suv', 'brake'): (1_250_000, 2_650_000, 450_000, 850_000),
    ('suv', 'filter'): (280_000, 680_000, 120_000, 220_000),
    ('suv', 'spark'): (520_000, 980_000, 280_000, 420_000),
    ('pickup', 'oil'): (620_000, 1_050_000, 300_000, 480_000),
    ('pickup', 'brake'): (1_050_000, 2_350_000, 400_000, 750_000),
    ('pickup', 'filter'): (250_000, 620_000, 110_000, 200_000),
    ('pickup', 'spark'): (450_000, 850_000, 250_000, 380_000),
}

SERVICE_LABELS = {
    'oil': 'تعویض روغن و فیلتر',
    'brake': 'لنت ترمز',
    'filter': 'فیلتر هوا',
    'spark': 'شمع و وایر',
}

VEHICLE_LABELS = {
    'sedan': 'سدان',
    'hatchback': 'هاچ‌بک',
    'suv': 'شاسی‌بلند',
    'pickup': 'وانت / پیکاپ',
}

TIRE_PRESSURE = {
    'sedan': {'front': 32, 'rear': 32},
    'suv': {'front': 35, 'rear': 35},
    'pickup': {'front': 38, 'rear': 42},
    'hatchback': {'front': 32, 'rear': 30},
}


def ensure_online_service_prices():
    from .models import OnlineServicePrice

    if OnlineServicePrice.objects.exists():
        return
    rows = []
    for (vehicle_type, service_type), values in DEFAULT_ONLINE_PRICES.items():
        parts_min, parts_max, labor_min, labor_max = values
        rows.append(OnlineServicePrice(
            vehicle_type=vehicle_type,
            service_type=service_type,
            parts_price_min=parts_min,
            parts_price_max=parts_max,
            labor_price_min=labor_min,
            labor_price_max=labor_max,
            source_name='ترب · دیجی‌کالا · اسنپ‌مارکت',
        ))
    OnlineServicePrice.objects.bulk_create(rows)


def _serialize_online_price(row):
    parts_avg = (row.parts_price_min + row.parts_price_max) // 2
    labor_avg = (row.labor_price_min + row.labor_price_max) // 2
    return {
        'vehicle_type': row.vehicle_type,
        'vehicle_label': row.get_vehicle_type_display(),
        'service_type': row.service_type,
        'service_label': row.get_service_type_display(),
        'parts_low': row.parts_price_min,
        'parts_high': row.parts_price_max,
        'parts_avg': parts_avg,
        'labor_low': row.labor_price_min,
        'labor_high': row.labor_price_max,
        'labor_avg': labor_avg,
        'low': row.total_min,
        'high': row.total_max,
        'avg': row.total_avg,
        'source_name': row.source_name,
        'source_url': row.source_url,
        'updated_at': row.last_synced_at.isoformat() if row.last_synced_at else None,
        'is_online': True,
    }


def get_online_service_prices(vehicle_type=None):
    from .models import OnlineServicePrice

    ensure_online_service_prices()
    qs = OnlineServicePrice.objects.filter(is_active=True)
    if vehicle_type:
        qs = qs.filter(vehicle_type=vehicle_type)
    return [_serialize_online_price(row) for row in qs]


def _estimate_from_static(vehicle_type, service_type):
    prices = VEHICLE_PRICES.get(vehicle_type, VEHICLE_PRICES['sedan'])
    low, high = prices.get(service_type, (500_000, 1_000_000))
    avg = (low + high) // 2
    parts_avg = int(avg * 0.68)
    labor_avg = avg - parts_avg
    return {
        'low': low,
        'high': high,
        'avg': avg,
        'parts_low': int(low * 0.65),
        'parts_high': int(high * 0.72),
        'parts_avg': parts_avg,
        'labor_low': low - int(high * 0.72),
        'labor_high': high - int(low * 0.65),
        'labor_avg': labor_avg,
        'source_name': 'برآورد داخلی',
        'source_url': '',
        'updated_at': None,
        'is_online': False,
        'vehicle_type': vehicle_type,
        'vehicle_label': VEHICLE_LABELS.get(vehicle_type, vehicle_type),
        'service_type': service_type,
        'service_label': SERVICE_LABELS.get(service_type, service_type),
    }


def estimate_service_price(vehicle_type, service_type):
    from .models import OnlineServicePrice

    ensure_online_service_prices()
    row = OnlineServicePrice.objects.filter(
        vehicle_type=vehicle_type,
        service_type=service_type,
        is_active=True,
    ).first()
    if row:
        return _serialize_online_price(row)
    return _estimate_from_static(vehicle_type, service_type)


def calculate_oil_interval(current_km, last_oil_km, interval_km):
    next_km = last_oil_km + interval_km
    remaining = next_km - current_km
    overdue = remaining < 0
    return {
        'next_km': next_km,
        'remaining_km': abs(remaining),
        'overdue': overdue,
        'status': 'overdue' if overdue else ('soon' if remaining <= interval_km * 0.15 else 'ok'),
    }


def get_tire_pressure(vehicle_type, load_heavy=False):
    base = TIRE_PRESSURE.get(vehicle_type, TIRE_PRESSURE['sedan'])
    front = base['front'] + (2 if load_heavy else 0)
    rear = base['rear'] + (4 if load_heavy else 0)
    return {
        'front_psi': front,
        'rear_psi': rear,
        'front_bar': round(front * 0.0689476, 2),
        'rear_bar': round(rear * 0.0689476, 2),
    }


def calculate_fuel_consumption(distance_km, fuel_liters, fuel_price_per_liter):
    if distance_km <= 0 or fuel_liters <= 0:
        return None
    per_100 = (fuel_liters / distance_km) * 100
    total_cost = fuel_liters * fuel_price_per_liter
    cost_per_km = total_cost / distance_km
    return {
        'per_100km': round(per_100, 2),
        'total_cost': int(total_cost),
        'cost_per_km': int(cost_per_km),
    }


WORKSHOP_SERVICE_FILTER = {
    'oil': 'oil',
    'mechanic': 'mechanic',
    'tire': 'tire',
    'electric': 'electric',
    'bodywork': 'bodywork',
    'engine': 'engine',
    'gearbox': 'gearbox',
    'ac': 'ac',
    'exhaust': 'exhaust',
    'parts': 'parts',
}


def search_workshops(query='', service_type='', sort='rating', city=''):
    from django.db.models import Q, Case, When, Value, IntegerField
    from workshop.models import Workshop
    from workshop.services import featured_workshop_filter

    qs = Workshop.objects.select_related('owner').prefetch_related('categories').filter(
        owner__workshop_owner_profile__is_verified=True,
    )

    category_slug = (service_type or '').strip()
    if category_slug in WORKSHOP_SERVICE_FILTER:
        qs = qs.filter(categories__slug=category_slug, categories__is_active=True).distinct()

    city_term = (city or '').strip()
    if city_term:
        qs = qs.filter(Q(city__icontains=city_term) | Q(address__icontains=city_term))

    term = (query or '').strip()
    if term:
        qs = qs.filter(
            Q(name__icontains=term)
            | Q(city__icontains=term)
            | Q(address__icontains=term)
            | Q(phone__icontains=term)
            | Q(working_hours__icontains=term)
        )

    sort_key = (sort or 'rating').strip().lower()
    if sort_key == 'name':
        return qs.order_by('name')[:25]

    if sort_key == 'reviews':
        return qs.order_by('-review_count', '-average_rating', 'name')[:25]

    featured_q = featured_workshop_filter()
    qs = qs.annotate(
        featured_rank=Case(
            When(featured_q, then=Value(1)),
            default=Value(0),
            output_field=IntegerField(),
        ),
    )
    return qs.order_by('-featured_rank', '-average_rating', '-review_count', 'name')[:25]


def serialize_workshop(workshop, user=None):
    from workshop.models import WorkshopReview
    from workshop.services import is_featured_active, serialize_business_category

    my_review = None
    if user and getattr(user, 'is_authenticated', False) and getattr(user, 'is_verified_customer', False):
        review = WorkshopReview.objects.filter(workshop=workshop, customer=user).first()
        if review:
            my_review = {
                'rating': review.rating,
                'comment': review.comment,
            }

    active_categories = [
        serialize_business_category(c)
        for c in workshop.categories.filter(is_active=True).order_by('ordering', 'title')
    ]
    primary = active_categories[0] if active_categories else None

    return {
        'id': workshop.pk,
        'name': workshop.name,
        'phone': workshop.phone,
        'city': workshop.city or '',
        'address': workshop.address,
        'working_hours': workshop.working_hours,
        'service_type': primary['slug'] if primary else workshop.service_type,
        'service_label': workshop.category_labels_display(),
        'categories': active_categories,
        'average_rating': float(workshop.average_rating or 0),
        'review_count': workshop.review_count,
        'is_featured': is_featured_active(workshop),
        'listing_tier': workshop.listing_tier,
        'my_review': my_review,
        'public_slug': workshop.public_slug or '',
    }


def get_business_categories():
    from workshop.services import get_active_business_categories, serialize_business_category
    return [serialize_business_category(c) for c in get_active_business_categories()]


UNIT_CONVERSIONS = {
    'psi_to_bar': {'from': 'PSI', 'to': 'bar', 'factor': 0.0689476},
    'bar_to_psi': {'from': 'bar', 'to': 'PSI', 'factor': 14.5038},
    'km_to_mile': {'from': 'km', 'to': 'mile', 'factor': 0.621371},
    'mile_to_km': {'from': 'mile', 'to': 'km', 'factor': 1.60934},
    'liter_to_gallon': {'from': 'liter', 'to': 'gallon', 'factor': 0.264172},
    'gallon_to_liter': {'from': 'gallon', 'to': 'liter', 'factor': 3.78541},
    'c_to_f': {'from': '°C', 'to': '°F', 'factor': None},
    'f_to_c': {'from': '°F', 'to': '°C', 'factor': None},
}


def convert_unit(conversion_key, value):
    spec = UNIT_CONVERSIONS.get(conversion_key)
    if not spec or value is None:
        return None
    if conversion_key == 'c_to_f':
        result = (value * 9 / 5) + 32
    elif conversion_key == 'f_to_c':
        result = (value - 32) * 5 / 9
    else:
        result = value * spec['factor']
    return {
        'from_label': spec['from'],
        'to_label': spec['to'],
        'input': value,
        'output': round(result, 4),
    }


def calculate_parts_markup(cost, markup_percent, discount_percent=0):
    cost = max(cost, 0)
    markup_percent = max(markup_percent, 0)
    discount_percent = max(min(discount_percent, 100), 0)
    sell_before_discount = cost * (1 + markup_percent / 100)
    sell_price = int(sell_before_discount * (1 - discount_percent / 100))
    profit = sell_price - int(cost)
    margin = round((profit / sell_price) * 100, 1) if sell_price else 0
    return {
        'cost': int(cost),
        'sell_price': sell_price,
        'profit': profit,
        'margin_percent': margin,
    }


def calculate_labor_cost(labor_hours, hourly_rate, parts_total=0, tax_percent=0):
    labor_hours = max(labor_hours, 0)
    hourly_rate = max(hourly_rate, 0)
    parts_total = max(parts_total, 0)
    tax_percent = max(min(tax_percent, 100), 0)
    labor_total = int(labor_hours * hourly_rate)
    subtotal = labor_total + int(parts_total)
    tax_amount = int(subtotal * tax_percent / 100)
    grand_total = subtotal + tax_amount
    return {
        'labor_total': labor_total,
        'parts_total': int(parts_total),
        'subtotal': subtotal,
        'tax_amount': tax_amount,
        'grand_total': grand_total,
    }


def recommend_oil_viscosity(climate, engine_type):
    table = {
        ('cold', 'petrol'): ('5W-30 یا 0W-20', 'در سرما روغن رقیق‌تر برای استارت راحت‌تر'),
        ('mild', 'petrol'): ('10W-40', 'گزینه متداول برای آب‌وهوای معتدل ایران'),
        ('hot', 'petrol'): ('10W-40 یا 15W-40', 'در گرما گرید کمی سنگین‌تر پایداری بهتری دارد'),
        ('cold', 'diesel'): ('5W-30', 'دیزل در سرما به روغن با پاشندگی بهتر نیاز دارد'),
        ('mild', 'diesel'): ('10W-40', 'مناسب دیزل‌های سبک شهری'),
        ('hot', 'diesel'): ('15W-40', 'برای دیزل سنگین و کارکرد طولانی'),
    }
    grade, note = table.get((climate, engine_type), ('10W-40', 'طبق دفترچه سازنده انتخاب کنید'))
    return {'grade': grade, 'note': note}


def get_torque_reference():
    return [
        {'part': 'پیچ چرخ سواری', 'torque': '۸۰–۱۰۰', 'unit': 'Nm'},
        {'part': 'پیچ چرخ شاسی‌بلند', 'torque': '۱۰۰–۱۳۰', 'unit': 'Nm'},
        {'part': 'پیچ واشر کارتل', 'torque': '۲۵–۳۵', 'unit': 'Nm'},
        {'part': 'شمع بنزینی', 'torque': '۱۵–۲۵', 'unit': 'Nm'},
        {'part': 'ترمینال باتری', 'torque': '۵–۸', 'unit': 'Nm'},
        {'part': 'فیلتر روغن (در صورت توصیه)', 'torque': 'دستی + ۳/۴ دور', 'unit': ''},
    ]


def get_obd_codes():
    return [
        {'code': 'P0300', 'title': 'مisfire تصادفی', 'action': 'بررسی شمع، کویل و فشردگی'},
        {'code': 'P0420', 'title': 'کاتالیزور ضعیف', 'action': 'بررسی اگزوز و سنسور اکسیژن'},
        {'code': 'P0171', 'title': 'مخلوط ضعیف', 'action': 'نشتی هوا، سنسور MAF یا فشار سوخت'},
        {'code': 'P0442', 'title': 'نشتی بخار سوخت کوچک', 'action': 'در بخش Evap و در باک بررسی شود'},
        {'code': 'P0128', 'title': 'دمای آب پایین', 'action': 'ترموستات یا سنسور دما'},
        {'code': 'P0500', 'title': 'سنسور سرعت', 'action': 'سنسور یا سیم‌کشی چرخ'},
        {'code': 'P0700', 'title': 'گیربکس اتومات', 'action': 'نیاز به دیاگ تخصصی گیربکس'},
        {'code': 'C0035', 'title': 'سنسور ABS چرخ', 'action': 'سنسور یا حلقه مغناطیسی چرخ'},
    ]


def get_battery_guide():
    return {
        'voltages': [
            {'state': 'سالم (استارت‌زن)', 'range': '۱۲.۶ – ۱۲.۸ ولت'},
            {'state': 'نیاز به شارژ', 'range': '۱۲.۰ – ۱۲.۴ ولت'},
            {'state': 'ضعیف / تعویض', 'range': 'زیر ۱۲ ولت'},
        ],
        'tips': [
            'قبل از تست، چراغ‌ها و بوق را خاموش کنید.',
            'ولتاژ را با موتور خاموش اندازه بگیرید.',
            'در استارت افت ولتاژ زیر ۹.۶ ولت نشانه ضعف باتری است.',
            'ترمینال‌ها را تمیز و محکم ببندید.',
        ],
    }


def get_warning_lights():
    return [
        {'icon': 'oil', 'title': 'روغن موتور', 'severity': 'high', 'action': 'فوراً روغن را چک کنید؛ در صورت چشمک زدن موتور را خاموش کنید.'},
        {'icon': 'engine', 'title': 'چراغ چک انجین', 'severity': 'medium', 'action': 'با دیاگ کد خطا را بخوانید؛ در صورت لرزش شدید سرویس بگیرید.'},
        {'icon': 'battery', 'title': 'باتری / شارژ', 'severity': 'medium', 'action': 'دینام، تسمه و باتری را بررسی کنید.'},
        {'icon': 'brake', 'title': 'ترمز / ABS', 'severity': 'high', 'action': 'سطح روغن ترمز و سیستم ABS را چک کنید.'},
        {'icon': 'temp', 'title': 'دمای آب', 'severity': 'high', 'action': 'در صورت قرمز شدن، موتور را خاموش و خنک کنید.'},
        {'icon': 'tire', 'title': 'فشار باد', 'severity': 'low', 'action': 'فشار تایرها را تنظیم کنید.'},
    ]


MAINTENANCE_CHECKLIST_ITEMS = [
    {'id': 'oil', 'label': 'روغن موتور و فیلتر روغن', 'interval': 'هر ۵۰۰۰–۱۰۰۰۰ کیلومتر'},
    {'id': 'air', 'label': 'فیلتر هوا', 'interval': 'هر ۱۵۰۰۰–۲۰۰۰۰ کیلومتر'},
    {'id': 'cabin', 'label': 'فیلتر کابین', 'interval': 'هر ۱۰۰۰۰–۱۵۰۰۰ کیلومتر'},
    {'id': 'brake', 'label': 'لنت و دیسک ترمز', 'interval': 'هر ۳۰۰۰۰–۵۰۰۰۰ کیلومتر'},
    {'id': 'spark', 'label': 'شمع و وایر', 'interval': 'هر ۳۰۰۰۰–۴۰۰۰۰ کیلومتر'},
    {'id': 'coolant', 'label': 'ضدیخ و مایع رادیاتور', 'interval': 'هر ۲ سال'},
    {'id': 'battery', 'label': 'باتری', 'interval': 'هر ۲–۳ سال'},
    {'id': 'tire', 'label': 'چرخش و بالانس تایر', 'interval': 'هر ۱۰۰۰۰ کیلومتر'},
    {'id': 'belt', 'label': 'تسمه تایم / دینام', 'interval': 'طبق دفترچه سازنده'},
    {'id': 'ac', 'label': 'سرویس کولر', 'interval': 'سالانه'},
]


def get_maintenance_checklist_items():
    return list(MAINTENANCE_CHECKLIST_ITEMS)


def get_tools_api_payload():
    from .catalog import TOOL_CATEGORIES, TOOLS
    return {
        'tools': [{k: v for k, v in t.items() if k != 'url_name'} for t in TOOLS],
        'categories': TOOL_CATEGORIES,
    }
