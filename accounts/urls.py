from django.contrib.auth import views as auth_views
from django.urls import path

from .views import SignUpView

# Bez app_name: wbudowane widoki Django szukają nazw "login", "password_reset_done" itd.
# bez przestrzeni nazw. Szablony tych widoków są w templates/registration/.
urlpatterns = [
    path("signup/", SignUpView.as_view(), name="signup"),
    path("login/", auth_views.LoginView.as_view(redirect_authenticated_user=True), name="login"),
    # Wylogowanie działa tylko przez POST, żeby obca strona nie wylogowała nas linkiem
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    # Reset hasła: podaj e-mail -> "sprawdź pocztę" -> link z maila -> gotowe
    path("password-reset/", auth_views.PasswordResetView.as_view(), name="password_reset"),
    path(
        "password-reset/done/",
        auth_views.PasswordResetDoneView.as_view(),
        name="password_reset_done",
    ),
    path(
        "password-reset/<uidb64>/<token>/",
        auth_views.PasswordResetConfirmView.as_view(),
        name="password_reset_confirm",
    ),
    path(
        "password-reset/complete/",
        auth_views.PasswordResetCompleteView.as_view(),
        name="password_reset_complete",
    ),
]
