from django.urls import path

from . import views

# Przestrzeń nazw - w szablonach piszemy {% url 'transactions:list' %}
app_name = "transactions"

urlpatterns = [
    path("", views.transaction_list, name="list"),
    # <int:pk> łapie liczbę z adresu i przekazuje ją do widoku jako argument pk
    path("<int:pk>/", views.transaction_detail, name="detail"),
]
