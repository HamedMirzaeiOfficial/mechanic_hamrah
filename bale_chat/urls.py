from django.urls import path
from .views import webhook, BaleBotDashboardView, SendBroadcastView, SendToUserView

app_name = 'bale_chat'

urlpatterns = [
    path("webhook/", webhook),
    path("dashboard/", BaleBotDashboardView.as_view(), name="dashboard"),
    path("dashboard/send-broadcast/", SendBroadcastView.as_view(), name="send_broadcast"),
    path("dashboard/send-to-user/", SendToUserView.as_view(), name="send_to_user"),
]