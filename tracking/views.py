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
        )[:5]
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
        order = create_gps_order(self.request.user, form.cleaned_data['product'], form.cleaned_data)
        messages.success(
            self.request,
            f'درخواست خرید ثبت شد (شماره {order.pk}). تیم مکانیک همراه با شما تماس می‌گیرد.',
        )
        return redirect(self.success_url)
