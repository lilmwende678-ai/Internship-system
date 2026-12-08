from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import PasswordChangeView
from django.contrib.messages.views import SuccessMessageMixin
from django.shortcuts import redirect, render
from django.urls import reverse_lazy

from internships.models import Application

from .admin_views import admin_dashboard_context
from .decorators import company_required, student_required
from .forms import (
    CompanyProfileForm,
    CompanyRegistrationForm,
    StudentProfileForm,
    StudentRegistrationForm,
    StyledPasswordChangeForm,
)


def home(request):
    return render(request, 'home.html')


def register_student(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        form = StudentRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Welcome! Your student account has been created.')
            return redirect('dashboard')
    else:
        form = StudentRegistrationForm()

    return render(request, 'accounts/register.html', {
        'form': form,
        'title': 'Student Registration',
    })


def register_company(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        form = CompanyRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.info(request, 'Your company account has been created and is waiting for admin approval.')
            return redirect('dashboard')
    else:
        form = CompanyRegistrationForm()

    return render(request, 'accounts/register.html', {
        'form': form,
        'title': 'Company Registration',
    })


@login_required
def dashboard(request):
    user = request.user

    if user.is_administrator:
        return render(request, 'accounts/dashboard_admin.html', admin_dashboard_context())

    if user.is_company:
        profile = getattr(user, 'company_profile', None)
        context = {'profile': profile}
        if profile and profile.status == 'APPROVED':
            applications = Application.objects.filter(internship__company=profile)
            context.update({
                'internship_count': profile.internships.count(),
                'open_count': profile.internships.filter(status='OPEN').count(),
                'pending_count': applications.filter(status='PENDING').count(),
                'intern_count': applications.filter(status='SELECTED').count(),
                'recent_applications': applications.select_related('student__user', 'internship').order_by('-applied_at')[:5],
                })
            return render(request, 'accounts/dashboard_company.html', context)
        profile = getattr(user, 'student_profile', None)
        context = {'profile': profile}
        if profile:
            applications = profile.applications.select_related('internship__company')
            context.update({
                'recent_applications': applications[:5],
                'total_count': applications.count(),
                'pending_count': applications.filter(status='PENDING').count(),
                'shortlisted_count': applications.filter(status='SHORTLISTED').count(),
                'selected_count': applications.filter(status='SELECTED').count(),
                })
            return render(request, 'accounts/dashboard_student.html', context)
        

@student_required
def student_profile(request):
    profile = request.user.student_profile

    if request.method == 'POST':
        form = StudentProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            form.save()
            messages.success(request, 'Your profile has been updated.')
            return redirect('student_profile')
    else:
        form = StudentProfileForm(instance=profile)

    return render(request, 'form_page.html', {
        'form': form,
        'title': 'My Profile',
        'subtitle': f'Registration number: {profile.registration_number}',
        'submit_label': 'Save profile',
    })


@company_required
def company_profile(request):
    profile = request.user.company_profile

    if request.method == 'POST':
        form = CompanyProfileForm(request.POST, instance=profile)
        if form.is_valid():
            form.save()
            messages.success(request, 'Your company profile has been updated.')
            return redirect('company_profile')
    else:
        form = CompanyProfileForm(instance=profile)

    return render(request, 'form_page.html', {
        'form': form,
        'title': 'Company Profile',
        'subtitle': f'Status: {profile.get_status_display()}',
        'submit_label': 'Save profile',
    })


class StyledPasswordChangeView(SuccessMessageMixin, PasswordChangeView):
    form_class = StyledPasswordChangeForm
    template_name = 'form_page.html'
    success_url = reverse_lazy('dashboard')
    success_message = 'Your password has been changed.'
    extra_context = {'title': 'Change Password', 'submit_label': 'Change password'}
