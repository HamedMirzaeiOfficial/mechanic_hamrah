from collections import defaultdict
from datetime import timedelta

from django.db.models import Count, F, Sum
from django.utils import timezone

from main.jalali_utils import format_jalali_date, format_jalali_datetime, parse_filter_date

from .models import Invoice, InvoiceItem, WorkshopExpense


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


def get_accounting_report(workshop, period=PERIOD_MONTH, date_from=None, date_to=None):
    start, end, period_label = resolve_period(period, date_from, date_to)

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

    revenue_paid = _invoice_revenue(invoices_qs, Invoice.STATUS_PAID)
    revenue_pending = _invoice_revenue(invoices_qs, Invoice.STATUS_PENDING)
    expenses_total = expenses_qs.aggregate(total=Sum('amount'))['total'] or 0
    invoice_count = invoices_qs.count()
    expense_count = expenses_qs.count()
    profit = revenue_paid - expenses_total

    daily_map = defaultdict(lambda: {'revenue': 0, 'expenses': 0})
    for row in invoices_qs.filter(status=Invoice.STATUS_PAID).values('created_at__date', 'total_amount'):
        daily_map[row['created_at__date']]['revenue'] += row['total_amount'] or 0
    for row in expenses_qs.values('expense_date', 'amount'):
        daily_map[row['expense_date']]['expenses'] += row['amount'] or 0

    daily_chart = []
    cursor = start
    max_value = 1
    while cursor <= end:
        bucket = daily_map[cursor]
        max_value = max(max_value, bucket['revenue'], bucket['expenses'])
        daily_chart.append({
            'date': cursor.isoformat(),
            'label': format_jalali_date(cursor, '%m/%d'),
            'revenue': bucket['revenue'],
            'expenses': bucket['expenses'],
        })
        cursor += timedelta(days=1)

    for point in daily_chart:
        point['revenue_pct'] = round((point['revenue'] / max_value) * 100, 1)
        point['expenses_pct'] = round((point['expenses'] / max_value) * 100, 1)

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
        .order_by('-total')[:8]
    )

    expenses_by_category = []
    category_labels = dict(WorkshopExpense.CATEGORY_CHOICES)
    for row in expenses_qs.values('category').annotate(total=Sum('amount'), count=Count('id')).order_by('-total'):
        expenses_by_category.append({
            'category': row['category'],
            'label': category_labels.get(row['category'], row['category']),
            'total': row['total'] or 0,
            'count': row['count'] or 0,
        })

    return {
        'period': period,
        'period_label': period_label,
        'date_from': format_jalali_date(start),
        'date_to': format_jalali_date(end),
        'date_from_iso': start.isoformat(),
        'date_to_iso': end.isoformat(),
        'revenue_paid': revenue_paid,
        'revenue_pending': revenue_pending,
        'revenue_total': revenue_paid + revenue_pending,
        'expenses_total': expenses_total,
        'profit': profit,
        'invoice_count': invoice_count,
        'paid_invoice_count': invoices_qs.filter(status=Invoice.STATUS_PAID).count(),
        'pending_invoice_count': invoices_qs.filter(status=Invoice.STATUS_PENDING).count(),
        'expense_count': expense_count,
        'avg_invoice': int(revenue_paid / invoice_count) if invoice_count else 0,
        'top_services': top_services,
        'expenses_by_category': expenses_by_category,
        'daily_chart': daily_chart,
        'recent_invoices': list(
            invoices_qs.select_related('customer', 'vehicle').order_by('-created_at')[:8],
        ),
        'recent_expenses': list(expenses_qs.order_by('-expense_date', '-created_at')[:8]),
    }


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
    payload = {key: value for key, value in report.items() if key not in ('recent_invoices', 'recent_expenses')}
    payload['recent_invoices'] = [serialize_invoice(item) for item in report['recent_invoices']]
    payload['recent_expenses'] = [serialize_expense(item) for item in report['recent_expenses']]
    return payload


def accounting_summary_for_dashboard(workshop):
    report = get_accounting_report(workshop, PERIOD_MONTH)
    today_report = get_accounting_report(workshop, PERIOD_TODAY)
    return {
        'revenue_month': report['revenue_paid'],
        'expenses_month': report['expenses_total'],
        'profit_month': report['profit'],
        'revenue_today_paid': today_report['revenue_paid'],
        'revenue_today_pending': today_report['revenue_pending'],
        'expenses_today': today_report['expenses_total'],
        'pending_receivables': Invoice.objects.filter(
            workshop=workshop, status=Invoice.STATUS_PENDING,
        ).aggregate(total=Sum('total_amount'))['total'] or 0,
    }
