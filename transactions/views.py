"""Widoki klasowe (class-based views).

Porównanie z wersją funkcyjną z etapu 1: funkcja pokazuje cały przebieg po kolei
(pobierz dane, zbuduj kontekst, wywołaj render). Widok klasowy ma ten przebieg gotowy,
a my nadpisujemy tylko to, co jest inne: queryset, szablon, dodatkowy kontekst.
Najwięcej kodu oszczędza przy formularzach, bo sam obsługuje GET, POST i błędy.
"""

from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.db.models import Count
from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from .forms import CategoryForm, TransactionFilterForm, TransactionForm
from .models import Category, Transaction
from .services import filter_transactions, get_monthly_summary, get_totals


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
    """Lista transakcji użytkownika z filtrami, stronami i podsumowaniem."""

    # select_related pobiera kategorie w tym samym zapytaniu SQL (JOIN),
    # zamiast osobnego zapytania dla każdej transakcji (problem "N+1").
    queryset = Transaction.objects.select_related("category")
    # Nazwa zmiennej w szablonie (domyślnie byłoby "transaction_list")
    context_object_name = "transactions"

    paginate_by = 20

    def get_queryset(self):
        self.filter_form = TransactionFilterForm(self.request.GET, user=self.request.user)
        # Po is_valid() w cleaned_data są tylko poprawne pola. Błędny filtr jest więc
        # pomijany, a formularz pokazuje przy nim komunikat.
        self.filter_form.is_valid()
        return filter_transactions(super().get_queryset(), **self.filter_form.cleaned_data)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # self.object_list to wszystkie pasujące transakcje, nie tylko bieżąca strona
        context.update(get_totals(self.object_list), filter_form=self.filter_form)
        return context


class MonthlySummaryView(OwnerMixin, ListView):
    """Przychody, wydatki i saldo w podziale na miesiące."""

    model = Transaction
    template_name = "transactions/monthly_summary.html"
    context_object_name = "months"

    def get_queryset(self):
        return get_monthly_summary(super().get_queryset())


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
