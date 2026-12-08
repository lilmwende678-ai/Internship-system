from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone
from django.urls import reverse

from accounts.models import CompanyProfile, StudentProfile


class Internship(models.Model):
    class Mode(models.TextChoices):
        ONSITE = 'ONSITE', 'On-site'
        REMOTE = 'REMOTE', 'Remote'
        HYBRID = 'HYBRID', 'Hybrid'

    class Status(models.TextChoices):
        OPEN = 'OPEN', 'Open'
        CLOSED = 'CLOSED', 'Closed'

    company = models.ForeignKey(CompanyProfile, on_delete=models.CASCADE, related_name='internships')
    title = models.CharField(max_length=150)
    description = models.TextField()
    requirements = models.TextField(blank=True)
    location = models.CharField(max_length=100)
    mode = models.CharField(max_length=10, choices=Mode.choices, default=Mode.ONSITE)
    slots = models.PositiveIntegerField(default=1)
    stipend = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)
    start_date = models.DateField()
    end_date = models.DateField()
    application_deadline = models.DateField()
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.OPEN)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def clean(self):
        if self.start_date and self.end_date and self.end_date <= self.start_date:
            raise ValidationError('End date must be after the start date.')
        if self.application_deadline and self.start_date and self.application_deadline > self.start_date:
            raise ValidationError('Application deadline must be on or before the start date.')

    @property
    def is_open(self):
        return self.status == self.Status.OPEN and self.application_deadline >= timezone.localdate()

    def get_absolute_url(self):
        return reverse('internship_detail', args=[self.pk])
    

    def __str__(self):
        return f'{self.title} - {self.company.company_name}'


class Application(models.Model):
    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pending'
        SHORTLISTED = 'SHORTLISTED', 'Shortlisted'
        SELECTED = 'SELECTED', 'Selected'
        REJECTED = 'REJECTED', 'Rejected'

    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name='applications')
    internship = models.ForeignKey(Internship, on_delete=models.CASCADE, related_name='applications')
    cover_letter = models.TextField()
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    applied_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-applied_at']
        constraints = [
            models.UniqueConstraint(fields=['student', 'internship'], name='unique_application'),
        ]

    def __str__(self):
        return f'{self.student} -> {self.internship.title} ({self.get_status_display()})'


class Report(models.Model):
    class Status(models.TextChoices):
        SUBMITTED = 'SUBMITTED', 'Submitted'
        REVIEWED = 'REVIEWED', 'Reviewed'

    application = models.ForeignKey(Application, on_delete=models.CASCADE, related_name='reports')
    week_number = models.PositiveSmallIntegerField()
    title = models.CharField(max_length=150)
    content = models.TextField()
    attachment = models.FileField(upload_to='reports/', blank=True, null=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.SUBMITTED)
    company_feedback = models.TextField(blank=True)
    submitted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['week_number']
        constraints = [
            models.UniqueConstraint(fields=['application', 'week_number'], name='unique_week_report'),
        ]

    def __str__(self):
        return f'Week {self.week_number}: {self.title}'
