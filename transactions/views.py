from django.db.models import Sum
from django.shortcuts import get_object_or_404, render

from .models import Transaction


def transaction_list(request):
    """Lista wszystkich transakcji + proste podsumowanie."""
    # select_related pobiera kategorie w tym samym zapytaniu SQL (JOIN),
    # zamiast osobnego zapytania dla każdej transakcji (problem "N+1").
    transactions = Transaction.objects.select_related("category")

    # aggregate liczy sumę po stronie bazy danych; "or 0" gdy brak rekordów (None)
    income = (
        transactions.filter(type=Transaction.Type.INCOME).aggregate(total=Sum("amount"))["total"]
        or 0
    )
    expenses = (
        transactions.filter(type=Transaction.Type.EXPENSE).aggregate(total=Sum("amount"))["total"]
        or 0
    )

    context = {
        "transactions": transactions,
        "income": income,
        "expenses": expenses,
        "balance": income - expenses,
    }
    return render(request, "transactions/transaction_list.html", context)


def transaction_detail(request, pk):
    """Szczegóły jednej transakcji. Nieistniejące pk -> strona 404."""
    transaction = get_object_or_404(Transaction.objects.select_related("category"), pk=pk)
    return render(request, "transactions/transaction_detail.html", {"transaction": transaction})
