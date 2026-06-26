from django.urls import path
from .views import *
from .mh_vehicle_views import (
    MyVehiclesView,
    CustomerVehicleCreateView,
    CustomerVehicleUpdateView,
    CustomerVehicleDeleteView,
)
from django.contrib.auth.views import LogoutView
from django.views.generic import TemplateView

app_name = 'accounts'

urlpatterns = [
    path('updated/', user_version_update_view, name='user-version-update'),
    path('login/', LoginView.as_view(), name="login"),
    path('login/sms/', sms_login_view, name="sms-login"),
    path('login/email/', email_login_view, name="email-login"),
    path('login/username-password/', username_password_login_view, name='username-password-login'),
    path('login/sms/verification/<str:phone>/', sms_login_verification_view, name="sms-login-verification"),
    
    # path('signup/', SignUpView.as_view(), name="signup"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("password_change/", PasswordChangeView.as_view(), name="password-change"),

    # --------------------------- Users -----------------------------
    path('me/', ProfileView.as_view(), name="profile"),
    path('me/vehicles/', MyVehiclesView.as_view(), name='my-vehicles'),
    path('me/vehicles/add/', CustomerVehicleCreateView.as_view(), name='my-vehicle-add'),
    path('me/vehicles/<int:pk>/edit/', CustomerVehicleUpdateView.as_view(), name='my-vehicle-edit'),
    path('me/vehicles/<int:pk>/delete/', CustomerVehicleDeleteView.as_view(), name='my-vehicle-delete'),
    path('switch-user/', switch_user_view, name='switch-user'),
    path('', UsersView.as_view(), name="users"),
    path('add/', AddUserView.as_view(), name="add-user"),
    path('<str:username>/', EditUserView.as_view(), name="edit-user"),
    path('<str:username>/delete/', DeleteUserView.as_view(), name="delete-user"),
    path('update-priority-cost/<int:user_id>/', update_user_priority_cost, name="update-priority-cost"),

    # --------------------------- User Verifcations -----------------------------
    path('verification/phone/', phone_verification, name='phone-verification'),
    path('verification/phone/check/', phone_verification_check, name='phone-verification-check'),
    path('verification/email/', email_verification, name='email-verification'),
    path('verification/email/check/', email_verification_check, name='email-verification-check'),
]
