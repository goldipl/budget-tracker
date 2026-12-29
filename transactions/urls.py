from django.urls import path

from . import views

# Przestrzeń nazw - w szablonach piszemy {% url 'transactions:list' %}
app_name = "transactions"

urlpatterns = [
    # as_view() zamienia klasę na zwykłą funkcję widoku, bo tego oczekuje path()
    path("", views.TransactionListView.as_view(), name="list"),
    path("add/", views.TransactionCreateView.as_view(), name="create"),
    # <int:pk> łapie liczbę z adresu i przekazuje ją do widoku jako argument pk
    path("<int:pk>/", views.TransactionDetailView.as_view(), name="detail"),
    path("<int:pk>/edit/", views.TransactionUpdateView.as_view(), name="update"),
    path("<int:pk>/delete/", views.TransactionDeleteView.as_view(), name="delete"),
    path("monthly/", views.MonthlySummaryView.as_view(), name="monthly_summary"),
    path("categories/", views.CategoryListView.as_view(), name="category_list"),
    path("categories/add/", views.CategoryCreateView.as_view(), name="category_create"),
    path("categories/<int:pk>/edit/", views.CategoryUpdateView.as_view(), name="category_update"),
    path("categories/<int:pk>/delete/", views.CategoryDeleteView.as_view(), name="category_delete"),
]
