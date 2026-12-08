from django.contrib import admin

from .models import Application, Internship, Report


@admin.register(Internship)
class InternshipAdmin(admin.ModelAdmin):
    list_display = ('title', 'company', 'location', 'mode', 'slots', 'application_deadline', 'status')
    list_filter = ('status', 'mode')
    search_fields = ('title', 'company__company_name')


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = ('student', 'internship', 'status', 'applied_at')
    list_filter = ('status',)
    search_fields = ('student__registration_number', 'internship__title')


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display = ('application', 'week_number', 'title', 'status', 'submitted_at')
    list_filter = ('status',)
