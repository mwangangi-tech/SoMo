from django.urls import path
from . import views

urlpatterns = [
    path('', views.somo_helper, name='somo_helper'),
    path('history/', views.helper_history, name='helper_history'),
    path('query/<int:query_id>/delete/', views.delete_helper_query, name='delete_helper_query'),
]