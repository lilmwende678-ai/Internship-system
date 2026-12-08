from django import forms
from django.contrib.auth.forms import AuthenticationForm, PasswordChangeForm, UserCreationForm
from django.core.files.uploadedfile import UploadedFile
from django.db import transaction

from .models import CompanyProfile, StudentProfile, User
from .validators import validate_document

class BootstrapFormMixin:
    """Adds Bootstrap CSS classes to every form field."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            if isinstance(field.widget, forms.Select):
                field.widget.attrs['class'] = 'form-select'
            else:
                field.widget.attrs['class'] = 'form-control'


class LoginForm(BootstrapFormMixin, AuthenticationForm):
    pass


class StudentRegistrationForm(BootstrapFormMixin, UserCreationForm):
    first_name = forms.CharField(max_length=150)
    last_name = forms.CharField(max_length=150)
    email = forms.EmailField()
    registration_number = forms.CharField(max_length=30)
    course = forms.CharField(max_length=100)
    year_of_study = forms.IntegerField(min_value=1, max_value=6)
    phone = forms.CharField(max_length=20, required=False)

    field_order = [
        'username', 'first_name', 'last_name', 'email',
        'registration_number', 'course', 'year_of_study', 'phone',
        'password1', 'password2',
    ]

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ('username', 'first_name', 'last_name', 'email')

    def clean_email(self):
        email = self.cleaned_data['email'].lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('An account with this email already exists.')
        return email

    def clean_registration_number(self):
        reg_no = self.cleaned_data['registration_number'].strip().upper()
        if StudentProfile.objects.filter(registration_number__iexact=reg_no).exists():
            raise forms.ValidationError('This registration number is already registered.')
        return reg_no

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = User.Role.STUDENT
        if commit:
            with transaction.atomic():
                user.save()
                StudentProfile.objects.create(
                    user=user,
                    registration_number=self.cleaned_data['registration_number'],
                    course=self.cleaned_data['course'],
                    year_of_study=self.cleaned_data['year_of_study'],
                    phone=self.cleaned_data.get('phone', ''),
                )
        return user


class CompanyRegistrationForm(BootstrapFormMixin, UserCreationForm):
    email = forms.EmailField()
    company_name = forms.CharField(max_length=150)
    industry = forms.CharField(max_length=100)
    location = forms.CharField(max_length=100)
    phone = forms.CharField(max_length=20, required=False)
    website = forms.URLField(required=False)
    description = forms.CharField(widget=forms.Textarea(attrs={'rows': 3}), required=False)

    field_order = [
        'username', 'email', 'company_name', 'industry', 'location',
        'phone', 'website', 'description', 'password1', 'password2',
    ]

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ('username', 'email')

    def clean_email(self):
        email = self.cleaned_data['email'].lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('An account with this email already exists.')
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = User.Role.COMPANY
        if commit:
            with transaction.atomic():
                user.save()
                CompanyProfile.objects.create(
                    user=user,
                    company_name=self.cleaned_data['company_name'],
                    industry=self.cleaned_data['industry'],
                    location=self.cleaned_data['location'],
                    phone=self.cleaned_data.get('phone', ''),
                    website=self.cleaned_data.get('website', ''),
                    description=self.cleaned_data.get('description', ''),
                )
        return user

class StyledPasswordChangeForm(BootstrapFormMixin, PasswordChangeForm):
    pass


class StudentProfileForm(BootstrapFormMixin, forms.ModelForm):
    first_name = forms.CharField(max_length=150)
    last_name = forms.CharField(max_length=150)
    email = forms.EmailField()

    field_order = ['first_name', 'last_name', 'email', 'course', 'year_of_study', 'phone', 'cv']

    class Meta:
        model = StudentProfile
        fields = ['course', 'year_of_study', 'phone', 'cv']
        labels = {'cv': 'CV'}
        help_texts = {'cv': 'PDF or Word document, maximum 5 MB. Companies see this when you apply.'}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        user = self.instance.user
        self.fields['first_name'].initial = user.first_name
        self.fields['last_name'].initial = user.last_name
        self.fields['email'].initial = user.email

    def clean_email(self):
        email = self.cleaned_data['email'].lower()
        if User.objects.filter(email__iexact=email).exclude(pk=self.instance.user.pk).exists():
            raise forms.ValidationError('Another account already uses this email.')
        return email

    def clean_year_of_study(self):
        year = self.cleaned_data['year_of_study']
        if not 1 <= year <= 6:
            raise forms.ValidationError('Year of study must be between 1 and 6.')
        return year

    def clean_cv(self):
        cv = self.cleaned_data.get('cv')
        if isinstance(cv, UploadedFile):
            validate_document(cv)
        return cv

    def save(self, commit=True):
        profile = super().save(commit=False)
        user = profile.user
        user.first_name = self.cleaned_data['first_name']
        user.last_name = self.cleaned_data['last_name']
        user.email = self.cleaned_data['email']
        if commit:
            with transaction.atomic():
                user.save()
                profile.save()
        return profile


class CompanyProfileForm(BootstrapFormMixin, forms.ModelForm):
    email = forms.EmailField()

    field_order = ['company_name', 'email', 'industry', 'location', 'phone', 'website', 'description']

    class Meta:
        model = CompanyProfile
        fields = ['company_name', 'industry', 'location', 'phone', 'website', 'description']
        widgets = {'description': forms.Textarea(attrs={'rows': 4})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['email'].initial = self.instance.user.email

    def clean_email(self):
        email = self.cleaned_data['email'].lower()
        if User.objects.filter(email__iexact=email).exclude(pk=self.instance.user.pk).exists():
            raise forms.ValidationError('Another account already uses this email.')
        return email

    def save(self, commit=True):
        profile = super().save(commit=False)
        profile.user.email = self.cleaned_data['email']
        if commit:
            with transaction.atomic():
                profile.user.save()
                profile.save()
        return profile   