from django.contrib.auth.forms import UserCreationForm

from .models import User


class SignUpForm(UserCreationForm):
    class Meta:
        # Wbudowany formularz wskazuje na auth.User, więc model podajemy sami
        model = User
        fields = ["username", "email"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # W modelu e-mail jest opcjonalny, ale bez niego nie zadziała reset hasła
        self.fields["email"].required = True
