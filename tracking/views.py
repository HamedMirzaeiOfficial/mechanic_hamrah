from django.contrib import messages
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views import generic

from workshop.mixins import MhToolsUserMixin
from .forms import GpsOrderForm
from .models import GpsOrder, GpsDevice
from .services import ensure_gps_products, create_gps_order


class GpsIndexView(MhToolsUserMixin, generic.TemplateView):
    template_name = 'tracking/gps_index.html'

    def get_context_data(self, **kwargs):
        from .models import GpsProduct

        ensure_gps_products()
        context = super().get_context_data(**kwargs)
        context['page_title'] = 'ردیاب GPS'
        context['active_nav'] = 'gps'
        context['products'] = GpsProduct.objects.filter(is_active=True)
        context['orders'] = GpsOrder.objects.filter(user=self.request.user)[:5]
        context['devices'] = GpsDevice.objects.filter(owner=self.request.user).select_related(
            'product', 'customer_vehicle', 'workshop_vehicle',
        )[:20]
        return context


class GpsOrderView(MhToolsUserMixin, generic.FormView):
    template_name = 'tracking/gps_order.html'
    form_class = GpsOrderForm
    success_url = reverse_lazy('tools:gps-index')

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def get_context_data(self, **kwargs):
        from .models import GpsProduct

        ensure_gps_products()
        context = super().get_context_data(**kwargs)
        context['page_title'] = 'سفارش ردیاب GPS'
        context['active_nav'] = 'gps'
        context['products'] = GpsProduct.objects.filter(is_active=True)
        return context

    def form_valid(self, form):
        from payments.services import start_payment_for_gps_order

        order = create_gps_order(self.request.user, form.cleaned_data['product'], form.cleaned_data)
        redirect_url, error = start_payment_for_gps_order(self.request, order)
        if error:
            messages.warning(
                self.request,
                f'سفارش #{order.pk} ثبت شد اما شروع پرداخت ممکن نشد: {error}. تیم پشتیبانی پیگیری می‌کند.',
            )
            return redirect(self.success_url)
        return redirect(redirect_url)


class GpsDeviceDetailView(MhToolsUserMixin, generic.DetailView):
    template_name = 'tracking/gps_device_detail.html'
    context_object_name = 'device'

    def get_queryset(self):
        return GpsDevice.objects.filter(owner=self.request.user).select_related(
            'product', 'customer_vehicle', 'workshop_vehicle',
        )

    def get_context_data(self, **kwargs):
        import json

        context = super().get_context_data(**kwargs)
        device = self.object
        context['page_title'] = f'دستگاه {device.imei}'
        context['active_nav'] = 'gps'
        points = list(
            device.telemetry.order_by('-recorded_at')[:100].values(
                'latitude', 'longitude', 'speed_kmh', 'odometer_km', 'recorded_at',
            )
        )
        telemetry = [
            {
                'lat': float(p['latitude']),
                'lng': float(p['longitude']),
                'speed': float(p['speed_kmh']) if p['speed_kmh'] is not None else None,
                'odometer': p['odometer_km'],
                'at': p['recorded_at'].isoformat() if p['recorded_at'] else None,
            }
            for p in reversed(points)
        ]
        context['telemetry_points'] = telemetry
        context['telemetry_points_json'] = json.dumps(telemetry)
        context['has_location'] = (
            device.last_latitude is not None and device.last_longitude is not None
        )
        return context
