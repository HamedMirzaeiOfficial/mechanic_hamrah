from datetime import datetime

from django.utils import timezone
from django.utils.dateparse import parse_datetime

from .models import GpsProduct, GpsOrder, GpsDevice, GpsTelemetry

DEFAULT_GPS_PRODUCT = {
    'slug': 'mh-gps-standard',
    'name': 'ردیاب GPS مکانیک همراه',
    'description': 'ردیاب OBD با اتصال به پلتفرم مکانیک همراه برای مشاهده موقعیت، کیلومتر و یادآور سرویس.',
    'price': 2_850_000,
    'monthly_fee': 89_000,
    'features': '\n'.join([
        'نصب ساده روی پورت OBD',
        'موقعیت لحظه‌ای خودرو',
        'ثبت کیلومتر برای یادآور سرویس',
        'دسترسی از اپ و پنل کارگاه',
        'پشتیبانی فنی مکانیک همراه',
    ]),
}


def ensure_gps_products():
    if GpsProduct.objects.exists():
        return
    GpsProduct.objects.create(**DEFAULT_GPS_PRODUCT)


def get_user_vehicle_choices(user):
    from accounts.models import CustomerVehicle
    from workshop.services import get_user_workshop

    customer_vehicles = list(
        CustomerVehicle.objects.filter(owner=user).values_list('pk', 'plate', 'brand', 'model'),
    )
    workshop = get_user_workshop(user)
    workshop_vehicles = []
    if workshop:
        from workshop.models import Vehicle
        workshop_vehicles = list(
            Vehicle.objects.filter(customer__workshop=workshop).values_list(
                'pk', 'plate', 'brand', 'model',
            ),
        )
    return customer_vehicles, workshop_vehicles


def create_gps_order(user, product, cleaned_data):
    total = product.price * cleaned_data['quantity']
    return GpsOrder.objects.create(
        user=user,
        product=product,
        customer_vehicle=cleaned_data.get('customer_vehicle'),
        workshop_vehicle=cleaned_data.get('workshop_vehicle'),
        quantity=cleaned_data['quantity'],
        contact_name=cleaned_data['contact_name'],
        contact_phone=cleaned_data['contact_phone'],
        delivery_address=cleaned_data['delivery_address'],
        notes=cleaned_data.get('notes', ''),
        total_price=total,
    )


def _parse_recorded_at(value):
    if isinstance(value, datetime):
        dt = value
    else:
        dt = parse_datetime(str(value)) if value else None
    if dt is None:
        return timezone.now()
    if timezone.is_naive(dt):
        return timezone.make_aware(dt, timezone.get_current_timezone())
    return dt


def ingest_telemetry(device, payload):
    latitude = payload.get('latitude') or payload.get('lat')
    longitude = payload.get('longitude') or payload.get('lng') or payload.get('lon')
    if latitude is None or longitude is None:
        return None, 'latitude و longitude الزامی است.'

    recorded_at = _parse_recorded_at(payload.get('recorded_at') or payload.get('timestamp'))
    speed = payload.get('speed_kmh') or payload.get('speed')
    heading = payload.get('heading')
    odometer = payload.get('odometer_km') or payload.get('odometer')

    point = GpsTelemetry.objects.create(
        device=device,
        latitude=latitude,
        longitude=longitude,
        speed_kmh=speed,
        heading=heading,
        odometer_km=int(odometer) if odometer is not None else None,
        recorded_at=recorded_at,
        raw_payload=payload if isinstance(payload, dict) else {},
    )

    device.last_latitude = latitude
    device.last_longitude = longitude
    device.last_speed_kmh = speed
    device.last_seen_at = recorded_at
    if odometer is not None:
        device.last_odometer_km = int(odometer)
    if device.status == GpsDevice.STATUS_PENDING:
        device.status = GpsDevice.STATUS_ACTIVE
        device.activated_at = device.activated_at or timezone.now()
    device.save()

    if device.last_odometer_km is not None:
        if device.customer_vehicle_id:
            device.customer_vehicle.current_km = device.last_odometer_km
            device.customer_vehicle.save(update_fields=['current_km', 'updated_at'])
        if device.workshop_vehicle_id:
            device.workshop_vehicle.current_km = device.last_odometer_km
            device.workshop_vehicle.save(update_fields=['current_km'])

    return point, None


def serialize_product(product):
    return {
        'id': product.pk,
        'slug': product.slug,
        'name': product.name,
        'description': product.description,
        'price': product.price,
        'monthly_fee': product.monthly_fee,
        'features': product.feature_list,
    }


def serialize_order(order):
    return {
        'id': order.pk,
        'product': serialize_product(order.product),
        'quantity': order.quantity,
        'status': order.status,
        'status_label': order.get_status_display(),
        'total_price': order.total_price,
        'contact_name': order.contact_name,
        'contact_phone': order.contact_phone,
        'delivery_address': order.delivery_address,
        'vehicle_label': (
            f'{order.customer_vehicle.brand} {order.customer_vehicle.model}'
            if order.customer_vehicle_id else
            f'{order.workshop_vehicle.brand} {order.workshop_vehicle.model}'
            if order.workshop_vehicle_id else ''
        ),
        'created_at': order.created_at.isoformat(),
    }


def serialize_device(device):
    return {
        'id': device.pk,
        'imei': device.imei,
        'serial_number': device.serial_number,
        'status': device.status,
        'status_label': device.get_status_display(),
        'vehicle_label': device.vehicle_label,
        'last_latitude': float(device.last_latitude) if device.last_latitude is not None else None,
        'last_longitude': float(device.last_longitude) if device.last_longitude is not None else None,
        'last_speed_kmh': float(device.last_speed_kmh) if device.last_speed_kmh is not None else None,
        'last_odometer_km': device.last_odometer_km,
        'last_seen_at': device.last_seen_at.isoformat() if device.last_seen_at else None,
        'product': serialize_product(device.product),
    }
