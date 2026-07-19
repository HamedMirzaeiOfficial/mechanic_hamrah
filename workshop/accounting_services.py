from collections import defaultdict
from datetime import timedelta

from django.db.models import Count, F, Sum
from django.utils import timezone

from main.jalali_utils import format_jalali_date, format_jalali_datetime, parse_filter_date, to_persian_digits

from .models import Invoice, InvoiceItem, WorkshopAppointment, WorkshopExpense


PERIOD_TODAY = 'today'
PERIOD_WEEK = 'week'
PERIOD_MONTH = 'month'
PERIOD_YEAR = 'year'
PERIOD_CUSTOM = 'custom'

PERIOD_LABELS = {
    PERIOD_TODAY: 'امروز',
    PERIOD_WEEK: '۷ روز اخیر',
    PERIOD_MONTH: 'این ماه',
    PERIOD_YEAR: 'امسال',
    PERIOD_CUSTOM: 'بازه دلخواه',
}


def resolve_period(period, date_from=None, date_to=None):
    today = timezone.localdate()
    period = (period or PERIOD_MONTH).strip().lower()

    if period == PERIOD_TODAY:
        return today, today, PERIOD_LABELS[PERIOD_TODAY]
    if period == PERIOD_WEEK:
        return today - timedelta(days=6), today, PERIOD_LABELS[PERIOD_WEEK]
    if period == PERIOD_YEAR:
        return today.replace(month=1, day=1), today, PERIOD_LABELS[PERIOD_YEAR]
    if period == PERIOD_CUSTOM and date_from and date_to:
        start = parse_filter_date(date_from)
        end = parse_filter_date(date_to)
        if not start or not end:
            start = today.replace(day=1)
            end = today
        if start > end:
            start, end = end, start
        return start, end, f'{format_jalali_date(start)} تا {format_jalali_date(end)}'

    start = today.replace(day=1)
    return start, today, PERIOD_LABELS[PERIOD_MONTH]


def _invoice_revenue(qs, status=None):
    filtered = qs.filter(status=status) if status else qs
    return filtered.aggregate(total=Sum('total_amount'))['total'] or 0


def _pct_change(current, previous):
    if previous in (None, 0):
        if not current:
            return 0
        return 100
    return round(((current - previous) / abs(previous)) * 100, 1)


def _chart_granularity(start, end):
    days = (end - start).days + 1
    if days <= 14:
        return 'day'
    if days <= 90:
        return 'week'
    return 'month'


def _bucket_key(day, granularity):
    if granularity == 'day':
        return day
    if granularity == 'week':
        return day - timedelta(days=day.weekday())
    return day.replace(day=1)


def _bucket_label(key, granularity):
    if granularity == 'day':
        return format_jalali_date(key, '%m/%d')
    if granularity == 'week':
        return f'هفته {format_jalali_date(key, "%m/%d")}'
    return format_jalali_date(key, '%Y/%m')


def _build_chart(daily_map, start, end):
    granularity = _chart_granularity(start, end)
    buckets = defaultdict(lambda: {'revenue': 0, 'expenses': 0})

    cursor = start
    while cursor <= end:
        key = _bucket_key(cursor, granularity)
        src = daily_map[cursor]
        buckets[key]['revenue'] += src['revenue']
        buckets[key]['expenses'] += src['expenses']
        cursor += timedelta(days=1)

    keys = sorted(buckets.keys())
    max_value = 1
    chart = []
    for key in keys:
        bucket = buckets[key]
        max_value = max(max_value, bucket['revenue'], bucket['expenses'])
        chart.append({
            'date': key.isoformat(),
            'label': _bucket_label(key, granularity),
            'revenue': bucket['revenue'],
            'expenses': bucket['expenses'],
            'profit': bucket['revenue'] - bucket['expenses'],
        })

    for point in chart:
        point['revenue_pct'] = round((point['revenue'] / max_value) * 100, 1) if max_value else 0
        point['expenses_pct'] = round((point['expenses'] / max_value) * 100, 1) if max_value else 0
        point['profit_pct'] = round((max(point['profit'], 0) / max_value) * 100, 1) if max_value else 0

    granularity_labels = {'day': 'روزانه', 'week': 'هفتگی', 'month': 'ماهانه'}
    return chart, granularity_labels[granularity]


def _receivables_aging(workshop, as_of=None):
    as_of = as_of or timezone.localdate()
    pending = Invoice.objects.filter(
        workshop=workshop,
        status=Invoice.STATUS_PENDING,
    ).select_related('customer')

    buckets = {
        'current': {'label': '۰ تا ۷ روز', 'count': 0, 'total': 0, 'invoices': []},
        'warm': {'label': '۸ تا ۳۰ روز', 'count': 0, 'total': 0, 'invoices': []},
        'overdue': {'label': 'بیش از ۳۰ روز', 'count': 0, 'total': 0, 'invoices': []},
    }

    debtors_map = defaultdict(lambda: {'total': 0, 'count': 0, 'name': '', 'phone': '', 'oldest_days': 0})

    for invoice in pending:
        age = (as_of - invoice.created_at.date()).days
        amount = invoice.total_amount or 0
        if age <= 7:
            key = 'current'
        elif age <= 30:
            key = 'warm'
        else:
            key = 'overdue'
        buckets[key]['count'] += 1
        buckets[key]['total'] += amount
        if len(buckets[key]['invoices']) < 5:
            buckets[key]['invoices'].append(invoice)

        debtor = debtors_map[invoice.customer_id]
        debtor['total'] += amount
        debtor['count'] += 1
        debtor['name'] = invoice.customer.full_name or invoice.customer.phone or '—'
        debtor['phone'] = invoice.customer.phone or ''
        debtor['oldest_days'] = max(debtor['oldest_days'], age)

    total_pending = sum(b['total'] for b in buckets.values())
    aging = []
    for key, bucket in buckets.items():
        aging.append({
            'key': key,
            'label': bucket['label'],
            'count': bucket['count'],
            'total': bucket['total'],
            'pct': round((bucket['total'] / total_pending) * 100, 1) if total_pending else 0,
            'invoices': bucket['invoices'],
        })

    debtors = sorted(debtors_map.values(), key=lambda row: row['total'], reverse=True)[:8]
    return aging, debtors, total_pending


def _expenses_by_payment(expenses_qs, expenses_total):
    labels = dict(WorkshopExpense.PAYMENT_CHOICES)
    rows = []
    for row in expenses_qs.values('payment_method').annotate(total=Sum('amount'), count=Count('id')).order_by('-total'):
        total = row['total'] or 0
        rows.append({
            'method': row['payment_method'],
            'label': labels.get(row['payment_method'], row['payment_method']),
            'total': total,
            'count': row['count'] or 0,
            'pct': round((total / expenses_total) * 100, 1) if expenses_total else 0,
        })
    return rows


def _monthly_trend(workshop, months=6):
    today = timezone.localdate()
    points = []
    cursor = today.replace(day=1)
    for _ in range(months):
        if cursor.month == 12:
            month_end = cursor.replace(year=cursor.year + 1, month=1, day=1) - timedelta(days=1)
        else:
            month_end = cursor.replace(month=cursor.month + 1, day=1) - timedelta(days=1)
        month_end = min(month_end, today)

        revenue = Invoice.objects.filter(
            workshop=workshop,
            status=Invoice.STATUS_PAID,
            created_at__date__gte=cursor,
            created_at__date__lte=month_end,
        ).aggregate(total=Sum('total_amount'))['total'] or 0
        expenses = WorkshopExpense.objects.filter(
            workshop=workshop,
            expense_date__gte=cursor,
            expense_date__lte=month_end,
        ).aggregate(total=Sum('amount'))['total'] or 0
        profit = revenue - expenses
        points.append({
            'month': cursor.isoformat(),
            'label': format_jalali_date(cursor, '%Y/%m'),
            'revenue': revenue,
            'expenses': expenses,
            'profit': profit,
        })
        if cursor.month == 1:
            cursor = cursor.replace(year=cursor.year - 1, month=12)
        else:
            cursor = cursor.replace(month=cursor.month - 1)

    points.reverse()
    max_value = max((max(p['revenue'], p['expenses'], abs(p['profit'])) for p in points), default=1) or 1
    for point in points:
        point['revenue_pct'] = round((point['revenue'] / max_value) * 100, 1)
        point['expenses_pct'] = round((point['expenses'] / max_value) * 100, 1)
        point['profit_pct'] = round((max(point['profit'], 0) / max_value) * 100, 1)
    return points


def _build_insights(report):
    insights = []
    if report['profit'] < 0:
        loss_text = to_persian_digits(f'{report["profit"]:,}')
        insights.append({
            'tone': 'danger',
            'icon': 'fa-triangle-exclamation',
            'text': f'در این بازه زیان {loss_text} تومان ثبت شده؛ هزینه‌ها از درآمد پرداخت‌شده بیشتر است.',
        })
    elif report['margin_pct'] >= 30:
        insights.append({
            'tone': 'success',
            'icon': 'fa-thumbs-up',
            'text': f'حاشیه سود {to_persian_digits(report["margin_pct"])}٪ مطلوب است.',
        })

    if report['expenses_by_category']:
        top = report['expenses_by_category'][0]
        if top['pct'] >= 40:
            insights.append({
                'tone': 'warning',
                'icon': 'fa-chart-pie',
                'text': f'بیشترین سهم هزینه مربوط به «{top["label"]}» با {to_persian_digits(top["pct"])}٪ است.',
            })

    aging = report.get('receivables_aging') or []
    overdue = next((row for row in aging if row['key'] == 'overdue'), None)
    if overdue and overdue['total']:
        overdue_total = to_persian_digits(f'{overdue["total"]:,}')
        insights.append({
            'tone': 'warning',
            'icon': 'fa-clock',
            'text': f'{to_persian_digits(overdue["count"])} فاکتور بیش از ۳۰ روز معوق ({overdue_total} تومان).',
        })

    revenue_change = report['comparison']['revenue_change']
    if revenue_change <= -15:
        insights.append({
            'tone': 'danger',
            'icon': 'fa-arrow-trend-down',
            'text': f'درآمد نسبت به دوره قبل {to_persian_digits(abs(revenue_change))}٪ کاهش یافته.',
        })
    elif revenue_change >= 15:
        insights.append({
            'tone': 'success',
            'icon': 'fa-arrow-trend-up',
            'text': f'درآمد نسبت به دوره قبل {to_persian_digits(revenue_change)}٪ رشد داشته.',
        })

    if not insights:
        insights.append({
            'tone': 'info',
            'icon': 'fa-circle-info',
            'text': 'وضعیت حسابداری در این بازه پایدار است؛ برای جزئیات بیشتر گزارش کامل را ببینید.',
        })
    return insights[:4]


def get_accounting_report(workshop, period=PERIOD_MONTH, date_from=None, date_to=None):
    start, end, period_label = resolve_period(period, date_from, date_to)
    span_days = (end - start).days + 1
    prev_end = start - timedelta(days=1)
    prev_start = prev_end - timedelta(days=span_days - 1)

    invoices_qs = Invoice.objects.filter(
        workshop=workshop,
        created_at__date__gte=start,
        created_at__date__lte=end,
    )
    expenses_qs = WorkshopExpense.objects.filter(
        workshop=workshop,
        expense_date__gte=start,
        expense_date__lte=end,
    )
    prev_invoices = Invoice.objects.filter(
        workshop=workshop,
        created_at__date__gte=prev_start,
        created_at__date__lte=prev_end,
        status=Invoice.STATUS_PAID,
    )
    prev_expenses = WorkshopExpense.objects.filter(
        workshop=workshop,
        expense_date__gte=prev_start,
        expense_date__lte=prev_end,
    )

    revenue_paid = _invoice_revenue(invoices_qs, Invoice.STATUS_PAID)
    revenue_pending = _invoice_revenue(invoices_qs, Invoice.STATUS_PENDING)
    expenses_total = expenses_qs.aggregate(total=Sum('amount'))['total'] or 0
    invoice_count = invoices_qs.count()
    paid_invoice_count = invoices_qs.filter(status=Invoice.STATUS_PAID).count()
    pending_invoice_count = invoices_qs.filter(status=Invoice.STATUS_PENDING).count()
    expense_count = expenses_qs.count()
    profit = revenue_paid - expenses_total
    margin_pct = round((profit / revenue_paid) * 100, 1) if revenue_paid else 0
    avg_invoice = int(revenue_paid / paid_invoice_count) if paid_invoice_count else 0
    collection_rate = round((paid_invoice_count / invoice_count) * 100, 1) if invoice_count else 0
    cash_net = revenue_paid - expenses_total

    prev_revenue = prev_invoices.aggregate(total=Sum('total_amount'))['total'] or 0
    prev_expenses_total = prev_expenses.aggregate(total=Sum('amount'))['total'] or 0
    prev_profit = prev_revenue - prev_expenses_total

    daily_map = defaultdict(lambda: {'revenue': 0, 'expenses': 0})
    for row in invoices_qs.filter(status=Invoice.STATUS_PAID).values('created_at__date', 'total_amount'):
        daily_map[row['created_at__date']]['revenue'] += row['total_amount'] or 0
    for row in expenses_qs.values('expense_date', 'amount'):
        daily_map[row['expense_date']]['expenses'] += row['amount'] or 0

    daily_chart, chart_granularity = _build_chart(daily_map, start, end)

    top_services = list(
        InvoiceItem.objects.filter(
            invoice__workshop=workshop,
            invoice__status=Invoice.STATUS_PAID,
            invoice__created_at__date__gte=start,
            invoice__created_at__date__lte=end,
        )
        .values('title')
        .annotate(
            total=Sum(F('quantity') * F('unit_price')),
            count=Count('id'),
        )
        .order_by('-total')[:10]
    )
    services_max = max((row['total'] or 0 for row in top_services), default=1) or 1
    for row in top_services:
        row['pct'] = round(((row['total'] or 0) / services_max) * 100, 1)

    expenses_by_category = []
    category_labels = dict(WorkshopExpense.CATEGORY_CHOICES)
    for row in expenses_qs.values('category').annotate(total=Sum('amount'), count=Count('id')).order_by('-total'):
        total = row['total'] or 0
        expenses_by_category.append({
            'category': row['category'],
            'label': category_labels.get(row['category'], row['category']),
            'total': total,
            'count': row['count'] or 0,
            'pct': round((total / expenses_total) * 100, 1) if expenses_total else 0,
        })

    expenses_by_payment = _expenses_by_payment(expenses_qs, expenses_total)

    top_customers = list(
        invoices_qs.filter(status=Invoice.STATUS_PAID)
        .values('customer_id', 'customer__full_name', 'customer__phone')
        .annotate(total=Sum('total_amount'), count=Count('id'))
        .order_by('-total')[:8]
    )
    customers_max = max((row['total'] or 0 for row in top_customers), default=1) or 1
    for row in top_customers:
        row['name'] = row['customer__full_name'] or row['customer__phone'] or '—'
        row['pct'] = round(((row['total'] or 0) / customers_max) * 100, 1)

    appointments_qs = WorkshopAppointment.objects.filter(
        workshop=workshop,
        preferred_date__gte=start,
        preferred_date__lte=end,
    )
    appointments_by_status = {
        row['status']: row['count']
        for row in appointments_qs.values('status').annotate(count=Count('id'))
    }
    appointment_stats = {
        'total': appointments_qs.count(),
        'pending': appointments_by_status.get(WorkshopAppointment.STATUS_PENDING, 0),
        'confirmed': appointments_by_status.get(WorkshopAppointment.STATUS_CONFIRMED, 0),
        'completed': appointments_by_status.get(WorkshopAppointment.STATUS_COMPLETED, 0),
        'cancelled': (
            appointments_by_status.get(WorkshopAppointment.STATUS_CANCELLED, 0)
            + appointments_by_status.get(WorkshopAppointment.STATUS_REJECTED, 0)
        ),
    }

    best_day = None
    if daily_chart:
        best = max(daily_chart, key=lambda p: p['revenue'])
        if best['revenue']:
            best_day = best

    receivables_aging, debtors, receivables_total = _receivables_aging(workshop, end)
    monthly_trend = _monthly_trend(workshop, months=6)

    report = {
        'period': period,
        'period_label': period_label,
        'date_from': format_jalali_date(start),
        'date_to': format_jalali_date(end),
        'date_from_iso': start.isoformat(),
        'date_to_iso': end.isoformat(),
        'span_days': span_days,
        'revenue_paid': revenue_paid,
        'revenue_pending': revenue_pending,
        'revenue_total': revenue_paid + revenue_pending,
        'expenses_total': expenses_total,
        'profit': profit,
        'margin_pct': margin_pct,
        'cash_net': cash_net,
        'collection_rate': collection_rate,
        'invoice_count': invoice_count,
        'paid_invoice_count': paid_invoice_count,
        'pending_invoice_count': pending_invoice_count,
        'expense_count': expense_count,
        'avg_invoice': avg_invoice,
        'top_services': top_services,
        'expenses_by_category': expenses_by_category,
        'expenses_by_payment': expenses_by_payment,
        'top_customers': top_customers,
        'appointment_stats': appointment_stats,
        'daily_chart': daily_chart,
        'chart_granularity': chart_granularity,
        'best_day': best_day,
        'receivables_aging': receivables_aging,
        'receivables_total': receivables_total,
        'debtors': debtors,
        'monthly_trend': monthly_trend,
        'comparison': {
            'prev_label': f'{format_jalali_date(prev_start)} تا {format_jalali_date(prev_end)}',
            'revenue_paid': prev_revenue,
            'expenses_total': prev_expenses_total,
            'profit': prev_profit,
            'revenue_change': _pct_change(revenue_paid, prev_revenue),
            'expenses_change': _pct_change(expenses_total, prev_expenses_total),
            'profit_change': _pct_change(profit, prev_profit),
        },
        'recent_invoices': list(
            invoices_qs.select_related('customer', 'vehicle').order_by('-created_at')[:12],
        ),
        'recent_expenses': list(expenses_qs.order_by('-expense_date', '-created_at')[:12]),
        'pending_invoices': list(
            Invoice.objects.filter(workshop=workshop, status=Invoice.STATUS_PENDING)
            .select_related('customer')
            .order_by('created_at')[:10]
        ),
    }
    report['insights'] = _build_insights(report)
    return report



def serialize_expense(expense):
    return {
        'id': expense.pk,
        'title': expense.title,
        'category': expense.category,
        'category_label': expense.get_category_display(),
        'amount': expense.amount,
        'expense_date': format_jalali_date(expense.expense_date),
        'expense_date_iso': expense.expense_date.isoformat(),
        'payment_method': expense.payment_method,
        'payment_label': expense.get_payment_method_display(),
        'vendor': expense.vendor,
        'notes': expense.notes,
        'created_at': expense.created_at.isoformat(),
        'created_at_jalali': format_jalali_datetime(expense.created_at),
    }


def build_accounting_api_payload(workshop, period=PERIOD_MONTH, date_from=None, date_to=None):
    from .services import serialize_invoice

    report = get_accounting_report(workshop, period, date_from, date_to)
    skip = {'recent_invoices', 'recent_expenses', 'pending_invoices'}
    payload = {key: value for key, value in report.items() if key not in skip}
    for bucket in payload.get('receivables_aging', []):
        bucket['invoices'] = [
            {
                'id': inv.pk,
                'invoice_number': inv.invoice_number,
                'total_amount': inv.total_amount,
                'customer': inv.customer.full_name or inv.customer.phone,
            }
            for inv in bucket.get('invoices', [])
        ]
    payload['recent_invoices'] = [serialize_invoice(item) for item in report['recent_invoices']]
    payload['recent_expenses'] = [serialize_expense(item) for item in report['recent_expenses']]
    payload['pending_invoices'] = [serialize_invoice(item) for item in report['pending_invoices']]
    return payload


def accounting_summary_for_dashboard(workshop):
    report = get_accounting_report(workshop, PERIOD_MONTH)
    today_report = get_accounting_report(workshop, PERIOD_TODAY)
    return {
        'revenue_month': report['revenue_paid'],
        'expenses_month': report['expenses_total'],
        'profit_month': report['profit'],
        'margin_pct': report['margin_pct'],
        'cash_net': report['cash_net'],
        'collection_rate': report['collection_rate'],
        'receivables_total': report['receivables_total'],
        'revenue_today_paid': today_report['revenue_paid'],
        'revenue_today_pending': today_report['revenue_pending'],
        'expenses_today': today_report['expenses_total'],
        'pending_receivables': report['receivables_total'],
    }
