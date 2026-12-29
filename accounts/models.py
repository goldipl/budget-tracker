from django.contrib.auth.models import AbstractUser


class User(AbstractUser):
    """Własny model użytkownika, na razie identyczny z wbudowanym.

    Dzięki niemu nowe pola (np. domyślną walutę) dodamy później zwykłą migracją.
    Podmiana modelu użytkownika w działającym projekcie jest znacznie trudniejsza.
    """
