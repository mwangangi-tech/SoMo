from django.urls import path
from . import views

urlpatterns = [
    path('', views.document_list, name='document_list'),
    path('editor/', views.document_editor, name='document_editor'),
    path('editor/<int:doc_id>/', views.document_editor, name='edit_document'),
    path('delete/<int:doc_id>/', views.delete_document, name='delete_document'),
]