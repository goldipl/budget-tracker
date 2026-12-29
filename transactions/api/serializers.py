"""Serializery: zamiana modeli na JSON i walidacja danych przychodzących.

Pełnią w API tę samą rolę co formularze na stronie.
"""

from copy import copy

from django.core.exceptions import ValidationError as ModelValidationError
from rest_framework import serializers

from ..models import Category, Transaction


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "name"]

    def validate_name(self, name):
        # Jak w CategoryForm: pola user nie ma w danych, więc unikalność sprawdzamy sami
        same_name = Category.objects.filter(user=self.context["request"].user, name=name)
        if self.instance:
            same_name = same_name.exclude(pk=self.instance.pk)
        if same_name.exists():
            raise serializers.ValidationError("Masz już kategorię o tej nazwie.")
        return name


class OwnCategoryField(serializers.PrimaryKeyRelatedField):
    """Id kategorii zalogowanego użytkownika. Cudze id daje ten sam błąd co nieistniejące."""

    def get_queryset(self):
        return super().get_queryset().filter(user=self.context["request"].user)


class TransactionSerializer(serializers.ModelSerializer):
    category = OwnCategoryField(queryset=Category.objects.all(), required=False, allow_null=True)
    # Nazwa tylko do odczytu, żeby klient nie musiał osobno pobierać kategorii
    category_name = serializers.CharField(
        source="category.name", read_only=True, allow_null=True, default=None
    )

    class Meta:
        model = Transaction
        fields = [
            "id",
            "title",
            "amount",
            "type",
            "category",
            "category_name",
            "date",
            "description",
            "created_at",
        ]
        read_only_fields = ["created_at"]

    def validate(self, attrs):
        # W odróżnieniu od ModelForm serializer nie wywołuje clean() modelu.
        # Robimy to sami, żeby reguły (np. data z przyszłości) były w jednym miejscu.
        # Przy PATCH brakujące pola bierzemy z kopii zapisanego rekordu.
        if self.instance:
            transaction = copy(self.instance)
        else:
            transaction = Transaction(user=self.context["request"].user)
        for field, value in attrs.items():
            setattr(transaction, field, value)
        try:
            transaction.clean()
        except ModelValidationError as error:
            raise serializers.ValidationError(error.message_dict) from error
        return attrs


# Zwykłe serializery: te dane nie są rekordami z bazy, tylko wynikami z services.py


class TotalsSerializer(serializers.Serializer):
    income = serializers.DecimalField(max_digits=None, decimal_places=2)
    expenses = serializers.DecimalField(max_digits=None, decimal_places=2)
    balance = serializers.DecimalField(max_digits=None, decimal_places=2)


class MonthSerializer(TotalsSerializer):
    month = serializers.DateField(help_text="Pierwszy dzień miesiąca")


class CategoryTotalSerializer(serializers.Serializer):
    name = serializers.CharField()
    total = serializers.DecimalField(max_digits=None, decimal_places=2)


class SummarySerializer(TotalsSerializer):
    months = MonthSerializer(many=True)
    categories = CategoryTotalSerializer(many=True, help_text="Wydatki, od największych")
