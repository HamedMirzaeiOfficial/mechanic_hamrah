from django.urls import path
from .views import *
from django.views.generic import TemplateView as SocialNetworkTemplateView

app_name = 'main'

urlpatterns = [
    path('dashboard/', DashboardView.as_view(), name="dashboard"),
    path('mobile/more/', MobileMoreToolsView.as_view(), name='mobile-more-tools'),
    path('coins/add-teammate-gift/', add_teammate_gift_view, name="teammate-gift"),
    path('coins/history/', CoinHistoryView.as_view(), name="coins-history"),
    path('gifts/history/', GiftHistoryView.as_view(), name="gifts-history"),
    path('mood/add/today/', AddDailyModdView.as_view(), name="add-daily-mood"),
    path('rewards/', RewardView.as_view(), name="rewards"),
    path('rewards/reqeust/', RewardRequestView.as_view(), name="rewards-request"),
    path('rewards/done/', RewardDoneView.as_view(), name="rewards-done"),
    path('download/', SdoPwaView.as_view(), name='sdo-pwa'),
    path('pwa/install-package/open/', pwa_install_package_open_in_browser, name='pwa-install-package-open-browser'),
    path('pwa/install-package/', pwa_install_package_download, name='pwa-install-package-download'),
    path('versions/', VersionView.as_view(), name='versions'),
    path('demo/social-networks/', SocialNetworkTemplateView.as_view(template_name='main/social_networks/index.html'))
]
