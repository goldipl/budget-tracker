from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from .models import Category, Transaction


class TransactionTests(TestCase):
    """Każdy test działa na osobnej, pustej bazie testowej - prawdziwa baza jest bezpieczna."""

    def setUp(self):
        # setUp uruchamia się przed KAŻDYM testem
        food = Category.objects.create(name="Jedzenie")
        self.salary = Transaction.objects.create(
            title="Wypłata", amount=Decimal("5000.00"), type=Transaction.Type.INCOME
        )
        self.lunch = Transaction.objects.create(
            title="Obiad", amount=Decimal("45.50"), type=Transaction.Type.EXPENSE, category=food
        )

    def test_signed_amount(self):
        self.assertEqual(self.salary.signed_amount, Decimal("5000.00"))
        self.assertEqual(self.lunch.signed_amount, Decimal("-45.50"))

    def test_list_view_shows_transactions_and_balance(self):
        response = self.client.get(reverse("transactions:list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Wypłata")
        self.assertContains(response, "Obiad")
        self.assertEqual(response.context["balance"], Decimal("4954.50"))

    def test_detail_view(self):
        response = self.client.get(self.lunch.get_absolute_url())
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Jedzenie")

    def test_detail_view_404_for_missing_transaction(self):
        response = self.client.get(reverse("transactions:detail", args=[9999]))
        self.assertEqual(response.status_code, 404)
