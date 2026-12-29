from datetime import date, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient, APITestCase

from .models import Category, Transaction

User = get_user_model()


class ApiTestCase(APITestCase):
    """Wspólne dane: zalogowana Ala oraz rekordy Olka, których nie powinna zobaczyć."""

    def setUp(self):
        self.ala = User.objects.create_user("ala")
        self.olek = User.objects.create_user("olek")
        self.food = Category.objects.create(user=self.ala, name="Jedzenie")
        self.olek_category = Category.objects.create(user=self.olek, name="Hobby")
        self.lunch = self.add(self.ala, "Obiad", "45.50", date(2026, 1, 31), category=self.food)
        self.add(self.ala, "Wypłata", "5000", date(2026, 2, 1), type="income")
        self.guitar = self.add(self.olek, "Gitara", "900", date(2026, 1, 1))
        self.client.force_login(self.ala)
        self.list_url = reverse("api:transaction-list")
        self.lunch_url = reverse("api:transaction-detail", args=[self.lunch.pk])

    def add(self, user, title, amount, day, **fields):
        return Transaction.objects.create(
            user=user, title=title, amount=Decimal(amount), date=day, **fields
        )


class TransactionApiTests(ApiTestCase):
    def test_list(self):
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 2)
        lunch = response.json()["results"][1]
        # Kwota jest tekstem: liczba w JSON-ie trafiłaby w JavaScripcie do floata
        self.assertEqual(lunch["amount"], "45.50")
        self.assertEqual(lunch["category"], self.food.pk)
        self.assertEqual(lunch["category_name"], "Jedzenie")

    def test_create(self):
        data = {"title": "Bilet", "amount": "4.40", "category": self.food.pk, "user": self.olek.pk}
        response = self.client.post(self.list_url, data)
        self.assertEqual(response.status_code, 201)
        created = Transaction.objects.get(pk=response.data["id"])
        self.assertEqual(created.user, self.ala)
        self.assertEqual(created.type, Transaction.Type.EXPENSE)
        self.assertEqual(created.date, timezone.localdate())

    def test_update_and_delete(self):
        response = self.client.patch(self.lunch_url, {"title": "Kolacja", "category": None})
        self.assertEqual(response.status_code, 200)
        self.lunch.refresh_from_db()
        self.assertEqual((self.lunch.title, self.lunch.category), ("Kolacja", None))
        self.assertEqual(self.lunch.amount, Decimal("45.50"))

        self.assertEqual(self.client.delete(self.lunch_url).status_code, 204)
        self.assertEqual(self.client.get(self.lunch_url).status_code, 404)

    def test_invalid_data_returns_400(self):
        cases = {
            "title": "",
            "amount": "0",
            "type": "loan",
            "date": (timezone.localdate() + timedelta(days=1)).isoformat(),
            "category": self.olek_category.pk,
        }
        for field, value in cases.items():
            data = {"title": "X", "amount": "1", field: value}
            requests = {
                "POST": lambda data=data: self.client.post(self.list_url, data),
                "PATCH": lambda f=field, v=value: self.client.patch(self.lunch_url, {f: v}),
            }
            for method, send in requests.items():
                with self.subTest(field=field, method=method):
                    response = send()
                    self.assertEqual(response.status_code, 400)
                    self.assertEqual(list(response.data), [field])

    def test_foreign_transaction_returns_404(self):
        url = reverse("api:transaction-detail", args=[self.guitar.pk])
        for method in ["get", "put", "patch", "delete"]:
            with self.subTest(method=method):
                self.assertEqual(getattr(self.client, method)(url).status_code, 404)
        self.assertTrue(Transaction.objects.filter(pk=self.guitar.pk).exists())

    def test_filters(self):
        response = self.client.get(self.list_url, {"type": "income", "date_from": "2026-02-01"})
        self.assertEqual([t["title"] for t in response.data["results"]], ["Wypłata"])
        # Na pojedynczy rekord filtry nie działają
        self.assertEqual(self.client.get(self.lunch_url, {"type": "income"}).status_code, 200)

    def test_invalid_filter_returns_400(self):
        for url in [self.list_url, reverse("api:summary")]:
            for field, value in {"date_from": "wczoraj", "category": self.olek_category.pk}.items():
                with self.subTest(url=url, field=field):
                    response = self.client.get(url, {field: value})
                    self.assertEqual(response.status_code, 400)
                    self.assertEqual(list(response.data), [field])

    def test_pagination_keeps_filters_and_query_count(self):
        for number in range(25):
            self.add(self.ala, f"Zakup {number}", "1", date(2026, 3, 1), category=self.food)
        # sesja, użytkownik, liczba rekordów, strona z kategoriami
        with self.assertNumQueries(4):
            first = self.client.get(self.list_url, {"date_from": "2026-03-01"}).data
        self.assertEqual((first["count"], len(first["results"])), (25, 20))
        self.assertIn("date_from=2026-03-01", first["next"])
        self.assertEqual(len(self.client.get(first["next"]).data["results"]), 5)


class CategoryApiTests(ApiTestCase):
    def setUp(self):
        super().setUp()
        self.list_url = reverse("api:category-list")
        self.food_url = reverse("api:category-detail", args=[self.food.pk])

    def test_crud(self):
        response = self.client.get(self.list_url)
        self.assertEqual(response.json(), [{"id": self.food.pk, "name": "Jedzenie"}])
        # Olek też ma "Hobby", ale nazwa jest unikalna tylko w ramach użytkownika
        response = self.client.post(self.list_url, {"name": "Hobby"})
        self.assertEqual(response.status_code, 201)
        self.assertTrue(self.ala.categories.filter(name="Hobby").exists())
        # Zapis bez zmiany nazwy nie koliduje sam ze sobą
        self.assertEqual(self.client.put(self.food_url, {"name": "Jedzenie"}).status_code, 200)
        self.assertEqual(self.client.delete(self.food_url).status_code, 204)

    def test_duplicate_name_returns_400(self):
        response = self.client.post(self.list_url, {"name": "Jedzenie"})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(list(response.data), ["name"])

    def test_foreign_category_returns_404(self):
        url = reverse("api:category-detail", args=[self.olek_category.pk])
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.delete(url).status_code, 404)


class SummaryApiTests(ApiTestCase):
    def test_summary(self):
        response = self.client.get(reverse("api:summary"))
        self.assertEqual(response.status_code, 200)
        january = {"income": "0.00", "expenses": "45.50", "balance": "-45.50"}
        february = {"income": "5000.00", "expenses": "0.00", "balance": "5000.00"}
        self.assertEqual(
            response.json(),
            {
                "income": "5000.00",
                "expenses": "45.50",
                "balance": "4954.50",
                "months": [{**february, "month": "2026-02-01"}, {**january, "month": "2026-01-01"}],
                "categories": [{"name": "Jedzenie", "total": "45.50"}],
            },
        )

    def test_summary_follows_filters(self):
        response = self.client.get(reverse("api:summary"), {"type": "expense"})
        self.assertEqual(response.data["balance"], "-45.50")
        self.assertEqual(len(response.data["months"]), 1)


class AccessTests(ApiTestCase):
    def test_anonymous_user_gets_403(self):
        self.client.logout()
        names = ["transaction-list", "category-list", "summary", "api-root"]
        for url in [*(reverse(f"api:{name}") for name in names), self.lunch_url]:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 403)
        self.assertEqual(self.client.post(self.list_url, {"title": "X"}).status_code, 403)

    def test_write_without_csrf_token_gets_403(self):
        client = APIClient(enforce_csrf_checks=True)
        client.force_login(self.ala)
        self.assertEqual(client.get(self.list_url).status_code, 200)
        self.assertEqual(client.delete(self.lunch_url).status_code, 403)
        self.assertTrue(Transaction.objects.filter(pk=self.lunch.pk).exists())

    def test_docs_are_available(self):
        self.assertContains(self.client.get(reverse("api:docs")), "swagger-ui")
        self.assertContains(self.client.get(reverse("api:schema")), "/api/summary/")
