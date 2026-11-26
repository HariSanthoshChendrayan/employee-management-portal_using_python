from functools import wraps
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect
from django.contrib import messages

def role_required(*allowed_roles):
    """
    Decorator for views that checks if user has one of the allowed roles.
    Admins are granted access if 'ADMIN' is among allowed or if user is superuser.
    """
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect('signin')
            
            user = request.user
            if user.is_superuser or user.role in allowed_roles:
                return view_func(request, *args, **kwargs)
            
            messages.error(request, f"Access denied. Your role ({user.get_role_display()}) does not have permission to access this page.")
            return redirect('dashboard')
        return _wrapped_view
    return decorator


def admin_only(view_func):
    return role_required('ADMIN')(view_func)

def hr_or_admin(view_func):
    return role_required('ADMIN', 'HR')(view_func)

def manager_or_admin(view_func):
    return role_required('ADMIN', 'MANAGER')(view_func)
