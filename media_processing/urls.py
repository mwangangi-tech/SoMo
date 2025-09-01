from django.urls import path
from . import views

urlpatterns = [
    path('summarizer/', views.media_summarizer, name='media_summarizer'),
    path('summary/<int:summary_id>/delete/', views.delete_media_summary, name='delete_media_summary'),
    path('source/<int:source_id>/delete/', views.delete_media_source, name='delete_media_source'),
]