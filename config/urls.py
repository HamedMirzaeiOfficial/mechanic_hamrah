""" 
    config URL Configuration
        
"""

from django.contrib import admin
from django.urls import include, path
from django.conf import settings
from django.conf.urls.static import static
from django.contrib.auth.views import PasswordResetView
from .views import TestView


urlpatterns = [
    path("ckeditor5/", include('django_ckeditor_5.urls'), name="ck_editor_5_upload_file"),
    path('admin/', admin.site.urls),
    path('auth/', include('accounts.auth_urls', namespace='mh_auth')),
    path('accounts/', include('accounts.urls', namespace='accounts')),
    path('workshop/', include('workshop.urls', namespace='workshop')),
    path('tools/', include('tools.urls', namespace='tools')),
    path('test/nidra/', TestView.as_view()),
    path('api/v1/', include('api.urls', namespace='api')),
    path('blog/', include('blog.urls', namespace='blog')),
    path('', include('main.urls', namespace='main')),
    path('', include('intro.urls', namespace='intro')),

    
    # For Reset and Chnage the Users Password
    path('password_reset/', PasswordResetView.as_view(
            html_email_template_name='registration/password_reset_email.html'
        ), name='password_reset'),
    path('', include('django.contrib.auth.urls')),
    
    path('', include('pwa.urls')),

    path('chat/', include('chat.urls')),

    path('bale-chat/', include('bale_chat.urls', namespace='bale_chat')),
]

# Development
if bool(settings.DEBUG):
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
