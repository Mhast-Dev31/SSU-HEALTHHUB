# core/urls.py
from django.urls import path
from . import views

app_name = 'core'

urlpatterns = [
    path('', views.index, name='index'),
    path('students/<int:pk>/', views.student_detail, name='student_detail'),
    path('records/new/<int:student_id>/', views.record_create, name='record_create'),
    path('students/import/', views.student_import, name='student_import'),   # new import view
]
