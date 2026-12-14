"""Passenger registration, login, logout, and profile pages."""
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, LogoutView
from django.shortcuts import redirect, render
from django.urls import reverse_lazy

from .forms import ProfileForm, RegistrationForm


def register(request):
    """Create an account, then sign the new passenger in."""
    if request.user.is_authenticated:
        return redirect("accounts:profile")

    form = RegistrationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, "Your account is ready.")
        return redirect("accounts:profile")

    return render(request, "accounts/register.html", {"form": form})


class PassengerLoginView(LoginView):
    """Use Django's secure built-in username/password authentication."""
    template_name = "accounts/login.html"
    redirect_authenticated_user = True

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        for field in form.fields.values():
            field.widget.attrs["class"] = "form-control"
        return form


class PassengerLogoutView(LogoutView):
    """Django 5 requires logout links to submit a POST form for CSRF safety."""
    next_page = reverse_lazy("accounts:login")


@login_required
def profile(request):
    """Show and update only the profile belonging to the signed-in user."""
    form = ProfileForm(request.POST or None, instance=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Your profile has been updated.")
        return redirect("accounts:profile")

    return render(request, "accounts/profile.html", {"form": form})
