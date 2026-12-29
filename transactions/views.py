"""Widoki klasowe (class-based views).

Porównanie z wersją funkcyjną z etapu 1: funkcja pokazuje cały przebieg po kolei
(pobierz dane, zbuduj kontekst, wywołaj render). Widok klasowy ma ten przebieg gotowy,
a my nadpisujemy tylko to, co jest inne: queryset, szablon, dodatkowy kontekst.
Najwięcej kodu oszczędza przy formularzach, bo sam obsługuje GET, POST i błędy.
"""

from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.db.models import Count, Sum
from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from .forms import CategoryForm, TransactionForm
from .models import Category, Transaction


class OwnerMixin(LoginRequiredMixin):
    """Wymaga logowania i ogranicza dane do rekordów zalogowanego użytkownika.

    Cudzy rekord nie trafia do querysetu, więc podmiana id w adresie daje 404.
    Bez tego filtra byłaby to luka IDOR. Mixin musi stać przed klasą widoku.
    """

    def get_queryset(self):
        return super().get_queryset().filter(user=self.request.user)


class OwnerFormMixin(OwnerMixin):
    """Dodatkowo przekazuje zalogowanego użytkownika do formularza."""

    def get_form_kwargs(self):
        return super().get_form_kwargs() | {"user": self.request.user}


class TransactionListView(OwnerMixin, ListView):
    """Lista transakcji użytkownika + proste podsumowanie."""

    # select_related pobiera kategorie w tym samym zapytaniu SQL (JOIN),
    # zamiast osobnego zapytania dla każdej transakcji (problem "N+1").
    queryset = Transaction.objects.select_related("category")
    # Nazwa zmiennej w szablonie (domyślnie byłoby "transaction_list")
    context_object_name = "transactions"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        income = self.get_total(Transaction.Type.INCOME)
        expenses = self.get_total(Transaction.Type.EXPENSE)
        context.update(income=income, expenses=expenses, balance=income - expenses)
        return context

    def get_total(self, transaction_type):
        # aggregate liczy sumę po stronie bazy danych; "or 0" gdy brak rekordów (None)
        transactions = self.object_list.filter(type=transaction_type)
        return transactions.aggregate(total=Sum("amount"))["total"] or 0


class TransactionDetailView(OwnerMixin, DetailView):
    """Szczegóły jednej transakcji. Nieistniejące pk -> strona 404."""

    queryset = Transaction.objects.select_related("category")


# Formularze działają według wzorca Post/Redirect/Get: po udanym zapisie widok odsyła
# przekierowanie, więc odświeżenie strony (F5) nie wyśle formularza drugi raz.
# SuccessMessageMixin dokłada komunikat, który pokaże się na następnej stronie.


class TransactionCreateView(OwnerFormMixin, SuccessMessageMixin, CreateView):
    model = Transaction
    form_class = TransactionForm
    # reverse_lazy, bo ten kod wykonuje się przy imporcie, zanim Django wczyta adresy URL
    success_url = reverse_lazy("transactions:list")
    # %(title)s to wartość z form.cleaned_data
    success_message = "Dodano transakcję „%(title)s”."


class TransactionUpdateView(OwnerFormMixin, SuccessMessageMixin, UpdateView):
    # Bez success_url widok przekierowuje na get_absolute_url() obiektu, czyli na szczegóły
    model = Transaction
    form_class = TransactionForm
    success_message = "Zapisano transakcję „%(title)s”."


class TransactionDeleteView(OwnerMixin, SuccessMessageMixin, DeleteView):
    """GET pokazuje pytanie o potwierdzenie, dopiero POST usuwa rekord."""

    model = Transaction
    success_url = reverse_lazy("transactions:list")

    def get_success_message(self, cleaned_data):
        # Formularz potwierdzenia nie ma pól, więc nazwę bierzemy z obiektu
        return f"Usunięto transakcję „{self.object.title}”."


class CategoryListView(OwnerMixin, ListView):
    # annotate dokłada do każdej kategorii liczbę transakcji, wszystko w jednym zapytaniu
    queryset = Category.objects.annotate(transaction_count=Count("transactions"))
    context_object_name = "categories"


class CategoryCreateView(OwnerFormMixin, SuccessMessageMixin, CreateView):
    model = Category
    form_class = CategoryForm
    success_url = reverse_lazy("transactions:category_list")
    success_message = "Dodano kategorię „%(name)s”."


class CategoryUpdateView(OwnerFormMixin, SuccessMessageMixin, UpdateView):
    model = Category
    form_class = CategoryForm
    success_url = reverse_lazy("transactions:category_list")
    success_message = "Zapisano kategorię „%(name)s”."


class CategoryDeleteView(OwnerMixin, SuccessMessageMixin, DeleteView):
    model = Category
    success_url = reverse_lazy("transactions:category_list")

    def get_success_message(self, cleaned_data):
        return f"Usunięto kategorię „{self.object.name}”."
