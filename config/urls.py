""" 
    config URL Configuration
        
"""

from django.contrib import admin
from django.urls import include, path
from django.conf import settings
from django.conf.urls.static import static
from django.contrib.auth.views import PasswordResetView
from .views import TestView
from django.views.generic import RedirectView


urlpatterns = [
    path("ckeditor5/", include('django_ckeditor_5.urls'), name="ck_editor_5_upload_file"),
    path('admin/', admin.site.urls),
    path('accounts/', include('accounts.urls', namespace='accounts')),
    path('reports/', include('reports.urls', namespace='reports')),
    path('crm/', include('crm.urls', namespace='crm')),
    path('services/', include('services.urls', namespace='services')),
    path('finance/', include('finance.urls', namespace='finance')),
    path('test/nidra/', TestView.as_view()),
    

    path('work/', include('work.urls', namespace='work')),
    path('blog/', include('blog.urls', namespace='blog')),
    path('notion/', include('notion.urls', namespace='notion')),
    path('board/', include('board.urls', namespace='board')),
    path('', include('main.urls', namespace='main')),
    path('', include('intro.urls', namespace='intro')),
    path('', include('sdo.urls', namespace='sdo')),

    
    # For Reset and Chnage the Users Password
    path('password_reset/', PasswordResetView.as_view(
            html_email_template_name='registration/password_reset_email.html'
        ), name='password_reset'),
    path('', include('django.contrib.auth.urls')),
    
    path('', include('pwa.urls')),

    path('chat/', include('chat.urls')),
    path('', RedirectView.as_view(url='/chat/')),

    path('bale-chat/', include('bale_chat.urls', namespace='bale_chat')),
]

# Development
if bool(settings.DEBUG):
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
