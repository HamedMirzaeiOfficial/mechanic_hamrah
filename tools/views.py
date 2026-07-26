from django.http import JsonResponse, StreamingHttpResponse
from django.shortcuts import get_object_or_404, redirect
from django.contrib import messages
from django.urls import reverse_lazy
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
    SymptomAssistantForm,
    ObdGuideForm,
)
from . import services
from . import ai_services
from . import part_services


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


class PartsSearchView(_CalculatorMixin, generic.TemplateView):
    template_name = 'tools/parts_search.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = 'جستجوی قیمت قطعه'
        context['active_nav'] = 'parts-search'
        context['popular_parts'] = part_services.get_popular_parts(limit=10)
        initial_query = self.request.GET.get('q', '').strip()
        context['initial_query'] = initial_query
        if initial_query:
            results, source = part_services.search_parts(initial_query, limit=12)
            context['search_results'] = results
            context['search_source'] = source
        else:
            context['search_results'] = []
            context['search_source'] = None
        slug = self.request.GET.get('part', '').strip()
        if slug:
            context['selected_part'] = part_services.get_part_by_slug(slug)
        else:
            context['selected_part'] = None
        return context


class PartsSearchAjaxView(MhToolsUserMixin, generic.View):
    def get(self, request):
        query = request.GET.get('q', '').strip()
        slug = request.GET.get('slug', '').strip()
        search_id = request.GET.get('sid', '').strip()
        if slug:
            part = part_services.get_part_by_slug(slug, search_id=search_id or None)
            if not part:
                return JsonResponse({'error': 'قطعه یافت نشد.'}, status=404)
            return JsonResponse({'part': part})

        results, source = part_services.search_parts(query, limit=12)
        return JsonResponse({
            'results': results,
            'count': len(results),
            'query': query,
            'source': source or ('torob' if results and results[0].get('torob_live') else 'catalog'),
            'torob_error': source == 'torob_captcha',
        })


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
        from tools.services import get_maintenance_checklist_items
        context['items'] = get_maintenance_checklist_items()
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
        from accounts.models import CustomerVehicle
        from workshop.models import WorkshopAppointment

        context = super().get_context_data(**kwargs)
        context['page_title'] = 'جستجوی کارگاه'
        context['active_nav'] = 'find'
        context['can_review'] = self.request.user.is_verified_customer
        context['can_book'] = self.request.user.is_verified_customer
        context['business_categories'] = services.get_business_categories()
        context['service_types'] = WorkshopAppointment.SERVICE_CHOICES
        if self.request.user.is_verified_customer:
            context['customer_vehicles'] = CustomerVehicle.objects.filter(
                owner=self.request.user,
            ).order_by('-created_at')[:50]
        else:
            context['customer_vehicles'] = []
        return context


class FindWorkshopSearchView(MhToolsUserMixin, generic.View):
    def get(self, request, *args, **kwargs):
        query = request.GET.get('q', '')
        city = request.GET.get('city', '')
        service_type = request.GET.get('service', '')
        sort = request.GET.get('sort', 'rating')
        workshops = services.search_workshops(query, service_type, sort=sort, city=city)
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

        from workshop.services import log_funnel_event
        log_funnel_event(
            'review_submit',
            workshop=workshop,
            user=request.user,
            metadata={'rating': rating},
        )

        workshop.refresh_from_db()
        return JsonResponse({
            'success': True,
            'workshop': services.serialize_workshop(workshop, request.user),
        })


class WorkshopBookAppointmentView(MhToolsUserMixin, generic.View):
    def post(self, request, workshop_id):
        import json
        from workshop.models import Workshop
        from workshop.services import create_customer_appointment, serialize_appointment

        if not request.user.is_verified_customer:
            return JsonResponse({'error': 'فقط مشتریان می‌توانند نوبت رزرو کنند.'}, status=403)

        try:
            body = json.loads(request.body.decode() or '{}')
        except json.JSONDecodeError:
            body = request.POST.dict()

        try:
            workshop = Workshop.objects.get(pk=workshop_id)
        except Workshop.DoesNotExist:
            return JsonResponse({'error': 'کارگاه یافت نشد.'}, status=404)

        appointment, error = create_customer_appointment(request.user, workshop, body)
        if error:
            return JsonResponse({'error': error}, status=400)
        return JsonResponse({
            'success': True,
            'appointment': serialize_appointment(appointment),
            'message': 'درخواست نوبت ثبت شد و در انتظار تأیید کارگاه است.',
        }, status=201)


class MyAppointmentsView(MhToolsUserMixin, generic.TemplateView):
    template_name = 'tools/my_appointments.html'

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_verified_customer:
            messages.error(request, 'این بخش فقط برای مشتریان است.')
            return redirect('tools:index')
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        from workshop.models import WorkshopAppointment
        from workshop.services import serialize_appointment

        context = super().get_context_data(**kwargs)
        context['page_title'] = 'نوبت‌های من'
        context['active_nav'] = 'appointments'
        appointments = WorkshopAppointment.objects.filter(
            customer=self.request.user,
        ).select_related('workshop', 'customer_vehicle')[:50]
        context['appointments'] = appointments
        context['appointment_rows'] = [serialize_appointment(a) for a in appointments]
        return context


class MyAppointmentCancelView(MhToolsUserMixin, generic.View):
    def post(self, request, pk):
        from workshop.models import WorkshopAppointment
        from workshop.sms_services import send_workshop_sms

        if not request.user.is_verified_customer:
            messages.error(request, 'دسترسی مجاز نیست.')
            return redirect('tools:index')

        appointment = get_object_or_404(
            WorkshopAppointment.objects.select_related('workshop'),
            pk=pk,
            customer=request.user,
        )
        if appointment.status not in (
            WorkshopAppointment.STATUS_PENDING,
            WorkshopAppointment.STATUS_CONFIRMED,
        ):
            messages.error(request, 'این نوبت قابل لغو نیست.')
            return redirect('tools:my-appointments')

        appointment.status = WorkshopAppointment.STATUS_CANCELLED
        appointment.save(update_fields=['status', 'updated_at'])

        owner_phone = appointment.workshop.owner.phone if appointment.workshop.owner else appointment.workshop.phone
        if owner_phone:
            message = (
                f'همراه مکانیک — لغو نوبت\n'
                f'مشتری: {request.user.first_name or request.user.phone}\n'
                f'تاریخ: {appointment.preferred_date}'
            )
            send_workshop_sms(
                appointment.workshop, owner_phone, message, subject='mh_appointment_cancelled',
            )

        messages.success(request, 'نوبت لغو شد.')
        return redirect('tools:my-appointments')



class MyServiceBookView(MhToolsUserMixin, generic.TemplateView):
    template_name = 'tools/service_book.html'

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_verified_customer:
            messages.error(request, 'این بخش فقط برای مشتریان است.')
            return redirect('tools:index')
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        from workshop.services import get_customer_service_book

        context = super().get_context_data(**kwargs)
        context['page_title'] = 'دفترچه سرویس'
        context['active_nav'] = 'service_book'
        context['entries'] = get_customer_service_book(self.request.user)
        context['ai_explain'] = kwargs.get('ai_explain')
        context['ai_error'] = kwargs.get('ai_error')
        return context

    def post(self, request, *args, **kwargs):
        action = (request.POST.get('action') or '').strip()
        if action != 'ai_explain':
            return self.get(request, *args, **kwargs)

        rate_key = f'user:{request.user.pk}'
        ok, err = ai_services.check_rate_limit(rate_key)
        if not ok:
            return self.render_to_response(self.get_context_data(ai_error=err))

        from workshop.services import get_customer_service_book
        entries = get_customer_service_book(request.user)
        explanation = ai_services.explain_service_book(
            entries, user=request.user, request=request,
        )
        ai_services.log_ai_event(
            'ai_service_book',
            user=request.user,
            metadata={'vehicles': len(entries), 'source': explanation.get('source')},
        )
        return self.render_to_response(self.get_context_data(ai_explain=explanation))



class SymptomAssistantView(_CalculatorMixin, generic.FormView):
    template_name = 'tools/ai_symptom.html'
    form_class = SymptomAssistantForm

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = 'دستیار علائم خودرو'
        context['active_nav'] = 'ai_symptom'
        context['ai_error'] = kwargs.get('ai_error')
        return context

    def form_valid(self, form):
        rate_key = (
            f'user:{self.request.user.pk}'
            if self.request.user.is_authenticated
            else f'ip:{self.request.META.get("REMOTE_ADDR", "anon")}'
        )
        ok, err = ai_services.check_rate_limit(rate_key)
        if not ok:
            return self.render_to_response(self.get_context_data(form=form, ai_error=err))

        result = ai_services.analyze_symptoms(
            form.cleaned_data['symptom'],
            brand=form.cleaned_data.get('brand') or '',
            model=form.cleaned_data.get('model') or '',
            year=form.cleaned_data.get('year') or '',
            user=self.request.user,
            request=self.request,
        )
        ai_services.log_ai_event(
            'ai_symptom',
            user=self.request.user if self.request.user.is_authenticated else None,
            metadata={
                'urgency': result.get('top_urgency'),
                'source': result.get('source'),
            },
        )
        return self.render_to_response(
            self.get_context_data(form=form, result=result),
        )



class ObdGuideView(_CalculatorMixin, generic.FormView):
    template_name = 'tools/ai_obd_guide.html'
    form_class = ObdGuideForm

    def get_initial(self):
        initial = super().get_initial()
        q = (self.request.GET.get('q') or '').strip()
        if q:
            initial['query'] = q
        return initial


    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = 'راهنمای هوشمند OBD و چراغ هشدار'
        context['active_nav'] = 'ai_obd'
        context['ai_error'] = kwargs.get('ai_error')
        context['sample_codes'] = services.get_obd_codes()[:6]
        context['sample_lights'] = services.get_warning_lights()
        context['auto_query'] = (self.request.GET.get('q') or '').strip()
        context['obd_stream_url'] = reverse_lazy('tools:ai-obd-stream')
        return context


    def form_valid(self, form):
        query = form.cleaned_data['query']
        from urllib.parse import quote
        return redirect(f'{self.request.path}?q={quote(query)}')



class ObdGuideStreamView(MhToolsUserMixin, generic.View):
    """Server-Sent Events stream for live OBD / warning explanations."""

    def get(self, request):
        import json
        import time

        query = (request.GET.get('q') or '').strip()
        form = ObdGuideForm(data={'query': query})
        if not form.is_valid():
            return JsonResponse({'error': 'عبارت جستجو نامعتبر است.'}, status=400)

        rate_key = (
            f'user:{request.user.pk}'
            if request.user.is_authenticated
            else f'ip:{request.META.get("REMOTE_ADDR", "anon")}'
        )
        ok, err = ai_services.check_rate_limit(rate_key)
        if not ok:
            return JsonResponse({'error': err}, status=429)

        cleaned = form.cleaned_data['query']

        def sse(event, payload):
            return f"event: {event}\ndata: {json.dumps(payload, ensure_ascii=False)}\n\n"

        def event_stream():
            yield sse('status', {'message': 'در حال جستجوی کد و چراغ…'})
            time.sleep(0.04)

            result = ai_services.explain_obd_or_warning(cleaned, include_llm=False)
            yield sse('result', result)
            time.sleep(0.04)

            yield sse('status', {'message': 'در حال آماده‌سازی توضیح تکمیلی…'})
            note = ai_services.stream_llm_guide_note(cleaned, result['matches'][:3])
            if note:
                buf = ''
                for ch in note:
                    buf += ch
                    if len(buf) >= 8 or ch in '،.؟! \n':
                        yield sse('llm_chunk', {'text': buf})
                        buf = ''
                        time.sleep(0.018)
                if buf:
                    yield sse('llm_chunk', {'text': buf})
                result['llm_note'] = note
                result['source'] = 'catalog-rag+llm'

            ai_services.log_ai_event(
                'ai_obd',
                user=request.user if request.user.is_authenticated else None,
                metadata={
                    'query': cleaned[:80],
                    'best_key': (result.get('best') or {}).get('key'),
                    'source': result.get('source'),
                    'stream': True,
                },
            )
            yield sse('done', {'source': result.get('source')})

        response = StreamingHttpResponse(event_stream(), content_type='text/event-stream')
        response['Cache-Control'] = 'no-cache'
        response['X-Accel-Buffering'] = 'no'
        return response
