import csv

from django.contrib import messages
from django.db.models import Count, Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from internships.models import Application, Internship, Report

from .decorators import admin_required
from .forms import CompanyRegistrationForm, StudentRegistrationForm
from django.urls import reverse
from .models import CompanyProfile, StudentProfile, User
from .utils import paginate

def redirect_back(request, fallback):
    """Return to the page the admin came from, or a default page."""
    next_url = request.POST.get('next', '')
    if next_url and url_has_allowed_host_and_scheme(
        next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        return redirect(next_url)
    return redirect(fallback)

@admin_required
def admin_add_student(request):
    if request.method == 'POST':
        form = StudentRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            messages.success(request, f'Student account "{user.username}" has been created.')
            return redirect('admin_students')
    else:
        form = StudentRegistrationForm()

    return render(request, 'form_page.html', {
        'form': form,
        'title': 'Add Student',
        'subtitle': 'Create a student account. Share the username and password with the student.',
        'submit_label': 'Create student',
    })


@admin_required
def admin_add_company(request):
    if request.method == 'POST':
        form = CompanyRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            company = user.company_profile
            company.status = CompanyProfile.Status.APPROVED
            company.save(update_fields=['status'])
            messages.success(request, f'Company "{company.company_name}" has been created and approved.')
            return redirect('admin_companies')
    else:
        form = CompanyRegistrationForm()

    return render(request, 'form_page.html', {
        'form': form,
        'title': 'Add Company',
        'subtitle': 'Companies added by an administrator are approved automatically.',
        'submit_label': 'Create company',
    })

def admin_dashboard_context():
    applications = Application.objects.all()
    pending = CompanyProfile.objects.filter(status=CompanyProfile.Status.PENDING)
    return {
        'student_count': StudentProfile.objects.count(),
        'company_count': CompanyProfile.objects.filter(status=CompanyProfile.Status.APPROVED).count(),
        'pending_company_count': pending.count(),
        'open_internship_count': Internship.objects.filter(
            status=Internship.Status.OPEN,
            application_deadline__gte=timezone.localdate(),
        ).count(),
        'application_count': applications.count(),
        'intern_count': applications.filter(status=Application.Status.SELECTED).count(),
        'unreviewed_report_count': Report.objects.filter(status=Report.Status.SUBMITTED).count(),
        'pending_companies': pending.select_related('user').order_by('created_at')[:5],
        'recent_applications': applications.select_related(
            'student__user', 'internship__company'
        ).order_by('-applied_at')[:5],
    }


# ---------- Companies ----------

@admin_required
def admin_companies(request):
    companies = CompanyProfile.objects.select_related('user').annotate(
        internship_count=Count('internships'),
    ).order_by('-created_at')

    current_status = request.GET.get('status', '')
    if current_status in CompanyProfile.Status.values:
        companies = companies.filter(status=current_status)
    else:
        current_status = ''

    query = request.GET.get('q', '').strip()
    if query:
        companies = companies.filter(
            Q(company_name__icontains=query)
            | Q(industry__icontains=query)
            | Q(user__email__icontains=query)
        )
        
        page = paginate(request, companies)
        return render(request, 'administrator/companies.html', {
            'companies': page,
            'page_obj': page,
            'status_choices': CompanyProfile.Status.choices,
            'current_status': current_status,
            'q': query,
            })


@admin_required
@require_POST
def company_set_status(request, pk):
    company = get_object_or_404(CompanyProfile, pk=pk)
    new_status = request.POST.get('status')

    if new_status not in CompanyProfile.Status.values:
        messages.error(request, 'Invalid status.')
    else:
        company.status = new_status
        company.save(update_fields=['status'])
        messages.success(request, f'{company.company_name} is now {company.get_status_display()}.')

    return redirect_back(request, 'admin_companies')


# ---------- Students ----------

@admin_required
def admin_students(request):
    students = StudentProfile.objects.select_related('user').annotate(
        application_count=Count('applications'),
        selected_count=Count('applications', filter=Q(applications__status='SELECTED')),
    ).order_by('-user__date_joined')

    query = request.GET.get('q', '').strip()
    if query:
        students = students.filter(
            Q(registration_number__icontains=query)
            | Q(course__icontains=query)
            | Q(user__first_name__icontains=query)
            | Q(user__last_name__icontains=query)
            | Q(user__email__icontains=query)
        )
        page = paginate(request, students)
        return render(request, 'administrator/students.html', {
            'students': page,
            'page_obj': page,
            'q': query,
            })


@admin_required
@require_POST
def toggle_user_active(request, pk):
    user = get_object_or_404(User, pk=pk, role__in=[User.Role.STUDENT, User.Role.COMPANY])
    user.is_active = not user.is_active
    user.save(update_fields=['is_active'])
    state = 'activated' if user.is_active else 'deactivated'
    messages.success(request, f'Account "{user.username}" has been {state}.')
    return redirect_back(request, 'admin_dashboard_home')


# ---------- Internships ----------

@admin_required
def admin_internships(request):
    internships = Internship.objects.select_related('company').annotate(
        total_applications=Count('applications'),
        selected_count=Count('applications', filter=Q(applications__status='SELECTED')),
    )

    current_status = request.GET.get('status', '')
    if current_status in Internship.Status.values:
        internships = internships.filter(status=current_status)
    else:
        current_status = ''

    query = request.GET.get('q', '').strip()
    if query:
        internships = internships.filter(
            Q(title__icontains=query)
            | Q(company__company_name__icontains=query)
            | Q(location__icontains=query)
        )
        page = paginate(request, internships)
        return render(request, 'administrator/internships.html', {
            'internships': page,
            'page_obj': page,
            'status_choices': Internship.Status.choices,
            'current_status': current_status,
            'q': query,
            })


@admin_required
@require_POST
def toggle_internship_status(request, pk):
    internship = get_object_or_404(Internship, pk=pk)
    if internship.status == Internship.Status.OPEN:
        internship.status = Internship.Status.CLOSED
    else:
        internship.status = Internship.Status.OPEN
    internship.save(update_fields=['status'])
    messages.success(request, f'"{internship.title}" is now {internship.get_status_display()}.')
    return redirect_back(request, 'admin_internships')


# ---------- Applications ----------

@admin_required
def admin_applications(request):
    applications = Application.objects.select_related('student__user', 'internship__company')

    current_status = request.GET.get('status', '')
    if current_status in Application.Status.values:
        applications = applications.filter(status=current_status)
    else:
        current_status = ''

    query = request.GET.get('q', '').strip()
    if query:
        applications = applications.filter(
            Q(student__registration_number__icontains=query)
            | Q(student__user__first_name__icontains=query)
            | Q(student__user__last_name__icontains=query)
            | Q(internship__title__icontains=query)
            | Q(internship__company__company_name__icontains=query)
        )
        page = paginate(request, applications)
        return render(request, 'administrator/applications.html', {
            'applications': page,
            'page_obj': page,
            'status_choices': Application.Status.choices,
            'current_status': current_status,
            'q': query,
            })

# ---------- Reports ----------

@admin_required
def admin_reports(request):
    student_total = StudentProfile.objects.count()
    placed_students = StudentProfile.objects.filter(
        applications__status=Application.Status.SELECTED
    ).distinct().count()
    placement_rate = round(placed_students * 100 / student_total, 1) if student_total else 0

    status_breakdown = [
        (label, Application.objects.filter(status=value).count())
        for value, label in Application.Status.choices
    ]

    company_breakdown = [
        (label, CompanyProfile.objects.filter(status=value).count())
        for value, label in CompanyProfile.Status.choices
    ]

    companies = CompanyProfile.objects.filter(status=CompanyProfile.Status.APPROVED).annotate(
        internship_count=Count('internships', distinct=True),
        application_count=Count('internships__applications', distinct=True),
        selected_count=Count(
            'internships__applications',
            filter=Q(internships__applications__status='SELECTED'),
            distinct=True,
        ),
        report_count=Count('internships__applications__reports', distinct=True),
    ).order_by('company_name')

    courses = StudentProfile.objects.values('course').annotate(
        total=Count('id', distinct=True),
        placed=Count('id', filter=Q(applications__status='SELECTED'), distinct=True),
    ).order_by('course')

    return render(request, 'administrator/reports.html', {
        'student_total': student_total,
        'placed_students': placed_students,
        'placement_rate': placement_rate,
        'internship_total': Internship.objects.count(),
        'application_total': Application.objects.count(),
        'report_total': Report.objects.count(),
        'status_breakdown': status_breakdown,
        'company_breakdown': company_breakdown,
        'companies': companies,
        'courses': courses,
        'generated_at': timezone.localtime(),
    })


@admin_required
def export_csv(request, kind):
    today = timezone.localdate().strftime('%Y-%m-%d')
    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = f'attachment; filename="{kind}_{today}.csv"'
    response.write('\ufeff')  # lets Excel read the file correctly
    writer = csv.writer(response)

    if kind == 'students':
        writer.writerow(['Name', 'Registration No.', 'Course', 'Year', 'Email', 'Phone', 'Applications', 'Active'])
        students = StudentProfile.objects.select_related('user').annotate(
            application_count=Count('applications'),
        ).order_by('registration_number')
        for s in students:
            writer.writerow([
                s.user.get_full_name() or s.user.username, s.registration_number, s.course,
                s.year_of_study, s.user.email, s.phone, s.application_count,
                'Yes' if s.user.is_active else 'No',
            ])

    elif kind == 'companies':
        writer.writerow(['Company', 'Industry', 'Location', 'Email', 'Phone', 'Status', 'Internships', 'Registered'])
        companies = CompanyProfile.objects.select_related('user').annotate(
            internship_count=Count('internships'),
        ).order_by('company_name')
        for c in companies:
            writer.writerow([
                c.company_name, c.industry, c.location, c.user.email, c.phone,
                c.get_status_display(), c.internship_count, c.created_at.strftime('%Y-%m-%d'),
            ])

    elif kind == 'placements':
        writer.writerow(['Student', 'Registration No.', 'Course', 'Company', 'Internship', 'Start', 'End', 'Reports submitted'])
        placements = Application.objects.filter(status=Application.Status.SELECTED).select_related(
            'student__user', 'internship__company',
        ).annotate(report_count=Count('reports')).order_by('internship__company__company_name')
        for p in placements:
            writer.writerow([
                p.student.user.get_full_name() or p.student.user.username, p.student.registration_number,
                p.student.course, p.internship.company.company_name, p.internship.title,
                p.internship.start_date, p.internship.end_date, p.report_count,
            ])

    else:
        messages.error(request, 'Unknown export type.')
        return redirect('admin_reports')

    return response

@admin_required
def admin_delete_user(request, pk):
    user = get_object_or_404(User, pk=pk)
    if user.role not in (User.Role.STUDENT, User.Role.COMPANY) or user.is_superuser:
        messages.error(request, 'Administrator accounts cannot be deleted from here.')
        return redirect('admin_dashboard_home')

    consequences = []

    if user.role == User.Role.STUDENT:
        object_type = 'student'
        back_url = 'admin_students'
        profile = getattr(user, 'student_profile', None)
        name = user.get_full_name() or user.username
        if profile:
            consequences = [
                f'{profile.applications.count()} application(s)',
                f'{Report.objects.filter(application__student=profile).count()} weekly report(s)',
            ]
    else:
        object_type = 'company'
        back_url = 'admin_companies'
        profile = getattr(user, 'company_profile', None)
        name = profile.company_name if profile else user.username
        if profile:
            consequences = [
                f'{profile.internships.count()} internship(s)',
                f'{Application.objects.filter(internship__company=profile).count()} student application(s)',
                f'{Report.objects.filter(application__internship__company=profile).count()} weekly report(s)',
            ]

    if request.method == 'POST':
        user.delete()
        messages.success(request, f'{object_type.title()} "{name}" and all related records have been deleted.')
        return redirect(back_url)

    return render(request, 'administrator/confirm_delete.html', {
        'object_type': object_type,
        'object_name': name,
        'consequences': consequences,
        'cancel_url': reverse(back_url),
    })


@admin_required
def admin_delete_internship(request, pk):
    internship = get_object_or_404(Internship.objects.select_related('company'), pk=pk)

    if request.method == 'POST':
        title = internship.title
        internship.delete()
        messages.success(request, f'Internship "{title}" and all related records have been deleted.')
        return redirect('admin_internships')

    return render(request, 'administrator/confirm_delete.html', {
        'object_type': 'internship',
        'object_name': f'{internship.title} ({internship.company.company_name})',
        'consequences': [
            f'{internship.applications.count()} student application(s)',
            f'{Report.objects.filter(application__internship=internship).count()} weekly report(s)',
        ],
        'cancel_url': reverse('admin_internships'),
    })