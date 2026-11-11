"""Główny plik adresów URL projektu.

Django sprawdza wzorce od góry do dołu i wywołuje widok przy pierwszym dopasowaniu.
"""
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    # Wszystkie adresy zaczynające się od "/" przekazujemy do aplikacji transactions
    path("", include("transactions.urls")),
]
