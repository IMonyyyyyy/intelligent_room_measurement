from django.urls import path
from . import views

urlpatterns = [
    path('register/', views.register, name='register'),
    path('login/', views.login, name='login'),
    path('upload/', views.upload_pcd_and_create_task, name='upload'),
    path('task/<uuid:task_id>/', views.get_task_status, name='task-status'),
    path('task/<uuid:task_id>/download/', views.download_dxf, name='download-dxf'),
]
