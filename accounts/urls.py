from django.contrib.auth import views as auth_views
from django.urls import path

from . import admin_views, views
from .forms import LoginForm

urlpatterns = [
    path('', views.home, name='home'),
    path('register/student/', views.register_student, name='register_student'),
    path('register/company/', views.register_company, name='register_company'),
    path('login/', auth_views.LoginView.as_view(
        template_name='registration/login.html',
        authentication_form=LoginForm,
        redirect_authenticated_user=True,
    ), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('dashboard/', views.dashboard, name='dashboard'),

    path('profile/student/', views.student_profile, name='student_profile'),
    path('profile/company/', views.company_profile, name='company_profile'),
    path('password/change/', views.StyledPasswordChangeView.as_view(), name='password_change'),

    # Administrator pages
    path('administrator/', views.dashboard, name='admin_dashboard_home'),
    path('administrator/companies/', admin_views.admin_companies, name='admin_companies'),
    path('administrator/companies/<int:pk>/status/', admin_views.company_set_status, name='company_set_status'),
    path('administrator/students/', admin_views.admin_students, name='admin_students'),
    path('administrator/users/<int:pk>/toggle-active/', admin_views.toggle_user_active, name='toggle_user_active'),
    path('administrator/internships/', admin_views.admin_internships, name='admin_internships'),
    path('administrator/internships/<int:pk>/toggle-status/', admin_views.toggle_internship_status, name='toggle_internship_status'),
    
    path('administrator/applications/', admin_views.admin_applications, name='admin_applications'),
    path('administrator/reports/', admin_views.admin_reports, name='admin_reports'),
    path('administrator/export/<str:kind>/', admin_views.export_csv, name='export_csv'),
    path('administrator/companies/add/', admin_views.admin_add_company, name='admin_add_company'),
    path('administrator/students/add/', admin_views.admin_add_student, name='admin_add_student'),
    path('administrator/users/<int:pk>/delete/', admin_views.admin_delete_user, name='admin_delete_user'),
    path('administrator/internships/<int:pk>/delete/', admin_views.admin_delete_internship, name='admin_delete_internship'),

]