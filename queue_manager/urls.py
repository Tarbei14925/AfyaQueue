from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('register/', views.register_patient, name='register'),
    path('queue/', views.queue_list, name='queue'),
    path('next/', views.next_patient, name='next_patient'),
    path('next-with-audio/', views.call_next_patient_with_audio, name='next_patient_audio'),
    path('complete/<int:patient_id>/', views.complete_patient, name='complete_patient'),
    
    # Patient ticket routes
    path('ticket/<int:patient_id>/', views.patient_ticket, name='patient_ticket'),
    path('api/queue-status/<int:patient_id>/', views.queue_status_api, name='queue_status_api'),
    
    # Staff URLs
    path('staff/login/', views.staff_login, name='staff_login'),
    path('staff/register/', views.staff_register, name='staff_register'),
    path('staff/dashboard/', views.staff_dashboard, name='staff_dashboard'),
    path('staff/logout/', views.staff_logout, name='staff_logout'),
]