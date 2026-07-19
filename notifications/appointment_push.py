from main.jalali_utils import format_jalali_date

from workshop.models import WorkshopAppointment


def notify_workshop_new_appointment(appointment):
    from notifications.fcm_service import send_push_to_user

    workshop = appointment.workshop
    owner = getattr(workshop, 'owner', None)
    if not owner:
        return

    if appointment.customer_id:
        customer_name = appointment.customer.first_name or appointment.customer.phone
    else:
        customer_name = appointment.guest_name or appointment.guest_phone or 'مهمان'
    date_label = format_jalali_date(appointment.preferred_date)
    service_label = appointment.get_service_type_display()

    send_push_to_user(
        owner,
        title='نوبت جدید',
        body=f'{customer_name} — {service_label} — {date_label}',
        data={
            'type': 'appointment_created',
            'appointment_id': str(appointment.pk),
            'route': '/workshop/appointments',
        },
    )


def notify_customer_appointment_status(appointment, event):
    from notifications.fcm_service import send_push_to_user

    customer = appointment.customer
    if not customer:
        return
    workshop_name = appointment.workshop.name
    date_label = format_jalali_date(appointment.preferred_date)

    titles = {
        'confirmed': 'نوبت تأیید شد',
        'rejected': 'نوبت رد شد',
        'cancelled': 'نوبت لغو شد',
    }
    bodies = {
        'confirmed': f'کارگاه {workshop_name} نوبت {date_label} را تأیید کرد.',
        'rejected': f'کارگاه {workshop_name} درخواست نوبت {date_label} را رد کرد.',
        'cancelled': f'نوبت {date_label} در کارگاه {workshop_name} لغو شد.',
    }

    title = titles.get(event)
    body = bodies.get(event)
    if not title or not body:
        return

    send_push_to_user(
        customer,
        title=title,
        body=body,
        data={
            'type': f'appointment_{event}',
            'appointment_id': str(appointment.pk),
            'route': '/appointments',
        },
    )


def appointment_event_for_status(status):
    return {
        WorkshopAppointment.STATUS_CONFIRMED: 'confirmed',
        WorkshopAppointment.STATUS_REJECTED: 'rejected',
        WorkshopAppointment.STATUS_CANCELLED: 'cancelled',
    }.get(status)
