from datetime import date
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Budget, Category, Transaction
from .services import get_budget_usage, get_expenses_by_category, get_monthly_chart

User = get_user_model()


class BudgetTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("ala")
        self.client.force_login(self.user)
        self.food = Category.objects.create(user=self.user, name="Jedzenie")
        self.budget = Budget.objects.create(category=self.food, amount=Decimal("200"))
        self.list_url = reverse("transactions:budget_list")
        self.create_url = reverse("transactions:budget_create")

    def spend(self, amount, day, **fields):
        fields = {"category": self.food} | fields
        Transaction.objects.create(
            user=self.user, title="X", amount=Decimal(amount), date=day, **fields
        )

    def test_usage_counts_only_expenses_from_given_month(self):
        self.spend("50", date(2026, 2, 1))
        self.spend("100.50", date(2026, 2, 28))
        self.spend("1", date(2026, 1, 31))
        self.spend("2", date(2026, 3, 1))
        self.spend("4", date(2026, 2, 10), type=Transaction.Type.INCOME)
        self.spend("8", date(2026, 2, 10), category=None)
        # Drugi budżet, bez wydatków, nie zmienia liczby zapytań
        other = Category.objects.create(user=self.user, name="Transport")
        Budget.objects.create(category=other, amount=Decimal("10"))

        with self.assertNumQueries(1):
            food, transport = get_budget_usage(Budget.objects.all(), date(2026, 2, 1))
        self.assertEqual(food.spent, Decimal("150.50"))
        self.assertEqual(food.remaining, Decimal("49.50"))
        self.assertEqual(food.percent, 75)
        self.assertEqual((transport.spent, transport.percent), (0, 0))

    def test_list_shows_exceeded_budget(self):
        self.assertNotContains(self.client.get(self.list_url), "Budżet przekroczony")
        self.spend("250", timezone.localdate())
        response = self.client.get(self.list_url)
        self.assertContains(response, "Budżet przekroczony")
        self.assertContains(response, 'value="125"')

    def test_create_update_and_delete(self):
        fuel = Category.objects.create(user=self.user, name="Paliwo")
        data = {"category": fuel.pk, "amount": "300"}
        response = self.client.post(self.create_url, data, follow=True)
        self.assertRedirects(response, self.list_url)
        self.assertContains(response, "Dodano budżet kategorii „Paliwo”.")

        budget = fuel.budget
        url = reverse("transactions:budget_update", args=[budget.pk])
        self.assertRedirects(self.client.post(url, data | {"amount": "400"}), self.list_url)
        budget.refresh_from_db()
        self.assertEqual(budget.amount, Decimal("400"))

        url = reverse("transactions:budget_delete", args=[budget.pk])
        self.assertContains(self.client.get(url), "Czy na pewno")
        self.assertContains(self.client.post(url, follow=True), "Usunięto budżet")
        self.assertFalse(Budget.objects.filter(pk=budget.pk).exists())
        self.assertTrue(Category.objects.filter(pk=fuel.pk).exists())

    def test_category_can_have_only_one_budget(self):
        response = self.client.post(self.create_url, {"category": self.food.pk, "amount": "1"})
        self.assertEqual(list(response.context["form"].errors), ["category"])

    def test_category_delete_page_mentions_budget(self):
        url = reverse("transactions:category_delete", args=[self.food.pk])
        self.assertContains(self.client.get(url), "zniknie jej budżet")
        self.budget.delete()
        self.assertNotContains(self.client.get(url), "zniknie jej budżet")

    def test_other_user_has_no_access(self):
        self.client.force_login(User.objects.create_user("olek"))
        self.assertNotContains(self.client.get(self.list_url), "Jedzenie")
        for name in ["budget_update", "budget_delete"]:
            url = reverse(f"transactions:{name}", args=[self.budget.pk])
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 404)
                self.assertEqual(self.client.post(url, {"amount": "1"}).status_code, 404)
        self.budget.delete()
        response = self.client.post(self.create_url, {"category": self.food.pk, "amount": "1"})
        self.assertEqual(list(response.context["form"].errors), ["category"])

    def test_anonymous_user_is_sent_to_login(self):
        self.client.logout()
        self.assertRedirects(
            self.client.get(self.list_url), f"{reverse('login')}?next={self.list_url}"
        )


class ChartTests(TestCase):
    def month(self, year, month):
        return {"month": date(year, month, 1), "income": Decimal(1), "expenses": Decimal(2)}

    def test_chart_fills_missing_months(self):
        chart = get_monthly_chart([self.month(2026, 2), self.month(2025, 12)])
        self.assertEqual([row["label"] for row in chart], ["12.2025", "01.2026", "02.2026"])
        self.assertEqual([row["income"] for row in chart], [1, 0, 1])

    def test_chart_shows_at_most_12_latest_months(self):
        chart = get_monthly_chart([self.month(2026, 6), self.month(2024, 1)])
        self.assertEqual(len(chart), 12)
        self.assertEqual(chart[-1]["label"], "06.2026")

    def test_chart_without_data(self):
        self.assertEqual(get_monthly_chart([]), [])

    def test_expenses_by_category_and_page(self):
        user = User.objects.create_user("ala")
        # Nazwa próbuje zamknąć znacznik skryptu i wstrzyknąć własny
        evil = Category.objects.create(user=user, name="</script><script>alert(1)")
        for category, amount, type_ in [
            (evil, "5", "expense"),
            (evil, "6", "expense"),
            (None, "20", "expense"),
            (evil, "99", "income"),
        ]:
            Transaction.objects.create(
                user=user, title="X", amount=Decimal(amount), type=type_, category=category
            )
        self.assertEqual(
            get_expenses_by_category(user.transactions.all()),
            [{"name": "Bez kategorii", "total": 20}, {"name": evil.name, "total": 11}],
        )
        self.client.force_login(user)
        response = self.client.get(reverse("transactions:monthly_summary"))
        self.assertContains(response, 'id="category-data"')
        self.assertNotContains(response, "<script>alert(1)")
