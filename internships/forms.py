from django import forms
from django.utils import timezone

from accounts.forms import BootstrapFormMixin

from .models import Application, Internship, Report


ALLOWED_REPORT_EXTENSIONS = ('.pdf', '.doc', '.docx')
MAX_UPLOAD_SIZE = 5 * 1024 * 1024  # 5 MB


class ApplicationForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Application
        fields = ['cover_letter']
        widgets = {
            'cover_letter': forms.Textarea(attrs={
                'rows': 7,
                'placeholder': 'Explain why you are a good fit for this internship...',
            }),
        }


class ReportForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Report
        fields = ['week_number', 'title', 'content', 'attachment']
        widgets = {
            'content': forms.Textarea(attrs={
                'rows': 7,
                'placeholder': 'What did you work on this week? What did you learn?',
            }),
        }
        help_texts = {
            'attachment': 'Optional. PDF or Word document, maximum 5 MB.',
        }

    def __init__(self, *args, application=None, **kwargs):
        self.application = application
        super().__init__(*args, **kwargs)

    def clean_week_number(self):
        week = self.cleaned_data['week_number']
        if week < 1:
            raise forms.ValidationError('Week number must be 1 or more.')
        if self.application and self.application.reports.filter(week_number=week).exists():
            raise forms.ValidationError(f'You have already submitted a report for week {week}.')
        return week

    def clean_attachment(self):
        file = self.cleaned_data.get('attachment')
        if file and hasattr(file, 'size'):
            if file.size > MAX_UPLOAD_SIZE:
                raise forms.ValidationError('File is too large. Maximum size is 5 MB.')
            if not file.name.lower().endswith(ALLOWED_REPORT_EXTENSIONS):
                raise forms.ValidationError('Only PDF, DOC and DOCX files are allowed.')
        return file



class InternshipForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Internship
        fields = [
            'title', 'description', 'requirements', 'location', 'mode', 'slots',
            'stipend', 'start_date', 'end_date', 'application_deadline', 'status',
        ]
        widgets = {
            'description': forms.Textarea(attrs={'rows': 5}),
            'requirements': forms.Textarea(attrs={'rows': 4}),
            'start_date': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
            'end_date': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
            'application_deadline': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
        }
        labels = {
            'stipend': 'Monthly stipend (KES)',
        }
        help_texts = {
            'stipend': 'Optional. Leave empty if unpaid.',
            'status': 'Set to Closed to stop receiving applications.',
        }

    def clean_slots(self):
        slots = self.cleaned_data['slots']
        if slots < 1:
            raise forms.ValidationError('There must be at least 1 slot.')
        if self.instance.pk:
            selected = self.instance.applications.filter(status=Application.Status.SELECTED).count()
            if slots < selected:
                raise forms.ValidationError(f'You have already selected {selected} students. Slots cannot be fewer than that.')
        return slots

    def clean_application_deadline(self):
        deadline = self.cleaned_data['application_deadline']
        if self.instance.pk is None and deadline < timezone.localdate():
            raise forms.ValidationError('The application deadline cannot be in the past.')
        return deadline


class FeedbackForm(forms.ModelForm):
    class Meta:
        model = Report
        fields = ['company_feedback']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['company_feedback'].required = True
        