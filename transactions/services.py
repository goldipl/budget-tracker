"""Filtrowanie i liczenie podsumowań.

Funkcje nie wiedzą nic o żądaniach HTTP ani szablonach: dostają queryset i zwracają dane.
Dzięki temu w etapie 7 to samo API zwróci te same liczby co strona.
"""

from datetime import timedelta
from decimal import Decimal

from django.db.models import Q, Sum
from django.db.models.functions import TruncMonth
from django.utils.formats import date_format

from .models import Transaction

# Obie sumy w jednym zapytaniu: w SQL to SUM(...) FILTER (WHERE type = ...).
# default: 0 zamiast None, gdy nie ma czego sumować.
TOTALS = {
    "income": Sum("amount", filter=Q(type=Transaction.Type.INCOME), default=Decimal(0)),
    "expenses": Sum("amount", filter=Q(type=Transaction.Type.EXPENSE), default=Decimal(0)),
}


def filter_transactions(queryset, *, date_from=None, date_to=None, category=None, type=None):
    """Zawęża queryset; pusty filtr jest pomijany. Daty graniczne wchodzą do zakresu."""
    # Kolejne filter() nie odpytują bazy, tylko dokładają warunki (querysety są leniwe)
    if date_from:
        queryset = queryset.filter(date__gte=date_from)
    if date_to:
        queryset = queryset.filter(date__lte=date_to)
    if category:
        queryset = queryset.filter(category=category)
    if type:
        queryset = queryset.filter(type=type)
    return queryset


def get_totals(queryset):
    """Przychody, wydatki i saldo dla całego querysetu."""
    totals = queryset.aggregate(**TOTALS)
    return totals | {"balance": totals["income"] - totals["expenses"]}


def get_monthly_summary(queryset):
    """Lista słowników month, income, expenses i balance, od najnowszego miesiąca."""
    months = (
        # TruncMonth zamienia 2026-03-17 na 2026-03-01
        queryset.annotate(month=TruncMonth("date"))
        # values() PRZED annotate() ustala, po czym grupujemy (GROUP BY month)
        .values("month")
        .annotate(**TOTALS)
        .order_by("-month")
    )
    return [month | {"balance": month["income"] - month["expenses"]} for month in months]


def next_month(month):
    """Pierwszy dzień kolejnego miesiąca (month to też pierwszy dzień miesiąca)."""
    # 32 dni od pierwszego zawsze wypadają w następnym miesiącu
    return (month + timedelta(days=32)).replace(day=1)


def get_monthly_chart(months, limit=12):
    """Dane wykresu z get_monthly_summary(): od najstarszego, najwyżej limit miesięcy.

    Miesiące bez transakcji dostają zera. Bez nich wykres pokazałby styczeń
    i marzec obok siebie, jakby lutego nie było.
    """
    if not months:
        return []
    by_month = {row["month"]: row for row in months}
    month, last = min(by_month), max(by_month)
    chart = []
    while month <= last:
        row = by_month.get(month, {"income": Decimal(0), "expenses": Decimal(0)})
        chart.append(
            {
                "label": date_format(month, "m.Y"),
                "income": row["income"],
                "expenses": row["expenses"],
            }
        )
        month = next_month(month)
    return chart[-limit:]


def get_expenses_by_category(queryset):
    """Lista słowników name i total, od największych wydatków."""
    rows = (
        queryset.filter(type=Transaction.Type.EXPENSE)
        .values("category__name")
        .annotate(total=Sum("amount"))
        .order_by("-total")
    )
    return [
        {"name": row["category__name"] or "Bez kategorii", "total": row["total"]} for row in rows
    ]


def get_budget_usage(budgets, month):
    """Budżety z dopisanymi spent, remaining i percent dla miesiąca (jego pierwszego dnia)."""
    spent = Sum(
        "category__transactions__amount",
        filter=Q(
            category__transactions__type=Transaction.Type.EXPENSE,
            category__transactions__date__gte=month,
            category__transactions__date__lt=next_month(month),
        ),
        default=Decimal(0),
    )
    # Jedno zapytanie dla wszystkich budżetów zamiast sumowania w pętli (N+1)
    budgets = list(budgets.select_related("category").annotate(spent=spent))
    for budget in budgets:
        budget.remaining = budget.amount - budget.spent
        # int ucina ułamek, więc 100% znaczy naprawdę wykorzystany budżet
        budget.percent = int(budget.spent * 100 / budget.amount)
    return budgets
