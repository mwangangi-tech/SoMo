from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.views.generic import TemplateView
from accounts import views as account_views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', TemplateView.as_view(template_name='home.html'), name='home'),
    path('dashboard/', TemplateView.as_view(template_name='dashboard.html'), name='dashboard'),
    
    # App URLs
    path('accounts/', include('accounts.urls')),
    path('text/', include('text_processing.urls')),
    path('media/', include('media_processing.urls')),
    path('docs/', include('document_editor.urls')),
    path('helper/', include('somo_helper.urls')),
 
    path('analytics/', include('analytics.urls')),
    
    # Auth URLs
    path('login/', account_views.user_login, name='login'),
    path('logout/', account_views.user_logout, name='logout'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)