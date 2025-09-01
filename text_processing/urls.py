from django.urls import path
from . import views

urlpatterns = [
    path('summarizer/', views.text_summarizer, name='text_summarizer'),
    path('humanizer/', views.ai_humanizer, name='ai_humanizer'),
    path('summary/<int:summary_id>/delete/', views.delete_text_summary, name='delete_text_summary'),
    path('humanization/<int:humanization_id>/delete/', views.delete_ai_humanization, name='delete_ai_humanization'),
]