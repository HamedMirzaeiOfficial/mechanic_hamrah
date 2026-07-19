from django.urls import path

from .views import MockPayView, PaymentCallbackView, PaymentSuccessView

app_name = 'payments'

urlpatterns = [
    path('callback/', PaymentCallbackView.as_view(), name='callback'),
    path('mock/<int:pk>/', MockPayView.as_view(), name='mock-pay'),
    path('success/<int:pk>/', PaymentSuccessView.as_view(), name='success'),
]
