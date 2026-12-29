from django.urls import path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from rest_framework.routers import DefaultRouter

from accounts.api import CurrentUserView, LoginView, LogoutView

from .views import CategoryViewSet, SummaryView, TransactionViewSet

app_name = "api"

# Router sam tworzy adresy listy i szczegółów, np. /api/transactions/ i /api/transactions/5/
router = DefaultRouter()
router.register("transactions", TransactionViewSet)
router.register("categories", CategoryViewSet)

urlpatterns = [
    path("summary/", SummaryView.as_view(), name="summary"),
    path("auth/me/", CurrentUserView.as_view(), name="me"),
    path("auth/login/", LoginView.as_view(), name="login"),
    path("auth/logout/", LogoutView.as_view(), name="logout"),
    # Opis API w formacie OpenAPI i jego interaktywna wersja (Swagger UI)
    path("schema/", SpectacularAPIView.as_view(), name="schema"),
    path("docs/", SpectacularSwaggerView.as_view(url_name="api:schema"), name="docs"),
    *router.urls,
]
