"""Filtrowanie i liczenie podsumowań.

Funkcje nie wiedzą nic o żądaniach HTTP ani szablonach: dostają queryset i zwracają dane.
Dzięki temu w etapie 7 to samo API zwróci te same liczby co strona.
"""

from decimal import Decimal

from django.db.models import Q, Sum
from django.db.models.functions import TruncMonth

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
