from django.contrib import admin

from .models import Budget, Category, Transaction


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ["name", "user"]
    list_filter = ["user"]
    search_fields = ["name"]


@admin.register(Budget)
class BudgetAdmin(admin.ModelAdmin):
    list_display = ["category", "amount"]
    list_filter = ["category__user"]


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    # Kolumny widoczne na liście transakcji
    list_display = ["title", "amount", "type", "category", "date", "user"]
    # Panel filtrów po prawej stronie
    list_filter = ["user", "type", "category", "date"]
    # Pole wyszukiwania
    search_fields = ["title", "description"]
    # Nawigacja po datach nad listą
    date_hierarchy = "date"
