from datetime import timedelta
from decimal import Decimal

from django.db import transaction
from django.db.models import Avg, Count, Q
from django.utils import timezone

from main.jalali_utils import format_jalali_date, format_jalali_datetime, parse_jalali_date

from .models import Workshop, Invoice, WorkshopReview, Vehicle, VehicleServicePlan, ServiceReminder, WorkshopAppointment, BusinessCategory


FEATURED_MIN_RATING = Decimal('4.0')
FEATURED_MIN_REVIEWS = 3
FEATURED_DURATION_DAYS = 30


def get_user_workshop(user):
    return Workshop.objects.filter(owner=user).select_related('owner').prefetch_related('categories').first()


def get_active_business_categories():
    return BusinessCategory.objects.filter(is_active=True).order_by('ordering', 'title')


def serialize_workshop_settings(workshop):
    return {
        'id': workshop.pk,
        'name': workshop.name,
        'phone': workshop.phone,
        'city': workshop.city,
        'address': workshop.address,
        'working_hours': workshop.working_hours,
        'category_ids': list(workshop.categories.values_list('pk', flat=True)),
        'categories': [
            serialize_business_category(c)
            for c in workshop.categories.filter(is_active=True).order_by('ordering', 'title')
        ],
    }


def serialize_business_category(category):
    return {
        'id': category.pk,
        'slug': category.slug,
        'title': category.title,
        'icon': category.icon or 'fa-store',
    }


def sync_workshop_legacy_service_type(workshop):
    slugs = set(workshop.categories.filter(is_active=True).values_list('slug', flat=True))
    if slugs == {'oil'}:
        service_type = Workshop.SERVICE_OIL
    elif slugs and slugs <= {'mechanic'}:
        service_type = Workshop.SERVICE_MECHANIC
    else:
        service_type = Workshop.SERVICE_BOTH
    if workshop.service_type != service_type:
        workshop.service_type = service_type
        workshop.save(update_fields=['service_type'])


def ensure_workshop_for_owner(user):
    profile = getattr(user, 'workshop_owner_profile', None)
    if not profile:
        return None

    workshop, created = Workshop.objects.get_or_create(
        owner=user,
        defaults={
            'name': user.first_name or 'کارگاه من',
            'phone': user.phone or profile.phone,
            'address': '',
            'working_hours': '۹ تا ۱۸',
            'service_type': Workshop.SERVICE_BOTH,
        },
    )
    if created:
        default_cats = BusinessCategory.objects.filter(slug__in=('mechanic', 'oil'), is_active=True)
        if default_cats.exists():
            workshop.categories.set(default_cats)
    ensure_workshop_public_slug(workshop)
    return workshop


def ensure_workshop_public_slug(workshop):
    if not workshop or workshop.public_slug:
        return workshop.public_slug if workshop else None

    from django.utils.text import slugify
    import re

    ascii_base = slugify(workshop.name, allow_unicode=False).strip('-')[:40]
    base = ascii_base or f'w{workshop.pk}'
    base = re.sub(r'[^a-zA-Z0-9\-]+', '-', base).strip('-')[:40] or f'w{workshop.pk}'
    candidate = base
    n = 0
    while Workshop.objects.filter(public_slug=candidate).exclude(pk=workshop.pk).exists():
        n += 1
        candidate = f'{base}-{n}'
    workshop.public_slug = candidate
    workshop.save(update_fields=['public_slug'])
    return candidate


def get_onboarding_checklist(workshop):
    if not workshop:
        return {
            'profile': False,
            'customer': False,
            'invoice': False,
            'invite': False,
            'done_count': 0,
            'total': 4,
            'percent': 0,
            'is_complete': False,
            'force_wizard': False,
        }

    profile = bool(
        (workshop.name or '').strip()
        and (workshop.phone or '').strip()
        and (workshop.address or '').strip()
    )
    customer = workshop.customers.exists()
    invoice = workshop.invoices.exists()
    invite = bool(workshop.onboarding_invite_sent) or workshop.sms_logs.filter(
        subject__in=('mh_invite', 'mh_app_invite', 'invite', 'customer_invite'),
        is_sent=True,
    ).exists()
    items = [profile, customer, invoice, invite]
    done = sum(1 for x in items if x)
    is_complete = done >= 4
    if is_complete and not workshop.onboarding_completed:
        workshop.onboarding_completed = True
        workshop.save(update_fields=['onboarding_completed'])
    return {
        'profile': profile,
        'customer': customer,
        'invoice': invoice,
        'invite': invite,
        'done_count': done,
        'total': 4,
        'percent': int((done / 4) * 100),
        'is_complete': is_complete or workshop.onboarding_completed,
        'force_wizard': should_force_onboarding(workshop),
    }


def should_force_onboarding(workshop):
    """
    Only force wizard for brand-new empty workshops in the first 72 hours.
    Older workshops keep a dashboard banner instead of a redirect jail.
    """
    if not workshop or workshop.onboarding_completed:
        return False
    checklist = {
        'customer': workshop.customers.exists(),
        'invoice': workshop.invoices.exists(),
    }
    if checklist['customer'] or checklist['invoice']:
        return False
    age = timezone.now() - workshop.created_at
    return age.total_seconds() < 72 * 3600


def dismiss_onboarding(workshop):
    if not workshop:
        return
    workshop.onboarding_completed = True
    workshop.save(update_fields=['onboarding_completed'])


def make_qr_data_uri(text, box_size=6, border=2):
    import base64
    import io

    import qrcode

    qr = qrcode.QRCode(version=None, box_size=box_size, border=border)
    qr.add_data(text)
    qr.make(fit=True)
    img = qr.make_image(fill_color='#0B1F33', back_color='white')
    buf = io.BytesIO()
    img.save(buf, format='PNG')
    return 'data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode('ascii')


def log_funnel_event(event, *, workshop=None, user=None, metadata=None):
    from .models import GrowthFunnelEvent

    try:
        GrowthFunnelEvent.objects.create(
            event=event,
            workshop=workshop,
            user=user if getattr(user, 'is_authenticated', False) else None,
            metadata=metadata or {},
        )
    except Exception:
        logger = __import__('logging').getLogger(__name__)
        logger.exception('Failed to log funnel event %s', event)


def seed_workshop_sample_data(workshop):
    """Create a demo customer, vehicle, and paid invoice for quick activation."""
    from .models import WorkshopCustomer, Vehicle, Invoice, InvoiceItem

    customer, _ = WorkshopCustomer.objects.get_or_create(
        workshop=workshop,
        phone='09120000000',
        defaults={
            'full_name': 'مشتری نمونه',
            'notes': 'داده نمونه مکانیک همراه — قابل ویرایش یا حذف',
            'is_active': True,
        },
    )
    vehicle, _ = Vehicle.objects.get_or_create(
        customer=customer,
        plate='12ب345-11',
        defaults={
            'brand': 'پژو',
            'model': '۲۰۶',
            'year': 1398,
            'current_km': 85000,
        },
    )
    if not workshop.invoices.filter(customer=customer).exists():
        invoice = Invoice.objects.create(
            workshop=workshop,
            customer=customer,
            vehicle=vehicle,
            invoice_number=generate_invoice_number(workshop),
            status=Invoice.STATUS_PAID,
            total_amount=850000,
            notes='فاکتور نمونه برای شروع کار با پنل',
            share_token=make_share_token(),
        )
        InvoiceItem.objects.create(
            invoice=invoice,
            title='تعویض روغن موتور',
            quantity=1,
            unit_price=650000,
        )
        InvoiceItem.objects.create(
            invoice=invoice,
            title='فیلتر روغن',
            quantity=1,
            unit_price=200000,
        )
    ensure_workshop_public_slug(workshop)
    return customer


def make_share_token():
    import secrets
    return secrets.token_urlsafe(18)


def ensure_invoice_share_token(invoice):
    if invoice.share_token:
        return invoice.share_token
    invoice.share_token = make_share_token()
    invoice.save(update_fields=['share_token'])
    return invoice.share_token


def get_workshop_public_url(workshop, request=None):
    ensure_workshop_public_slug(workshop)
    from django.urls import reverse
    path = reverse('workshop_public', kwargs={'slug': workshop.public_slug})
    if request:
        return request.build_absolute_uri(path)
    return path


def get_invoice_share_url(invoice, request=None):
    token = ensure_invoice_share_token(invoice)
    from django.urls import reverse
    path = reverse('invoice_public', kwargs={'token': token})
    if request:
        return request.build_absolute_uri(path)
    return path


def parse_workshop_invite_ref(ref):
    if not ref:
        return None
    value = str(ref).strip()
    if value.startswith('w') and value[1:].isdigit():
        return int(value[1:])
    if value.isdigit():
        return int(value)
    return None


def apply_workshop_invite_ref(user, ref):
    """
    Link an invited customer user to the workshop from ref=w{pk}.
    Returns (workshop, customer, created).
    """
    from .models import Workshop, WorkshopCustomer

    workshop_id = parse_workshop_invite_ref(ref)
    if not workshop_id or not user:
        return None, None, False

    workshop = Workshop.objects.filter(pk=workshop_id).first()
    if not workshop:
        return None, None, False

    phone = (getattr(user, 'phone', None) or getattr(user, 'username', None) or '').strip()
    if len(phone) != 11 or not phone.startswith('09'):
        return workshop, None, False

    full_name = (user.get_full_name() or user.first_name or '').strip()
    if not full_name:
        full_name = f'مشتری {phone[-4:]}'

    customer, created = WorkshopCustomer.objects.get_or_create(
        workshop=workshop,
        phone=phone,
        defaults={
            'full_name': full_name,
            'is_active': True,
            'notes': 'ثبت از لینک دعوت اپ',
        },
    )
    if not created and full_name and (
        not customer.full_name or customer.full_name.startswith('مشتری ')
    ):
        customer.full_name = full_name
        customer.save(update_fields=['full_name'])

    for vehicle in customer.vehicles.all():
        link_customer_vehicle(vehicle)

    return workshop, customer, created


def workshop_dashboard_stats(workshop):
    today = timezone.localdate()
    invoices_today_qs = Invoice.objects.filter(workshop=workshop, created_at__date=today)
    revenue_today_paid = sum(
        inv.total_amount for inv in invoices_today_qs.filter(status=Invoice.STATUS_PAID)
    )
    revenue_today_pending = sum(
        inv.total_amount for inv in invoices_today_qs.filter(status=Invoice.STATUS_PENDING)
    )
    from .accounting_services import accounting_summary_for_dashboard

    from .sms_services import get_sms_quota_status

    accounting = accounting_summary_for_dashboard(workshop)
    sms_quota = get_sms_quota_status(workshop)
    return {
        'customers_count': workshop.customers.filter(is_active=True).count(),
        'invoices_today': invoices_today_qs.count(),
        'reminders_active': workshop.reminders.filter(is_completed=False).count(),
        'appointments_pending': workshop.appointments.filter(status=WorkshopAppointment.STATUS_PENDING).count(),
        'invoices_paid': workshop.invoices.filter(status=Invoice.STATUS_PAID).count(),
        'invoices_pending': workshop.invoices.filter(status=Invoice.STATUS_PENDING).count(),
        'revenue_today': revenue_today_paid,
        'revenue_today_paid': revenue_today_paid,
        'revenue_today_pending': revenue_today_pending,
        'average_rating': float(workshop.average_rating),
        'review_count': workshop.review_count,
        'is_featured': is_featured_active(workshop),
        'sms_quota': sms_quota,
        **accounting,
    }


def generate_invoice_number(workshop):
    today = timezone.localdate()
    prefix = today.strftime('%Y%m%d')
    last = Invoice.objects.filter(
        workshop=workshop,
        invoice_number__startswith=prefix,
    ).order_by('-invoice_number').first()
    seq = 1
    if last:
        try:
            seq = int(last.invoice_number.rsplit('-', 1)[-1]) + 1
        except (ValueError, IndexError):
            seq = 1
    return f'{prefix}-{seq:03d}'


def save_invoice_with_items(workshop, invoice_form, item_formset):
    with transaction.atomic():
        invoice = invoice_form.save(commit=False)
        invoice.workshop = workshop
        invoice.invoice_number = generate_invoice_number(workshop)
        invoice.total_amount = 0
        if not invoice.share_token:
            invoice.share_token = make_share_token()
        invoice.save()
        item_formset.instance = invoice
        item_formset.save()
        total = sum(item.line_total for item in invoice.items.all())
        invoice.total_amount = total
        invoice.save(update_fields=['total_amount'])
        return invoice


def is_featured_active(workshop):
    if not workshop.is_featured:
        return False
    if workshop.featured_until and workshop.featured_until <= timezone.now():
        return False
    return True


def get_listing_status(workshop):
    rating = Decimal(str(workshop.average_rating or 0))
    eligible = (
        workshop.review_count >= FEATURED_MIN_REVIEWS
        and rating >= FEATURED_MIN_RATING
    )
    featured_active = is_featured_active(workshop)
    return {
        'listing_tier': workshop.listing_tier,
        'is_featured': featured_active,
        'average_rating': float(rating),
        'review_count': workshop.review_count,
        'eligible_for_featured': eligible,
        'min_rating': float(FEATURED_MIN_RATING),
        'min_reviews': FEATURED_MIN_REVIEWS,
        'featured_until': workshop.featured_until.isoformat() if workshop.featured_until else None,
        'rating_progress': min(100, int((float(rating) / float(FEATURED_MIN_RATING)) * 100)) if FEATURED_MIN_RATING else 0,
        'review_progress': min(100, int((workshop.review_count / FEATURED_MIN_REVIEWS) * 100)) if FEATURED_MIN_REVIEWS else 0,
    }


def recalculate_workshop_rating(workshop):
    stats = WorkshopReview.objects.filter(workshop=workshop).aggregate(
        avg=Avg('rating'),
        count=Count('id'),
    )
    workshop.average_rating = stats['avg'] or Decimal('0')
    workshop.review_count = stats['count'] or 0
    workshop.save(update_fields=['average_rating', 'review_count'])
    return workshop


def upgrade_to_featured(workshop):
    status = get_listing_status(workshop)
    if not status['eligible_for_featured']:
        return False, 'برای لیست ویژه حداقل ۳ نظر و امتیاز ۴ از ۵ لازم است.'
    if status['is_featured']:
        return False, 'لیست ویژه شما هم‌اکنون فعال است.'

    workshop.is_featured = True
    workshop.listing_tier = Workshop.TIER_FEATURED
    workshop.featured_until = timezone.now() + timedelta(days=FEATURED_DURATION_DAYS)
    workshop.save(update_fields=['is_featured', 'listing_tier', 'featured_until'])
    return True, None


def submit_workshop_review(workshop, customer_user, rating, comment=''):
    if not getattr(customer_user, 'is_verified_customer', False):
        return None, 'فقط مشتریان تأییدشده می‌توانند نظر بدهند.'

    try:
        rating = int(rating)
    except (TypeError, ValueError):
        return None, 'امتیاز نامعتبر است.'

    if rating < 1 or rating > 5:
        return None, 'امتیاز باید بین ۱ تا ۵ باشد.'

    review, created = WorkshopReview.objects.update_or_create(
        workshop=workshop,
        customer=customer_user,
        defaults={'rating': rating, 'comment': (comment or '').strip()},
    )
    recalculate_workshop_rating(workshop)
    return review, None


def serialize_workshop_review(review):
    return {
        'id': review.pk,
        'rating': review.rating,
        'comment': review.comment,
        'customer_name': review.customer.first_name or review.customer.phone,
        'created_at': review.created_at.isoformat(),
        'created_at_jalali': format_jalali_datetime(review.created_at),
    }


def serialize_invoice(invoice):
    return {
        'id': invoice.pk,
        'invoice_number': invoice.invoice_number,
        'customer_name': invoice.customer.full_name,
        'customer_phone': invoice.customer.phone,
        'vehicle_plate': invoice.vehicle.plate if invoice.vehicle else '',
        'status': invoice.status,
        'status_label': invoice.get_status_display(),
        'total_amount': invoice.total_amount,
        'notes': invoice.notes,
        'created_at': invoice.created_at.isoformat(),
        'created_at_jalali': format_jalali_datetime(invoice.created_at),
        'items': [
            {
                'title': item.title,
                'quantity': item.quantity,
                'unit_price': item.unit_price,
                'line_total': item.line_total,
            }
            for item in invoice.items.all()
        ],
    }


def featured_workshop_filter():
    now = timezone.now()
    return Q(is_featured=True) & (Q(featured_until__isnull=True) | Q(featured_until__gt=now))


def link_customer_vehicle(vehicle):
    from accounts.models import CustomerProfile, CustomerVehicle

    profile = CustomerProfile.objects.filter(
        phone=vehicle.customer.phone, is_verified=True,
    ).select_related('user').first()
    if not profile:
        return None

    customer_vehicle = CustomerVehicle.objects.filter(
        owner=profile.user, plate=vehicle.plate,
    ).first()
    if customer_vehicle:
        vehicle.customer_vehicle = customer_vehicle
        vehicle.save(update_fields=['customer_vehicle'])
    return customer_vehicle


def save_workshop_vehicle(workshop, form):
    vehicle = form.save(commit=False)
    vehicle.save()
    link_customer_vehicle(vehicle)
    return vehicle


def serialize_customer_vehicle(vehicle):
    return {
        'id': vehicle.pk,
        'plate': vehicle.plate,
        'brand': vehicle.brand,
        'model': vehicle.model,
        'year': vehicle.year,
        'fuel_type': vehicle.fuel_type,
        'fuel_label': vehicle.get_fuel_type_display(),
        'current_km': vehicle.current_km,
        'color': vehicle.color,
        'notes': vehicle.notes,
        'is_primary': vehicle.is_primary,
    }


def serialize_service_plan(plan):
    return {
        'id': plan.pk,
        'service_type': plan.service_type,
        'title': plan.display_title,
        'interval_km': plan.interval_km,
        'interval_months': plan.interval_months,
        'last_service_km': plan.last_service_km,
        'last_service_date': format_jalali_date(plan.last_service_date) if plan.last_service_date else None,
        'next_due_km': plan.next_due_km,
        'next_due_date': format_jalali_date(plan.next_due_date) if plan.next_due_date else None,
        'notes': plan.notes,
        'is_active': plan.is_active,
    }


def serialize_workshop_vehicle(vehicle):
    return {
        'id': vehicle.pk,
        'plate': vehicle.plate,
        'brand': vehicle.brand,
        'model': vehicle.model,
        'year': vehicle.year,
        'current_km': vehicle.current_km,
        'customer_id': vehicle.customer_id,
        'customer_name': vehicle.customer.full_name,
        'customer_phone': vehicle.customer.phone,
        'linked_customer_vehicle_id': vehicle.customer_vehicle_id,
        'service_plans': [serialize_service_plan(p) for p in vehicle.service_plans.filter(is_active=True)],
    }




def sync_customer_vehicle_links(user):
    from accounts.models import CustomerProfile, CustomerVehicle

    profile = CustomerProfile.objects.filter(user=user, is_verified=True).first()
    if not profile:
        return 0

    linked = 0
    for customer_vehicle in CustomerVehicle.objects.filter(owner=user):
        updated = Vehicle.objects.filter(
            plate=customer_vehicle.plate,
            customer__phone=profile.phone,
            customer_vehicle__isnull=True,
        ).update(customer_vehicle=customer_vehicle)
        linked += updated
    return linked


def get_customer_service_book(user):
    from accounts.models import CustomerProfile, CustomerVehicle

    sync_customer_vehicle_links(user)
    profile = CustomerProfile.objects.filter(user=user, is_verified=True).first()
    vehicles = CustomerVehicle.objects.filter(owner=user)
    entries = []

    for customer_vehicle in vehicles:
        workshop_records = Vehicle.objects.filter(
            customer_vehicle=customer_vehicle,
        ).select_related('customer', 'customer__workshop').prefetch_related(
            'service_plans', 'invoices__items',
        )

        if not workshop_records.exists() and profile:
            workshop_records = Vehicle.objects.filter(
                plate=customer_vehicle.plate,
                customer__phone=profile.phone,
            ).select_related('customer', 'customer__workshop').prefetch_related(
                'service_plans', 'invoices__items',
            )

        workshops_map = {}
        for record in workshop_records:
            workshop = record.customer.workshop
            bucket = workshops_map.setdefault(workshop.pk, {
                'workshop_id': workshop.pk,
                'workshop_name': workshop.name,
                'workshop_phone': workshop.phone,
                'workshop_address': workshop.address,
                'average_rating': float(workshop.average_rating or 0),
                'vehicles': [],
                'invoices': [],
                'service_plans': [],
            })
            bucket['vehicles'].append(serialize_workshop_vehicle(record))
            for invoice in record.invoices.all().order_by('-created_at')[:20]:
                bucket['invoices'].append(serialize_invoice(invoice))
            for plan in record.service_plans.filter(is_active=True):
                bucket['service_plans'].append(serialize_service_plan(plan))

        entries.append({
            'vehicle': serialize_customer_vehicle(customer_vehicle),
            'workshops': list(workshops_map.values()),
            'has_records': bool(workshops_map),
        })

    return entries


def serialize_workshop_customer(customer):
    return {
        'id': customer.pk,
        'full_name': customer.full_name,
        'phone': customer.phone,
        'notes': customer.notes,
        'is_active': customer.is_active,
        'vehicles_count': customer.vehicles.count(),
        'created_at': customer.created_at.isoformat(),
        'created_at_jalali': format_jalali_datetime(customer.created_at),
    }


def serialize_reminder(reminder):
    return {
        'id': reminder.pk,
        'title': reminder.title,
        'customer_name': reminder.customer.full_name if reminder.customer else '',
        'customer_phone': reminder.customer.phone if reminder.customer else '',
        'vehicle_plate': reminder.vehicle.plate if reminder.vehicle else '',
        'due_date': format_jalali_date(reminder.due_date) if reminder.due_date else None,
        'due_km': reminder.due_km,
        'is_completed': reminder.is_completed,
        'last_notified_at': format_jalali_datetime(reminder.last_notified_at) if reminder.last_notified_at else None,
        'created_at': reminder.created_at.isoformat(),
        'created_at_jalali': format_jalali_datetime(reminder.created_at),
    }


def serialize_appointment(appointment):
    customer_name = appointment.guest_name
    customer_phone = appointment.guest_phone
    if appointment.customer_id:
        customer_name = appointment.customer.first_name or appointment.customer.phone or customer_name
        customer_phone = appointment.customer.phone or customer_phone
    return {
        'id': appointment.pk,
        'workshop_id': appointment.workshop_id,
        'workshop_name': appointment.workshop.name,
        'workshop_phone': appointment.workshop.phone,
        'customer_name': customer_name,
        'customer_phone': customer_phone,
        'is_guest': not bool(appointment.customer_id),
        'vehicle': serialize_customer_vehicle(appointment.customer_vehicle) if appointment.customer_vehicle else None,
        'service_type': appointment.service_type,
        'service_label': appointment.get_service_type_display(),
        'preferred_date': format_jalali_date(appointment.preferred_date),
        'preferred_time': appointment.preferred_time,
        'notes': appointment.notes,
        'workshop_notes': appointment.workshop_notes,
        'status': appointment.status,
        'status_label': appointment.get_status_display(),
        'created_at': appointment.created_at.isoformat(),
        'created_at_jalali': format_jalali_datetime(appointment.created_at),
        'updated_at': appointment.updated_at.isoformat(),
        'updated_at_jalali': format_jalali_datetime(appointment.updated_at),
    }


def create_customer_appointment(user, workshop, data):
    from accounts.models import CustomerVehicle
    from workshop.sms_services import build_appointment_message, send_workshop_sms

    customer_vehicle = None
    vehicle_id = data.get('customer_vehicle_id')
    if vehicle_id:
        customer_vehicle = CustomerVehicle.objects.filter(owner=user, pk=vehicle_id).first()
        if not customer_vehicle:
            return None, 'خودرو یافت نشد.'

    preferred_date = parse_jalali_date(data.get('preferred_date'))
    if not preferred_date:
        return None, 'تاریخ درخواستی الزامی است. مثال: 1404/04/10'

    appointment = WorkshopAppointment.objects.create(
        workshop=workshop,
        customer=user,
        customer_vehicle=customer_vehicle,
        service_type=data.get('service_type', WorkshopAppointment.SERVICE_GENERAL),
        preferred_date=preferred_date,
        preferred_time=(data.get('preferred_time') or '').strip(),
        notes=(data.get('notes') or '').strip(),
    )

    apply_workshop_invite_ref(user, f'w{workshop.pk}')

    if user.phone:
        message = build_appointment_message(appointment, event='created')
        send_workshop_sms(workshop, user.phone, message, subject='mh_appointment', appointment=appointment)

    owner_phone = workshop.owner.phone if workshop.owner else workshop.phone
    if owner_phone:
        owner_message = (
            f'همراه مکانیک — نوبت جدید\n'
            f'مشتری: {user.first_name or user.phone}\n'
            f'خدمت: {appointment.get_service_type_display()}\n'
            f'تاریخ: {appointment.preferred_date}'
        )
        send_workshop_sms(workshop, owner_phone, owner_message, subject='mh_appointment_owner', appointment=appointment)

    from notifications.appointment_push import notify_workshop_new_appointment
    notify_workshop_new_appointment(appointment)

    log_funnel_event(
        'book_request',
        workshop=workshop,
        user=user,
        metadata={'appointment_id': appointment.pk, 'source': data.get('source') or 'app'},
    )

    return appointment, None


def create_guest_appointment(workshop, data):
    """Quick public booking with name + phone (no prior login)."""
    from .models import WorkshopCustomer

    phone = (data.get('phone') or '').strip()
    full_name = (data.get('full_name') or data.get('name') or '').strip()
    if len(phone) != 11 or not phone.startswith('09'):
        return None, 'شماره موبایل معتبر نیست.'
    if len(full_name) < 2:
        return None, 'نام خود را وارد کنید.'

    preferred_date = parse_jalali_date(data.get('preferred_date'))
    if not preferred_date:
        return None, 'تاریخ درخواستی الزامی است. مثال: 1404/04/10'

    WorkshopCustomer.objects.get_or_create(
        workshop=workshop,
        phone=phone,
        defaults={
            'full_name': full_name,
            'is_active': True,
            'notes': 'نوبت سریع از صفحه عمومی',
        },
    )

    appointment = WorkshopAppointment.objects.create(
        workshop=workshop,
        customer=None,
        guest_name=full_name,
        guest_phone=phone,
        service_type=data.get('service_type', WorkshopAppointment.SERVICE_GENERAL),
        preferred_date=preferred_date,
        preferred_time=(data.get('preferred_time') or '').strip(),
        notes=(data.get('notes') or '').strip(),
    )

    from workshop.sms_services import send_workshop_sms
    owner_phone = workshop.owner.phone if workshop.owner else workshop.phone
    if owner_phone:
        owner_message = (
            f'همراه مکانیک — نوبت سریع (مهمان)\n'
            f'مشتری: {full_name}\n'
            f'موبایل: {phone}\n'
            f'خدمت: {appointment.get_service_type_display()}\n'
            f'تاریخ: {appointment.preferred_date}'
        )
        send_workshop_sms(
            workshop, owner_phone, owner_message,
            subject='mh_appointment_owner', appointment=appointment,
        )

    from notifications.appointment_push import notify_workshop_new_appointment
    notify_workshop_new_appointment(appointment)

    log_funnel_event(
        'book_request',
        workshop=workshop,
        user=None,
        metadata={'appointment_id': appointment.pk, 'source': 'public_guest', 'phone': phone},
    )
    return appointment, None


def update_appointment_status(workshop, appointment_id, status, workshop_notes=''):
    from workshop.sms_services import build_appointment_message, send_workshop_sms

    try:
        appointment = WorkshopAppointment.objects.select_related('customer', 'workshop').get(
            pk=appointment_id, workshop=workshop,
        )
    except WorkshopAppointment.DoesNotExist:
        return None, 'نوبت یافت نشد.'

    allowed = {
        WorkshopAppointment.STATUS_CONFIRMED,
        WorkshopAppointment.STATUS_REJECTED,
        WorkshopAppointment.STATUS_COMPLETED,
        WorkshopAppointment.STATUS_CANCELLED,
    }
    if status not in allowed:
        return None, 'وضعیت نامعتبر است.'

    appointment.status = status
    if workshop_notes:
        appointment.workshop_notes = workshop_notes.strip()
    appointment.save(update_fields=['status', 'workshop_notes', 'updated_at'])

    notify_phone = ''
    if appointment.customer_id and appointment.customer.phone:
        notify_phone = appointment.customer.phone
    elif appointment.guest_phone:
        notify_phone = appointment.guest_phone

    if notify_phone:
        event_map = {
            WorkshopAppointment.STATUS_CONFIRMED: 'confirmed',
            WorkshopAppointment.STATUS_REJECTED: 'rejected',
            WorkshopAppointment.STATUS_CANCELLED: 'cancelled',
        }
        event = event_map.get(status)
        if event:
            message = build_appointment_message(appointment, event=event)
            send_workshop_sms(
                workshop, notify_phone, message,
                subject=f'mh_appointment_{event}', appointment=appointment,
            )

    from notifications.appointment_push import appointment_event_for_status, notify_customer_appointment_status
    push_event = appointment_event_for_status(status)
    if push_event and appointment.customer_id:
        notify_customer_appointment_status(appointment, push_event)

    return appointment, None


def get_workshop_appointment_alerts(workshop):
    if not workshop:
        return {
            'appointments_pending_count': 0,
            'pending_appointments': [],
        }

    pending_qs = WorkshopAppointment.objects.filter(
        workshop=workshop,
        status=WorkshopAppointment.STATUS_PENDING,
    ).select_related('customer', 'customer_vehicle').order_by('-created_at')

    return {
        'appointments_pending_count': pending_qs.count(),
        'pending_appointments': list(pending_qs[:5]),
    }


def process_due_reminders():
    from jdatetime import date as jdate
    from workshop.sms_services import build_reminder_message, send_workshop_sms

    today = jdate.today()
    sent_count = 0
    reminders = ServiceReminder.objects.filter(
        is_completed=False,
    ).select_related('workshop', 'customer', 'vehicle')

    for reminder in reminders:
        due = False
        if reminder.due_date and reminder.due_date <= today:
            due = True
        if reminder.vehicle and reminder.due_km and reminder.vehicle.current_km >= reminder.due_km:
            due = True
        if not due:
            continue

        if reminder.last_notified_at:
            if timezone.localdate(reminder.last_notified_at) == timezone.localdate():
                continue

        phone = reminder.customer.phone if reminder.customer else None
        if not phone and reminder.vehicle:
            phone = reminder.vehicle.customer.phone
        if not phone:
            continue

        message = build_reminder_message(reminder, reminder.vehicle)
        sent, _log, _err = send_workshop_sms(
            reminder.workshop, phone, message,
            subject='mh_service_reminder', reminder=reminder,
        )
        if sent:
            reminder.last_notified_at = timezone.now()
            reminder.save(update_fields=['last_notified_at'])
            sent_count += 1

    plans = VehicleServicePlan.objects.filter(
        is_active=True,
        vehicle__customer__workshop__isnull=False,
    ).select_related('vehicle', 'vehicle__customer', 'vehicle__customer__workshop')

    for plan in plans:
        due = False
        if plan.next_due_date and plan.next_due_date <= today:
            due = True
        vehicle = plan.vehicle
        if plan.next_due_km and vehicle.current_km >= plan.next_due_km:
            due = True
        if not due:
            continue

        workshop = vehicle.customer.workshop
        phone = vehicle.customer.phone
        message = (
            f'همراه مکانیک — یادآور سرویس {workshop.name}\n'
            f'{plan.display_title}\n'
            f'خودرو: {vehicle.plate}'
        )
        if plan.next_due_date:
            message += f'\nسررسید: {plan.next_due_date}'
        if plan.next_due_km:
            message += f'\nکیلومتر: {plan.next_due_km:,}'

        sent, _log, _err = send_workshop_sms(workshop, phone, message, subject='mh_plan_reminder')
        if sent:
            sent_count += 1

    return sent_count
