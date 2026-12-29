from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema, extend_schema_view
from rest_framework import viewsets
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from ..forms import TransactionFilterForm
from ..models import Category, Transaction
from ..services import (
    filter_transactions,
    get_expenses_by_category,
    get_monthly_summary,
    get_totals,
)
from .serializers import CategorySerializer, SummarySerializer, TransactionSerializer

# Opis filtrów dla dokumentacji; samo filtrowanie jest w filter_by_query_params()
FILTER_PARAMETERS = [
    OpenApiParameter("date_from", OpenApiTypes.DATE, description="Od tej daty włącznie"),
    OpenApiParameter("date_to", OpenApiTypes.DATE, description="Do tej daty włącznie"),
    OpenApiParameter("category", OpenApiTypes.INT, description="Id kategorii"),
    OpenApiParameter("type", OpenApiTypes.STR, enum=Transaction.Type.values),
]


def filter_by_query_params(request, queryset):
    """Te same filtry co na stronie, ale błędna wartość daje 400 zamiast pominięcia.

    Program nie zobaczy komunikatu przy polu, a ciche pominięcie filtra dałoby mu złe dane.
    """
    form = TransactionFilterForm(request.query_params, user=request.user)
    if not form.is_valid():
        raise ValidationError({field: list(errors) for field, errors in form.errors.items()})
    return filter_transactions(queryset, **form.cleaned_data)


class OwnerViewSet(viewsets.ModelViewSet):
    """Lista, szczegóły, dodawanie, edycja i usuwanie własnych rekordów.

    To odpowiednik OwnerMixin: cudzy rekord nie trafia do querysetu, więc daje 404.
    Logowania wymaga DEFAULT_PERMISSION_CLASSES w ustawieniach.
    """

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            # Generator dokumentacji wywołuje widok bez zalogowanego użytkownika
            return self.queryset.none()
        return self.queryset.filter(user=self.request.user)

    def perform_create(self, serializer):
        # Właściciela ustawia serwer, pole "user" w danych jest ignorowane
        serializer.save(user=self.request.user)


class CategoryViewSet(OwnerViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    # Kategorii jest mało, a formularz potrzebuje wszystkich naraz
    pagination_class = None


@extend_schema_view(list=extend_schema(parameters=FILTER_PARAMETERS))
class TransactionViewSet(OwnerViewSet):
    queryset = Transaction.objects.select_related("category")
    serializer_class = TransactionSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        # Filtry dotyczą tylko listy: ?type=income nie może ukryć szczegółów wydatku
        if self.action == "list" and not getattr(self, "swagger_fake_view", False):
            queryset = filter_by_query_params(self.request, queryset)
        return queryset


class SummaryView(APIView):
    """Przychody, wydatki i saldo: razem i w podziale na miesiące."""

    @extend_schema(parameters=FILTER_PARAMETERS, responses=SummarySerializer)
    def get(self, request):
        transactions = filter_by_query_params(request, request.user.transactions.all())
        summary = get_totals(transactions) | {
            "months": get_monthly_summary(transactions),
            "categories": get_expenses_by_category(transactions),
        }
        return Response(SummarySerializer(summary).data)
