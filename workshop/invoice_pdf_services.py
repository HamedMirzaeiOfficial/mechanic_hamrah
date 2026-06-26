from pathlib import Path

from django.conf import settings

from main.jalali_utils import format_jalali_datetime


def _font_paths():
    base = Path(settings.BASE_DIR) / 'mobile' / 'assets' / 'fonts' / 'shabnam'
    return base / 'Shabnam.ttf', base / 'Shabnam-Bold.ttf'


def build_invoice_pdf(invoice):
    from fpdf import FPDF

    regular, bold = _font_paths()
    workshop = invoice.workshop
    items = list(invoice.items.all())

    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    pdf.add_font('Shabnam', '', str(regular))
    pdf.add_font('Shabnam', 'B', str(bold))
    pdf.set_font('Shabnam', 'B', 16)
    pdf.cell(0, 10, workshop.name, new_x='LMARGIN', new_y='NEXT', align='R')
    pdf.set_font('Shabnam', '', 11)
    if workshop.phone:
        pdf.cell(0, 8, f'تلفن: {workshop.phone}', new_x='LMARGIN', new_y='NEXT', align='R')
    if workshop.address:
        pdf.multi_cell(0, 8, workshop.address, align='R')

    pdf.ln(4)
    pdf.set_font('Shabnam', 'B', 13)
    pdf.cell(0, 10, f'فاکتور {invoice.invoice_number}', new_x='LMARGIN', new_y='NEXT', align='R')
    pdf.set_font('Shabnam', '', 11)
    pdf.cell(0, 8, f'تاریخ: {format_jalali_datetime(invoice.created_at)}', new_x='LMARGIN', new_y='NEXT', align='R')
    pdf.cell(0, 8, f'وضعیت: {invoice.get_status_display()}', new_x='LMARGIN', new_y='NEXT', align='R')
    pdf.ln(2)
    pdf.cell(0, 8, f'مشتری: {invoice.customer.full_name} - {invoice.customer.phone}', new_x='LMARGIN', new_y='NEXT', align='R')
    if invoice.vehicle:
        pdf.cell(
            0, 8,
            f'خودرو: {invoice.vehicle.plate} - {invoice.vehicle.brand} {invoice.vehicle.model}',
            new_x='LMARGIN', new_y='NEXT', align='R',
        )

    pdf.ln(4)
    pdf.set_font('Shabnam', 'B', 11)
    col_w = (190 - 30) / 3
    pdf.cell(30, 8, 'جمع', border=1, align='C')
    pdf.cell(col_w, 8, 'قیمت واحد', border=1, align='C')
    pdf.cell(col_w, 8, 'تعداد', border=1, align='C')
    pdf.cell(col_w, 8, 'شرح', border=1, align='C', new_x='LMARGIN', new_y='NEXT')
    pdf.set_font('Shabnam', '', 10)
    for item in items:
        pdf.cell(30, 8, f'{item.line_total:,}', border=1, align='C')
        pdf.cell(col_w, 8, f'{item.unit_price:,}', border=1, align='C')
        pdf.cell(col_w, 8, str(item.quantity), border=1, align='C')
        pdf.cell(col_w, 8, item.title[:40], border=1, align='R', new_x='LMARGIN', new_y='NEXT')

    pdf.ln(2)
    pdf.set_font('Shabnam', 'B', 12)
    pdf.cell(0, 10, f'جمع کل: {invoice.total_amount:,} تومان', new_x='LMARGIN', new_y='NEXT', align='R')
    if invoice.notes:
        pdf.set_font('Shabnam', '', 10)
        pdf.multi_cell(0, 8, f'توضیحات: {invoice.notes}', align='R')

    return bytes(pdf.output())
