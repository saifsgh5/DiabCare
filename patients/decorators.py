from functools import wraps
from django.shortcuts import redirect
from django.contrib import messages

from .models import User


def role_required(*roles):
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect("patients:login")
            if request.user.role not in roles:
                messages.error(request, "Accès non autorisé pour votre rôle.")
                return redirect("patients:dashboard")
            return view_func(request, *args, **kwargs)

        return _wrapped

    return decorator
