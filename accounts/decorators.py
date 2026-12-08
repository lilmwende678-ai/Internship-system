from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect

from .models import CompanyProfile, User


def role_required(role):
    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def wrapper(request, *args, **kwargs):
            user = request.user
            if user.role != role:
                messages.error(request, 'You do not have permission to access that page.')
                return redirect('dashboard')
            if role == User.Role.STUDENT and not hasattr(user, 'student_profile'):
                messages.error(request, 'Your student profile is missing. Please contact the administrator.')
                return redirect('dashboard')
            if role == User.Role.COMPANY and not hasattr(user, 'company_profile'):
                messages.error(request, 'Your company profile is missing. Please contact the administrator.')
                return redirect('dashboard')
            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator

def approved_company_required(view_func):
    @wraps(view_func)
    @company_required
    def wrapper(request, *args, **kwargs):
        if request.user.company_profile.status != CompanyProfile.Status.APPROVED:
            messages.warning(request, 'Your company must be approved by an administrator before you can do this.')
            return redirect('dashboard')
        return view_func(request, *args, **kwargs)
    return wrapper


student_required = role_required(User.Role.STUDENT)
company_required = role_required(User.Role.COMPANY)
admin_required = role_required(User.Role.ADMIN)

