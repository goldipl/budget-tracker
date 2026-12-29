from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.urls import reverse
from django.utils import timezone


class Category(models.Model):
    """Kategoria transakcji, np. 'Jedzenie', 'Transport', 'Wypłata'."""

    name = models.CharField("nazwa", max_length=50, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "kategoria"
        verbose_name_plural = "kategorie"

    def __str__(self):
        # Tak obiekt będzie wyświetlany w adminie, w formularzach i w szablonach
        return self.name


class Transaction(models.Model):
    """Pojedynczy przychód albo wydatek."""

    class Type(models.TextChoices):
        # wartość w bazie, etykieta dla ludzi
        INCOME = "income", "Przychód"
        EXPENSE = "expense", "Wydatek"

    title = models.CharField("tytuł", max_length=100)
    # Do pieniędzy ZAWSZE DecimalField, nigdy FloatField (float: 0.1 + 0.2 != 0.3)
    amount = models.DecimalField(
        "kwota",
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
    )
    type = models.CharField("typ", max_length=7, choices=Type.choices, default=Type.EXPENSE)
    # Relacja wiele-do-jednego: wiele transakcji -> jedna kategoria.
    # SET_NULL: usunięcie kategorii nie usuwa transakcji, tylko czyści pole.
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="transactions",
        verbose_name="kategoria",
    )
    date = models.DateField("data", default=timezone.localdate)
    description = models.TextField("opis", blank=True)
    created_at = models.DateTimeField("utworzono", auto_now_add=True)

    class Meta:
        ordering = ["-date", "-created_at"]  # najnowsze na górze
        verbose_name = "transakcja"
        verbose_name_plural = "transakcje"

    def __str__(self):
        return f"{self.title} ({self.signed_amount} zł)"

    def get_absolute_url(self):
        # Kanoniczny adres obiektu - używany w szablonach i przez admina ("Pokaż na stronie")
        return reverse("transactions:detail", args=[self.pk])

    def clean(self):
        # Reguła jest w modelu, więc działa i w naszych formularzach, i w adminie.
        # Uwaga: samo save() ani objects.create() nie wywołują clean().
        super().clean()
        if self.date and self.date > timezone.localdate():
            raise ValidationError({"date": "Data nie może być z przyszłości."})

    @property
    def signed_amount(self):
        """Kwota ze znakiem: wydatki ujemne, przychody dodatnie."""
        return self.amount if self.type == self.Type.INCOME else -self.amount
