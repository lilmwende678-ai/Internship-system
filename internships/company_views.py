from django.contrib import messages
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.decorators import approved_company_required

from .forms import FeedbackForm, InternshipForm
from .models import Application, Internship, Report
from accounts.utils import paginate

@approved_company_required
def company_internships(request):
    company = request.user.company_profile
    internships = company.internships.annotate(
        total_applications=Count('applications'),
        pending_count=Count('applications', filter=Q(applications__status='PENDING')),
        selected_count=Count('applications', filter=Q(applications__status='SELECTED')),
    )
    return render(request, 'company/internship_list.html', {'internships': internships})


@approved_company_required
def internship_create(request):
    company = request.user.company_profile

    if request.method == 'POST':
        form = InternshipForm(request.POST)
        if form.is_valid():
            internship = form.save(commit=False)
            internship.company = company
            internship.save()
            messages.success(request, f'"{internship.title}" has been posted.')
            return redirect('company_internships')
    else:
        form = InternshipForm()

    return render(request, 'form_page.html', {
        'form': form,
        'title': 'Post a New Internship',
        'subtitle': company.company_name,
        'submit_label': 'Publish internship',
    })


@approved_company_required
def internship_edit(request, pk):
    company = request.user.company_profile
    internship = get_object_or_404(Internship, pk=pk, company=company)

    if request.method == 'POST':
        form = InternshipForm(request.POST, instance=internship)
        if form.is_valid():
            form.save()
            messages.success(request, f'"{internship.title}" has been updated.')
            return redirect('company_internships')
    else:
        form = InternshipForm(instance=internship)

    return render(request, 'form_page.html', {
        'form': form,
        'title': f'Edit: {internship.title}',
        'subtitle': company.company_name,
        'submit_label': 'Save changes',
    })


@approved_company_required
def internship_applications(request, pk):
    company = request.user.company_profile
    internship = get_object_or_404(Internship, pk=pk, company=company)
    applications = internship.applications.select_related('student__user')

    current_status = request.GET.get('status', '')
    if current_status in Application.Status.values:
        applications = applications.filter(status=current_status)
    else:
        current_status = ''

    selected_count = internship.applications.filter(status=Application.Status.SELECTED).count()

    page = paginate(request, applications)
    return render(request, 'company/applications.html', {
        'internship': internship,
        'applications': page,
        'page_obj': page,
        'status_choices': Application.Status.choices,
        'current_status': current_status,
        'selected_count': selected_count,
    })


@approved_company_required
def application_review(request, pk):
    company = request.user.company_profile
    application = get_object_or_404(
        Application.objects.select_related('student__user', 'internship'),
        pk=pk,
        internship__company=company,
    )
    internship = application.internship

    if request.method == 'POST':
        new_status = request.POST.get('status')

        if new_status not in Application.Status.values:
            messages.error(request, 'Invalid status.')
            return redirect('application_review', pk=pk)

        if new_status == Application.Status.SELECTED and application.status != Application.Status.SELECTED:
            selected = internship.applications.filter(status=Application.Status.SELECTED).count()
            if selected >= internship.slots:
                messages.error(request, f'All {internship.slots} slots are already filled. Increase the slots or un-select another student first.')
                return redirect('application_review', pk=pk)

        application.status = new_status
        application.save(update_fields=['status', 'updated_at'])
        messages.success(request, f'Application marked as {application.get_status_display()}.')
        return redirect('application_review', pk=pk)

    selected_count = internship.applications.filter(status=Application.Status.SELECTED).count()

    return render(request, 'company/application_review.html', {
        'application': application,
        'student': application.student,
        'internship': internship,
        'selected_count': selected_count,
    })


@approved_company_required
def company_interns(request):
    company = request.user.company_profile
    interns = Application.objects.filter(
        internship__company=company,
        status=Application.Status.SELECTED,
    ).select_related('student__user', 'internship').annotate(
        report_count=Count('reports'),
        unreviewed_count=Count('reports', filter=Q(reports__status='SUBMITTED')),
    )
    return render(request, 'company/interns.html', {'interns': interns})


@approved_company_required
def intern_reports(request, pk):
    company = request.user.company_profile
    application = get_object_or_404(
        Application.objects.select_related('student__user', 'internship'),
        pk=pk,
        internship__company=company,
        status=Application.Status.SELECTED,
    )
    return render(request, 'company/intern_reports.html', {
        'application': application,
        'student': application.student,
        'reports': application.reports.all(),
    })


@approved_company_required
@require_POST
def report_feedback(request, pk):
    company = request.user.company_profile
    report = get_object_or_404(
        Report.objects.select_related('application'),
        pk=pk,
        application__internship__company=company,
    )

    form = FeedbackForm(request.POST, instance=report)
    if form.is_valid():
        report = form.save(commit=False)
        report.status = Report.Status.REVIEWED
        report.save()
        messages.success(request, f'Feedback saved for week {report.week_number}.')
    else:
        messages.error(request, 'Feedback cannot be empty.')

    return redirect('intern_reports', pk=report.application.pk)