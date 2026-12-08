from django.urls import path

from . import company_views, views

urlpatterns = [
    # Student pages
    path('', views.internship_list, name='internship_list'),
    path('<int:pk>/', views.internship_detail, name='internship_detail'),
    path('<int:pk>/apply/', views.apply_internship, name='apply_internship'),
    path('my-applications/', views.my_applications, name='my_applications'),
    path('my-applications/<int:pk>/', views.application_detail, name='application_detail'),
    path('my-applications/<int:pk>/report/', views.submit_report, name='submit_report'),

    # Company pages
    path('company/', company_views.company_internships, name='company_internships'),
    path('company/new/', company_views.internship_create, name='internship_create'),
    path('company/<int:pk>/edit/', company_views.internship_edit, name='internship_edit'),
    path('company/<int:pk>/applications/', company_views.internship_applications, name='internship_applications'),
    path('company/applications/<int:pk>/', company_views.application_review, name='application_review'),
    path('company/interns/', company_views.company_interns, name='company_interns'),
    path('company/interns/<int:pk>/', company_views.intern_reports, name='intern_reports'),
    path('company/reports/<int:pk>/feedback/', company_views.report_feedback, name='report_feedback'),
]