from django.urls import path
from . import views

urlpatterns = [
    # Main Landing
    path('', views.index_view, name='index'),

    # Public Student Auth
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),

    # Admin Portal
    path('admin/login/', views.admin_login_view, name='admin_login'),
    path('admin/faculty/', views.admin_faculty_view, name='admin_faculty'),
    path('admin/faculty/delete/<int:user_id>/', views.admin_delete_faculty_view, name='admin_delete_faculty'),

    # Student Portal & Prediction
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('predict/', views.predict_view, name='predict'),
    path('goal/', views.goal_view, name='goal'),
    path('result/<int:prediction_id>/', views.result_view, name='result'),
    path('history/', views.history_view, name='history'),

    # Faculty Portal
    path('faculty/dashboard/', views.faculty_dashboard_view, name='faculty_dashboard'),
    path('faculty/student/<int:user_id>/', views.faculty_student_detail_view, name='faculty_student_detail'),
    path('faculty/analytics/', views.faculty_analytics_view, name='faculty_analytics'),
    
    # API Endpoints
    path('api/chat/', views.chat_api, name='chat_api'),
    path('api/config/', views.api_config, name='api_config'),
    path('api/simulate/', views.simulate_api, name='simulate_api'),
]
