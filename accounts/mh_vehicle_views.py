from django.contrib import messages
from django.urls import reverse_lazy
from django.views import generic

from workshop.mixins import CustomerRequiredMixin
from .mh_vehicle_forms import CustomerVehicleForm
from .models import CustomerVehicle


class _CustomerVehicleMixin(CustomerRequiredMixin):
    def get_queryset(self):
        return CustomerVehicle.objects.filter(owner=self.request.user)


class MyVehiclesView(_CustomerVehicleMixin, generic.ListView):
    template_name = 'accounts/my_vehicles.html'
    context_object_name = 'vehicles'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = 'خودروهای من'
        context['active_nav'] = 'vehicles'
        return context


class CustomerVehicleCreateView(CustomerRequiredMixin, generic.CreateView):
    template_name = 'accounts/vehicle_form.html'
    form_class = CustomerVehicleForm
    success_url = reverse_lazy('accounts:my-vehicles')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = 'ثبت خودرو'
        context['active_nav'] = 'vehicles'
        return context

    def form_valid(self, form):
        form.instance.owner = self.request.user
        messages.success(self.request, 'خودرو با موفقیت ثبت شد.')
        return super().form_valid(form)


class CustomerVehicleUpdateView(_CustomerVehicleMixin, generic.UpdateView):
    template_name = 'accounts/vehicle_form.html'
    form_class = CustomerVehicleForm
    success_url = reverse_lazy('accounts:my-vehicles')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = 'ویرایش خودرو'
        context['active_nav'] = 'vehicles'
        return context

    def form_valid(self, form):
        messages.success(self.request, 'اطلاعات خودرو به‌روزرسانی شد.')
        return super().form_valid(form)


class CustomerVehicleDeleteView(_CustomerVehicleMixin, generic.DeleteView):
    success_url = reverse_lazy('accounts:my-vehicles')

    def form_valid(self, form):
        messages.success(self.request, 'خودرو حذف شد.')
        return super().form_valid(form)

    def get(self, request, *args, **kwargs):
        return self.post(request, *args, **kwargs)
