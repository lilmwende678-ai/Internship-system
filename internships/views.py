from django.contrib import messages
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from accounts.decorators import student_required
from accounts.models import CompanyProfile

from .forms import ApplicationForm, ReportForm
from .models import Application, Internship
from accounts.utils import paginate


def visible_internships():
    """Internships students are allowed to see."""
    return Internship.objects.filter(
        company__status=CompanyProfile.Status.APPROVED,
    ).select_related('company')


@student_required
def internship_list(request):
    today = timezone.localdate()
    internships = visible_internships().filter(
        status=Internship.Status.OPEN,
        application_deadline__gte=today,
    )

    query = request.GET.get('q', '').strip()
    if query:
        internships = internships.filter(
            Q(title__icontains=query)
            | Q(company__company_name__icontains=query)
            | Q(location__icontains=query)
        )

    student = request.user.student_profile
    applied_ids = set(student.applications.values_list('internship_id', flat=True))
    
    page = paginate(request, internships, per_page=9)
    return render(request, 'internships/internship_list.html', {
        'internships': page,
        'page_obj': page,
        'q': query,
        'applied_ids': applied_ids,
    })


@student_required
def internship_detail(request, pk):
    internship = get_object_or_404(visible_internships(), pk=pk)
    student = request.user.student_profile
    application = Application.objects.filter(student=student, internship=internship).first()

    return render(request, 'internships/internship_detail.html', {
        'internship': internship,
        'application': application,
    })


@student_required
def apply_internship(request, pk):
    internship = get_object_or_404(visible_internships(), pk=pk)
    student = request.user.student_profile

    if Application.objects.filter(student=student, internship=internship).exists():
        messages.warning(request, 'You have already applied for this internship.')
        return redirect('internship_detail', pk=pk)

    if not internship.is_open:
        messages.error(request, 'Applications for this internship are closed.')
        return redirect('internship_detail', pk=pk)

    if request.method == 'POST':
        form = ApplicationForm(request.POST)
        if form.is_valid():
            application = form.save(commit=False)
            application.student = student
            application.internship = internship
            application.save()
            messages.success(request, f'Your application for "{internship.title}" has been submitted.')
            return redirect('my_applications')
    else:
        form = ApplicationForm()

    return render(request, 'form_page.html', {
        'form': form,
        'title': f'Apply: {internship.title}',
        'subtitle': internship.company.company_name,
        'submit_label': 'Submit application',
        'cancel_url': internship.get_absolute_url() if hasattr(internship, 'get_absolute_url') else None,
    })


@student_required
def my_applications(request):
    applications = request.user.student_profile.applications.select_related('internship__company')
    return render(request, 'internships/my_applications.html', {'applications': applications})


@student_required
def application_detail(request, pk):
    application = get_object_or_404(
        Application.objects.select_related('internship__company'),
        pk=pk,
        student=request.user.student_profile,
    )
    return render(request, 'internships/application_detail.html', {
        'application': application,
        'reports': application.reports.all(),
        'can_report': application.status == Application.Status.SELECTED,
    })


@student_required
def submit_report(request, pk):
    application = get_object_or_404(
        Application.objects.select_related('internship'),
        pk=pk,
        student=request.user.student_profile,
    )

    if application.status != Application.Status.SELECTED:
        messages.error(request, 'You can only submit reports for internships you have been selected for.')
        return redirect('application_detail', pk=pk)

    if request.method == 'POST':
        form = ReportForm(request.POST, request.FILES, application=application)
        if form.is_valid():
            report = form.save(commit=False)
            report.application = application
            report.save()
            messages.success(request, f'Week {report.week_number} report submitted.')
            return redirect('application_detail', pk=pk)
    else:
        next_week = application.reports.count() + 1
        form = ReportForm(application=application, initial={'week_number': next_week})

    return render(request, 'form_page.html', {
        'form': form,
        'title': 'Submit Weekly Report',
        'subtitle': application.internship.title,
        'submit_label': 'Submit report',
    })