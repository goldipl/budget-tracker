from django.conf import settings
from django.contrib.auth import login
from django.contrib.messages.views import SuccessMessageMixin
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views.generic import CreateView

from .forms import SignUpForm


class SignUpView(SuccessMessageMixin, CreateView):
    """Rejestracja. Po utworzeniu konta użytkownik jest od razu zalogowany."""

    form_class = SignUpForm
    template_name = "registration/signup.html"
    success_url = reverse_lazy(settings.LOGIN_REDIRECT_URL)
    success_message = "Konto „%(username)s” zostało utworzone."

    def dispatch(self, request, *args, **kwargs):
        # Zalogowany nie ma czego szukać na stronie rejestracji
        if request.user.is_authenticated:
            return redirect(self.success_url)
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        response = super().form_valid(form)  # zapisuje użytkownika w self.object
        login(self.request, self.object)
        return response
