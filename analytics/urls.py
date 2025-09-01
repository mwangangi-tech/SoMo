from django.urls import path
from . import views

urlpatterns = [
    path('dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('users/', views.user_management, name='user_management'),
    path('users/<int:user_id>/toggle/', views.toggle_user_status, name='toggle_user_status'),
    path('features/', views.feature_analytics, name='feature_analytics'),
    path('performance/', views.system_performance, name='system_performance'),
    path('api-usage/', views.api_usage_analytics, name='api_usage_analytics'),
    path('app-usage/', views.app_specific_analytics, name='app_specific_analytics'),
]