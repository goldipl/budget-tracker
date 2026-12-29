from datetime import date, timedelta
from decimal import Decimal
from io import StringIO

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.management import CommandError, call_command
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import Client, TestCase, TransactionTestCase
from django.urls import reverse
from django.utils import timezone

from .models import Category, Transaction
from .services import get_monthly_summary, get_totals

User = get_user_model()


class TransactionTests(TestCase):
    """Każdy test działa na osobnej, pustej bazie testowej - prawdziwa baza jest bezpieczna."""

    def setUp(self):
        # setUp uruchamia się przed KAŻDYM testem
        self.user = User.objects.create_user("ala", password="tajne-haslo-1")
        self.client.force_login(self.user)
        food = Category.objects.create(user=self.user, name="Jedzenie")
        self.salary = Transaction.objects.create(
            user=self.user, title="Wypłata", amount=Decimal("5000.00"), type=Transaction.Type.INCOME
        )
        self.lunch = Transaction.objects.create(
            user=self.user,
            title="Obiad",
            amount=Decimal("45.50"),
            type=Transaction.Type.EXPENSE,
            category=food,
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


class TransactionFormTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("ala", password="tajne-haslo-1")
        self.client.force_login(self.user)
        self.food = Category.objects.create(user=self.user, name="Jedzenie")
        self.lunch = Transaction.objects.create(
            user=self.user, title="Obiad", amount=Decimal("45.50"), category=self.food
        )
        self.list_url = reverse("transactions:list")
        self.create_url = reverse("transactions:create")
        self.update_url = reverse("transactions:update", args=[self.lunch.pk])
        self.delete_url = reverse("transactions:delete", args=[self.lunch.pk])

    def form_data(self, **changes):
        """Poprawne dane formularza; test podmienia tylko to, co sprawdza."""
        data = {
            "title": "Bilet",
            "amount": "4.40",
            "type": Transaction.Type.EXPENSE,
            "category": self.food.pk,
            "date": timezone.localdate().isoformat(),
            "description": "",
        }
        return data | changes

    def test_create_redirects_and_saves(self):
        response = self.client.post(self.create_url, self.form_data())
        self.assertRedirects(response, self.list_url)
        created = Transaction.objects.get(title="Bilet")
        self.assertEqual(created.amount, Decimal("4.40"))
        self.assertEqual(created.category, self.food)

    def test_success_message_is_shown_once(self):
        response = self.client.post(self.create_url, self.form_data(), follow=True)
        self.assertContains(response, "Dodano transakcję „Bilet”.")
        self.assertNotContains(self.client.get(self.list_url), "Dodano transakcję")

    def test_invalid_data_returns_form_with_errors(self):
        tomorrow = timezone.localdate() + timedelta(days=1)
        cases = {
            "title": "",
            "amount": "0",
            "type": "loan",
            "category": 9999,
            "date": tomorrow.isoformat(),
        }
        for field, value in cases.items():
            with self.subTest(field=field):
                response = self.client.post(self.create_url, self.form_data(**{field: value}))
                # 200, a nie przekierowanie: ta sama strona z błędami
                self.assertEqual(response.status_code, 200)
                self.assertEqual(list(response.context["form"].errors), [field])
        self.assertEqual(Transaction.objects.count(), 1)

    def test_update_form_is_prefilled(self):
        response = self.client.get(self.update_url)
        self.assertContains(response, 'value="Obiad"')
        # Data w formacie ISO, inaczej przeglądarka pokaże puste pole
        self.assertContains(response, f'value="{self.lunch.date.isoformat()}"')

    def test_update_redirects_to_detail_and_saves(self):
        response = self.client.post(self.update_url, self.form_data(title="Kolacja"))
        self.assertRedirects(response, self.lunch.get_absolute_url())
        self.lunch.refresh_from_db()
        self.assertEqual(self.lunch.title, "Kolacja")

    def test_invalid_update_does_not_change_transaction(self):
        response = self.client.post(self.update_url, self.form_data(amount="-5"))
        self.assertEqual(response.status_code, 200)
        self.lunch.refresh_from_db()
        self.assertEqual(self.lunch.amount, Decimal("45.50"))

    def test_delete_asks_for_confirmation_first(self):
        response = self.client.get(self.delete_url)
        self.assertContains(response, "Czy na pewno")
        self.assertTrue(Transaction.objects.filter(pk=self.lunch.pk).exists())

    def test_delete_removes_transaction(self):
        response = self.client.post(self.delete_url, follow=True)
        self.assertRedirects(response, self.list_url)
        self.assertContains(response, "Usunięto transakcję „Obiad”.")
        self.assertFalse(Transaction.objects.filter(pk=self.lunch.pk).exists())

    def test_post_without_csrf_token_is_rejected(self):
        # Klient testowy domyślnie pomija sprawdzanie CSRF, tu je włączamy
        response = Client(enforce_csrf_checks=True).post(self.create_url, self.form_data())
        self.assertEqual(response.status_code, 403)


class CategoryViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("ala", password="tajne-haslo-1")
        self.client.force_login(self.user)
        self.food = Category.objects.create(user=self.user, name="Jedzenie")
        self.lunch = Transaction.objects.create(
            user=self.user, title="Obiad", amount=Decimal("45.50"), category=self.food
        )
        self.list_url = reverse("transactions:category_list")
        self.create_url = reverse("transactions:category_create")

    def test_list_shows_transaction_count(self):
        response = self.client.get(self.list_url)
        self.assertContains(response, "Jedzenie")
        self.assertEqual(response.context["categories"][0].transaction_count, 1)

    def test_create(self):
        response = self.client.post(self.create_url, {"name": "Transport"}, follow=True)
        self.assertRedirects(response, self.list_url)
        self.assertContains(response, "Dodano kategorię „Transport”.")
        self.assertTrue(Category.objects.filter(name="Transport").exists())

    def test_duplicate_name_is_rejected(self):
        response = self.client.post(self.create_url, {"name": "Jedzenie"})
        self.assertEqual(response.status_code, 200)
        self.assertIn("name", response.context["form"].errors)
        self.assertEqual(Category.objects.count(), 1)

    def test_update(self):
        url = reverse("transactions:category_update", args=[self.food.pk])
        response = self.client.post(url, {"name": "Zakupy"})
        self.assertRedirects(response, self.list_url)
        self.food.refresh_from_db()
        self.assertEqual(self.food.name, "Zakupy")

    def test_delete_keeps_transactions(self):
        url = reverse("transactions:category_delete", args=[self.food.pk])
        self.assertContains(self.client.get(url), "zostaną bez kategorii")
        response = self.client.post(url, follow=True)
        self.assertRedirects(response, self.list_url)
        self.assertContains(response, "Usunięto kategorię „Jedzenie”.")
        self.lunch.refresh_from_db()
        self.assertIsNone(self.lunch.category)


class DataIsolationTests(TestCase):
    """Ala jest zalogowana i próbuje dostać się do danych Olka."""

    def setUp(self):
        self.ala = User.objects.create_user("ala", password="tajne-haslo-1")
        self.olek = User.objects.create_user("olek", password="tajne-haslo-2")
        self.olek_category = Category.objects.create(user=self.olek, name="Hobby Olka")
        self.olek_transaction = Transaction.objects.create(
            user=self.olek, title="Gitara Olka", amount=Decimal("900"), category=self.olek_category
        )
        self.client.force_login(self.ala)
        self.form_data = {
            "title": "Zmienione",
            "amount": "1",
            "type": Transaction.Type.EXPENSE,
            "date": timezone.localdate().isoformat(),
        }

    def object_urls(self):
        """Wszystkie adresy, które działają na konkretnym rekordzie."""
        for name in ["detail", "update", "delete"]:
            yield reverse(f"transactions:{name}", args=[self.olek_transaction.pk])
        for name in ["category_update", "category_delete"]:
            yield reverse(f"transactions:{name}", args=[self.olek_category.pk])

    def test_foreign_objects_return_404(self):
        for url in self.object_urls():
            with self.subTest(url=url, method="GET"):
                self.assertEqual(self.client.get(url).status_code, 404)

    def test_foreign_objects_cannot_be_changed_or_deleted(self):
        for url in self.object_urls():
            if url == self.olek_transaction.get_absolute_url():
                continue  # szczegóły nie obsługują POST
            with self.subTest(url=url, method="POST"):
                response = self.client.post(url, self.form_data | {"name": "Zmienione"})
                self.assertEqual(response.status_code, 404)
        self.olek_transaction.refresh_from_db()
        self.olek_category.refresh_from_db()
        self.assertEqual(self.olek_transaction.title, "Gitara Olka")
        self.assertEqual(self.olek_category.name, "Hobby Olka")

    def test_lists_and_totals_show_only_own_data(self):
        response = self.client.get(reverse("transactions:list"))
        self.assertNotContains(response, "Gitara Olka")
        self.assertEqual(response.context["expenses"], 0)
        response = self.client.get(reverse("transactions:category_list"))
        self.assertNotContains(response, "Hobby Olka")

    def test_foreign_category_is_not_offered_or_accepted(self):
        url = reverse("transactions:create")
        self.assertNotContains(self.client.get(url), "Hobby Olka")
        response = self.client.post(url, self.form_data | {"category": self.olek_category.pk})
        self.assertEqual(list(response.context["form"].errors), ["category"])

    def test_new_records_belong_to_logged_in_user(self):
        # Dopisane w żądaniu pole "user" ma zostać zignorowane
        self.client.post(reverse("transactions:create"), self.form_data | {"user": self.olek.pk})
        self.assertEqual(Transaction.objects.get(title="Zmienione").user, self.ala)

    def test_two_users_can_have_category_with_same_name(self):
        self.client.post(reverse("transactions:category_create"), {"name": "Hobby Olka"})
        self.assertEqual(Category.objects.filter(name="Hobby Olka").count(), 2)

    def test_model_rejects_foreign_category(self):
        # Tę regułę widać w adminie, gdzie można wybrać dowolną kategorię
        transaction = Transaction(
            user=self.ala, title="X", amount=Decimal("1"), category=self.olek_category
        )
        with self.assertRaises(ValidationError) as caught:
            transaction.full_clean()
        self.assertEqual(list(caught.exception.message_dict), ["category"])

    def test_anonymous_user_is_sent_to_login(self):
        self.client.logout()
        list_names = ["list", "create", "monthly_summary", "category_list", "category_create"]
        urls = [reverse(f"transactions:{name}") for name in list_names]
        for url in [*urls, *self.object_urls()]:
            with self.subTest(url=url):
                self.assertRedirects(self.client.get(url), f"{reverse('login')}?next={url}")


class AssignUserMigrationTests(TransactionTestCase):
    """Cofa bazę do migracji 0001, tworzy stare dane i migruje z powrotem."""

    def migrate(self, name):
        executor = MigrationExecutor(connection)
        targets = [("accounts", "0001_initial"), ("transactions", name)]
        executor.migrate(targets)
        return executor.loader.project_state(targets).apps

    def setUp(self):
        # Pozostałe testy potrzebują najnowszego schematu, także gdy ten się nie uda
        latest = MigrationExecutor(connection).loader.graph.leaf_nodes()
        self.addCleanup(lambda: MigrationExecutor(connection).migrate(latest))
        old_apps = self.migrate("0001_initial")
        category = old_apps.get_model("transactions", "Category").objects.create(name="Jedzenie")
        old_apps.get_model("transactions", "Transaction").objects.create(
            title="Obiad", amount=Decimal("45.50"), category=category
        )

    def owners(self):
        apps = self.migrate("0004_require_user")
        return [
            apps.get_model("transactions", model).objects.get().user.username
            for model in ["Category", "Transaction"]
        ]

    def test_records_go_to_superuser(self):
        User.objects.create_user("ala")
        User.objects.create_superuser("admin")
        self.assertEqual(self.owners(), ["admin", "admin"])

    def test_legacy_account_is_created_when_there_are_no_users(self):
        self.assertEqual(self.owners(), ["legacy", "legacy"])
        self.assertFalse(User.objects.get().has_usable_password())


class FilterAndPaginationTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("ala")
        self.client.force_login(self.user)
        self.food = Category.objects.create(user=self.user, name="Jedzenie")
        self.url = reverse("transactions:list")
        self.add("Styczeń", date(2026, 1, 31), category=self.food)
        self.add("Luty", date(2026, 2, 1))
        self.add("Premia", date(2026, 2, 28), type=Transaction.Type.INCOME)

    def add(self, title, day, **fields):
        return Transaction.objects.create(
            user=self.user, title=title, amount=Decimal("10"), date=day, **fields
        )

    def test_filters(self):
        cases = [
            ({}, ["Premia", "Luty", "Styczeń"]),
            # Daty graniczne należą do zakresu
            ({"date_from": "2026-02-01"}, ["Premia", "Luty"]),
            ({"date_to": "2026-02-01"}, ["Luty", "Styczeń"]),
            ({"category": self.food.pk}, ["Styczeń"]),
            ({"type": "income"}, ["Premia"]),
            ({"date_from": "2026-02-01", "type": "expense"}, ["Luty"]),
        ]
        for params, expected in cases:
            with self.subTest(params=params):
                response = self.client.get(self.url, params)
                self.assertEqual([t.title for t in response.context["transactions"]], expected)

    def test_totals_follow_filters(self):
        response = self.client.get(self.url, {"date_from": "2026-02-01"})
        self.assertEqual(response.context["income"], Decimal("10"))
        self.assertEqual(response.context["expenses"], Decimal("10"))

    def test_invalid_filter_shows_error_and_is_ignored(self):
        cases = {
            "date_from": {"date_from": "wczoraj"},
            "date_to": {"date_from": "2026-01-01", "date_to": "2025-01-01"},
            "category": {"category": "9999"},
            "type": {"type": "loan"},
        }
        for field, params in cases.items():
            with self.subTest(field=field):
                response = self.client.get(self.url, params)
                self.assertEqual(list(response.context["filter_form"].errors), [field])
                self.assertEqual(len(response.context["transactions"]), 3)

    def test_foreign_category_is_not_offered_or_accepted(self):
        foreign = Category.objects.create(user=User.objects.create_user("olek"), name="Hobby Olka")
        response = self.client.get(self.url, {"category": foreign.pk})
        self.assertNotContains(response, "Hobby Olka")
        self.assertIn("category", response.context["filter_form"].errors)

    def test_pagination_keeps_filters_and_totals(self):
        for number in range(25):
            self.add(f"Zakup {number}", date(2026, 3, 1))
        params = {"date_from": "2026-03-01", "type": "expense"}
        first = self.client.get(self.url, params)
        self.assertContains(first, "Strona 1 z 2")
        self.assertContains(first, "?date_from=2026-03-01&amp;type=expense&amp;page=2")

        second = self.client.get(self.url, params | {"page": 2})
        self.assertEqual(len(second.context["transactions"]), 5)
        # Suma ze wszystkich stron, nie z bieżącej
        self.assertEqual(second.context["expenses"], Decimal("250"))
        # Każda transakcja jest dokładnie na jednej stronie
        titles = {t.title for r in [first, second] for t in r.context["transactions"]}
        self.assertEqual(len(titles), 25)

    def test_query_count_does_not_grow_with_data(self):
        for number in range(30):
            self.add(f"Zakup {number}", date(2026, 3, 1), category=self.food)
        # sesja, użytkownik, liczba rekordów do paginacji, sumy, kategorie w filtrze, lista
        with self.assertNumQueries(6):
            self.client.get(self.url)


class SummaryTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("ala")
        rows = [
            (self.user, "100.10", "income", date(2026, 1, 1)),
            (self.user, "30.20", "expense", date(2026, 1, 31)),
            (self.user, "5.05", "expense", date(2026, 1, 31)),
            (self.user, "40", "expense", date(2026, 3, 15)),
            # Ten sam miesiąc w innym roku to osobny wiersz
            (self.user, "7", "expense", date(2025, 1, 15)),
            (User.objects.create_user("olek"), "999", "income", date(2026, 1, 1)),
        ]
        for user, amount, type_, day in rows:
            Transaction.objects.create(
                user=user, title="X", amount=Decimal(amount), type=type_, date=day
            )

    def test_totals_use_one_query(self):
        with self.assertNumQueries(1):
            totals = get_totals(self.user.transactions.all())
        self.assertEqual(
            totals,
            {
                "income": Decimal("100.10"),
                "expenses": Decimal("82.25"),
                "balance": Decimal("17.85"),
            },
        )

    def test_totals_are_zero_without_transactions(self):
        totals = get_totals(Transaction.objects.none())
        self.assertEqual(totals, {"income": 0, "expenses": 0, "balance": 0})

    def test_monthly_summary(self):
        with self.assertNumQueries(1):
            months = get_monthly_summary(self.user.transactions.all())
        self.assertEqual(
            [tuple(month.values()) for month in months],
            [
                (date(2026, 3, 1), Decimal("0"), Decimal("40"), Decimal("-40")),
                (date(2026, 1, 1), Decimal("100.10"), Decimal("35.25"), Decimal("64.85")),
                (date(2025, 1, 1), Decimal("0"), Decimal("7"), Decimal("-7")),
            ],
        )

    def test_monthly_page_shows_only_own_data(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("transactions:monthly_summary"))
        self.assertEqual(len(response.context["months"]), 3)
        self.assertNotContains(response, "999")


class SeedDemoTests(TestCase):
    def test_adds_valid_transactions_for_given_user(self):
        user = User.objects.create_user("ala")
        call_command("seed_demo", "ala", stdout=StringIO())
        self.assertEqual(user.transactions.count(), 81)
        for transaction in user.transactions.all():
            transaction.full_clean()  # bulk_create nie uruchamia walidacji

    def test_unknown_user(self):
        with self.assertRaises(CommandError):
            call_command("seed_demo", "nikt")
