from django.http import JsonResponse
from django.views import generic
from workshop.mixins import MhToolsUserMixin
from .catalog import TOOL_CATEGORIES, TOOLS, get_featured_tools
from .forms import (
    PriceEstimateForm,
    OilIntervalForm,
    TirePressureForm,
    FuelConsumptionForm,
    UnitConverterForm,
    PartsMarkupForm,
    LaborCostForm,
    OilViscosityForm,
)
from . import services


class ToolsIndexView(MhToolsUserMixin, generic.TemplateView):
    template_name = 'tools/index.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = 'ابزارهای مکانیک همراه'
        context['active_nav'] = 'tools'
        context['tool_categories'] = TOOL_CATEGORIES
        context['tools'] = TOOLS
        audience = 'workshop' if self.request.user.is_verified_workshop_owner else 'customer'
        context['featured_tools'] = get_featured_tools(audience)
        return context


class _CalculatorMixin(MhToolsUserMixin):
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.setdefault('active_nav', 'tools')
        return context


class PriceEstimateView(_CalculatorMixin, generic.FormView):
    template_name = 'tools/price_estimate.html'
    form_class = PriceEstimateForm

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = 'تخمین قیمت سرویس'
        context['active_nav'] = 'price'
        context['online_prices'] = services.get_online_service_prices()
        context['vehicle_labels'] = services.VEHICLE_LABELS
        return context

    def form_valid(self, form):
        result = services.estimate_service_price(
            form.cleaned_data['vehicle_type'],
            form.cleaned_data['service_type'],
        )
        context = self.get_context_data(form=form, result=result)
        return self.render_to_response(context)


class OilIntervalView(_CalculatorMixin, generic.FormView):
    template_name = 'tools/oil_interval.html'
    form_class = OilIntervalForm

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = 'محاسبه تعویض روغن'
        context['active_nav'] = 'oil'
        return context

    def form_valid(self, form):
        result = services.calculate_oil_interval(
            form.cleaned_data['current_km'],
            form.cleaned_data['last_oil_km'],
            form.cleaned_data['interval_km'],
        )
        context = self.get_context_data(form=form, result=result)
        return self.render_to_response(context)


class TirePressureView(_CalculatorMixin, generic.FormView):
    template_name = 'tools/tire_pressure.html'
    form_class = TirePressureForm

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = 'فشار باد تایر'
        context['active_nav'] = 'tire'
        return context

    def form_valid(self, form):
        result = services.get_tire_pressure(
            form.cleaned_data['vehicle_type'],
            form.cleaned_data['load_heavy'],
        )
        context = self.get_context_data(form=form, result=result)
        return self.render_to_response(context)


class FuelConsumptionView(_CalculatorMixin, generic.FormView):
    template_name = 'tools/fuel_consumption.html'
    form_class = FuelConsumptionForm

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = 'محاسبه مصرف سوخت'
        context['active_nav'] = 'fuel'
        return context

    def form_valid(self, form):
        result = services.calculate_fuel_consumption(
            form.cleaned_data['distance_km'],
            form.cleaned_data['fuel_liters'],
            form.cleaned_data['fuel_price'],
        )
        context = self.get_context_data(form=form, result=result)
        return self.render_to_response(context)


class UnitConverterView(_CalculatorMixin, generic.FormView):
    template_name = 'tools/unit_converter.html'
    form_class = UnitConverterForm

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = 'مبدل واحدها'
        context['active_nav'] = 'convert'
        return context

    def form_valid(self, form):
        result = services.convert_unit(
            form.cleaned_data['conversion'],
            form.cleaned_data['value'],
        )
        context = self.get_context_data(form=form, result=result)
        return self.render_to_response(context)


class PartsMarkupView(_CalculatorMixin, generic.FormView):
    template_name = 'tools/parts_markup.html'
    form_class = PartsMarkupForm

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = 'قیمت‌گذاری قطعه'
        context['active_nav'] = 'markup'
        return context

    def form_valid(self, form):
        result = services.calculate_parts_markup(
            form.cleaned_data['cost'],
            form.cleaned_data['markup_percent'],
            form.cleaned_data.get('discount_percent') or 0,
        )
        context = self.get_context_data(form=form, result=result)
        return self.render_to_response(context)


class LaborCostView(_CalculatorMixin, generic.FormView):
    template_name = 'tools/labor_cost.html'
    form_class = LaborCostForm

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = 'اجرت و فاکتور'
        context['active_nav'] = 'labor'
        return context

    def form_valid(self, form):
        result = services.calculate_labor_cost(
            form.cleaned_data['labor_hours'],
            form.cleaned_data['hourly_rate'],
            form.cleaned_data.get('parts_total') or 0,
            form.cleaned_data.get('tax_percent') or 0,
        )
        context = self.get_context_data(form=form, result=result)
        return self.render_to_response(context)


class OilViscosityView(_CalculatorMixin, generic.FormView):
    template_name = 'tools/oil_viscosity.html'
    form_class = OilViscosityForm

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = 'راهنمای روغن موتور'
        context['active_nav'] = 'viscosity'
        return context

    def form_valid(self, form):
        result = services.recommend_oil_viscosity(
            form.cleaned_data['climate'],
            form.cleaned_data['engine_type'],
        )
        context = self.get_context_data(form=form, result=result)
        return self.render_to_response(context)


class TorqueGuideView(MhToolsUserMixin, generic.TemplateView):
    template_name = 'tools/torque_guide.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = 'گشتاور پیچ‌ها'
        context['active_nav'] = 'torque'
        context['items'] = services.get_torque_reference()
        return context


class ObdCodesView(MhToolsUserMixin, generic.TemplateView):
    template_name = 'tools/obd_codes.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = 'کدهای خطای OBD'
        context['active_nav'] = 'obd'
        context['codes'] = services.get_obd_codes()
        return context


class BatteryGuideView(MhToolsUserMixin, generic.TemplateView):
    template_name = 'tools/battery_guide.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = 'راهنمای باتری'
        context['active_nav'] = 'battery'
        context['guide'] = services.get_battery_guide()
        return context


class WarningLightsView(MhToolsUserMixin, generic.TemplateView):
    template_name = 'tools/warning_lights.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = 'چراغ‌های هشدار'
        context['active_nav'] = 'warnings'
        context['lights'] = services.get_warning_lights()
        return context


class MaintenanceChecklistView(MhToolsUserMixin, generic.TemplateView):
    template_name = 'tools/maintenance_checklist.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = 'چک‌لیست سرویس دوره‌ای'
        context['active_nav'] = 'checklist'
        context['items'] = [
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
        return context


class ServiceReminderView(MhToolsUserMixin, generic.TemplateView):
    template_name = 'tools/service_reminder.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = 'یادآور سرویس'
        context['active_nav'] = 'reminder'
        return context


class FindWorkshopView(MhToolsUserMixin, generic.TemplateView):
    template_name = 'tools/find_workshop.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = 'جستجوی کارگاه'
        context['active_nav'] = 'find'
        context['can_review'] = self.request.user.is_verified_customer
        context['business_categories'] = services.get_business_categories()
        return context


class FindWorkshopSearchView(MhToolsUserMixin, generic.View):
    def get(self, request, *args, **kwargs):
        query = request.GET.get('q', '')
        service_type = request.GET.get('service', '')
        sort = request.GET.get('sort', 'rating')
        workshops = services.search_workshops(query, service_type, sort=sort)
        results = [services.serialize_workshop(w, request.user) for w in workshops]
        return JsonResponse({'results': results, 'count': len(results)})


class WorkshopReviewView(MhToolsUserMixin, generic.View):
    def post(self, request, workshop_id):
        import json
        from workshop.models import Workshop
        from workshop.services import submit_workshop_review

        if not request.user.is_verified_customer:
            return JsonResponse({'error': 'فقط مشتریان می‌توانند نظر ثبت کنند.'}, status=403)

        try:
            body = json.loads(request.body.decode() or '{}')
        except json.JSONDecodeError:
            body = request.POST

        try:
            rating = int(body.get('rating', 0))
        except (TypeError, ValueError):
            return JsonResponse({'error': 'امتیاز نامعتبر است.'}, status=400)

        comment = body.get('comment', '')
        try:
            workshop = Workshop.objects.get(pk=workshop_id)
        except Workshop.DoesNotExist:
            return JsonResponse({'error': 'کارگاه یافت نشد.'}, status=404)

        _review, error = submit_workshop_review(workshop, request.user, rating, comment)
        if error:
            return JsonResponse({'error': error}, status=400)

        workshop.refresh_from_db()
        return JsonResponse({
            'success': True,
            'workshop': services.serialize_workshop(workshop, request.user),
        })
