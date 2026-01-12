# estate/decorators.py
from django.contrib.auth.decorators import user_passes_test
from django.core.exceptions import PermissionDenied
from django.contrib import messages
from django.shortcuts import redirect


def client_required(view_func):
    """
    Decorator to ensure user is a client and has client permissions
    """

    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('login')

        if not getattr(request.user, 'is_client', False):
            messages.error(request, 'This page is for clients only.')
            return redirect('dashboard')

        return view_func(request, *args, **kwargs)

    return _wrapped_view


def client_permission_required(perm, login_url=None, raise_exception=False):
    """
    Decorator that checks if the user is a client and has the specified permission
    """

    def decorator(view_func):
        def _wrapped_view(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect('login' if login_url is None else login_url)

            if not getattr(request.user, 'is_client', False):
                messages.error(request, 'This page is for clients only.')
                return redirect('dashboard')

            if not request.user.has_perm(perm):
                if raise_exception:
                    raise PermissionDenied
                messages.error(request, 'You do not have permission to access this page.')
                return redirect('dashboard')

            return view_func(request, *args, **kwargs)

        return _wrapped_view

    return decorator