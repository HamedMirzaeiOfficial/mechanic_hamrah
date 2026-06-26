from django.urls import path

from .mh_auth_views import (
    CustomerLoginView,
    CustomerRegisterView,
    CustomerResendOTPView,
    CustomerVerifyOTPView,
    WorkshopLoginView,
    WorkshopRegisterView,
    WorkshopResendOTPView,
    WorkshopVerifyOTPView,
)

app_name = 'mh_auth'

urlpatterns = [
    path('customer/register/', CustomerRegisterView.as_view(), name='customer-register'),
    path('customer/login/', CustomerLoginView.as_view(), name='customer-login'),
    path('customer/verify/', CustomerVerifyOTPView.as_view(), name='customer-verify'),
    path('customer/resend-otp/', CustomerResendOTPView.as_view(), name='customer-resend-otp'),

    path('workshop/register/', WorkshopRegisterView.as_view(), name='workshop-register'),
    path('workshop/login/', WorkshopLoginView.as_view(), name='workshop-login'),
    path('workshop/verify/', WorkshopVerifyOTPView.as_view(), name='workshop-verify'),
    path('workshop/resend-otp/', WorkshopResendOTPView.as_view(), name='workshop-resend-otp'),
]
