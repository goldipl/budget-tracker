"""Główny plik adresów URL projektu.

Django sprawdza wzorce od góry do dołu i wywołuje widok przy pierwszym dopasowaniu.
"""

from django.conf import settings
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("accounts.urls")),
    path("api/", include("transactions.api.urls")),
    # Wszystkie adresy zaczynające się od "/" przekazujemy do aplikacji transactions
    path("", include("transactions.urls")),
]

if settings.ENABLE_DEBUG_TOOLBAR:
    # Import w środku if-a, bo poza środowiskiem deweloperskim pakietu może nie być
    from debug_toolbar.toolbar import debug_toolbar_urls

    urlpatterns += debug_toolbar_urls()
