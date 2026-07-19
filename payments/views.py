from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views import generic

from .models import Payment
from .services import next_action_for, success_message_for, success_redirect_for, verify_payment


class PaymentCallbackView(generic.View):
    def get(self, request):
        authority = request.GET.get('Authority') or request.GET.get('authority') or ''
        status = (request.GET.get('Status') or request.GET.get('status') or '').upper()

        payment = None
        if authority:
            payment = Payment.objects.filter(authority=authority).first()
        if not payment and request.GET.get('payment_id'):
            payment = Payment.objects.filter(pk=request.GET.get('payment_id')).first()

        if not payment:
            messages.error(request, 'تراکنش یافت نشد.')
            return redirect('/')

        if status and status != 'OK' and payment.gateway != 'mock':
            payment.status = Payment.STATUS_CANCELLED
            payment.save(update_fields=['status', 'updated_at'])
            messages.warning(request, 'پرداخت توسط کاربر لغو شد.')
            return redirect(success_redirect_for(payment))

        ok, message = verify_payment(payment, authority=authority or payment.authority)
        if ok:
            messages.success(request, message)
        else:
            messages.error(request, message)
        return redirect(success_redirect_for(payment))


class MockPayView(LoginRequiredMixin, generic.View):
    """Local mock gateway when ZARINPAL_MERCHANT_ID is empty."""

    def get(self, request, pk):
        payment = get_object_or_404(Payment, pk=pk, user=request.user)
        if payment.status == Payment.STATUS_PAID:
            return redirect(success_redirect_for(payment))
        return render(request, 'payments/mock_pay.html', {
            'payment': payment,
            'page_title': 'پرداخت آزمایشی',
        })

    def post(self, request, pk):
        payment = get_object_or_404(Payment, pk=pk, user=request.user)
        action = request.POST.get('action', 'pay')
        if action == 'cancel':
            payment.status = Payment.STATUS_CANCELLED
            payment.save(update_fields=['status', 'updated_at'])
            messages.warning(request, 'پرداخت لغو شد.')
            return redirect(success_redirect_for(payment))

        ok, message = verify_payment(payment)
        if ok:
            messages.success(request, message)
        else:
            messages.error(request, message)
        return redirect(success_redirect_for(payment))


class PaymentSuccessView(LoginRequiredMixin, generic.DetailView):
    model = Payment
    template_name = 'payments/success.html'
    context_object_name = 'payment'

    def get_queryset(self):
        return Payment.objects.filter(user=self.request.user)

    def get(self, request, *args, **kwargs):
        self.object = self.get_object()
        if self.object.status != Payment.STATUS_PAID:
            messages.warning(request, 'این پرداخت هنوز تأیید نشده است.')
            return redirect(success_redirect_for(self.object))
        return super().get(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        payment = self.object
        action = next_action_for(payment)
        context['page_title'] = 'پرداخت موفق'
        context['success_message'] = success_message_for(payment)
        context['next_hint'] = action.get('hint') or ''
        context['next_title'] = action.get('title') or 'ادامه'
        url_name = action.get('url_name')
        context['next_url'] = reverse(url_name) if url_name else '/'
        return context
