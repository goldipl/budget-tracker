from datetime import date, timedelta
from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .csv_io import import_transactions
from .forms import ImportForm
from .models import Category, Transaction

User = get_user_model()
HEADER = "data;tytuł;kwota;typ;kategoria;opis\n"


class ExportTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("ala")
        self.client.force_login(self.user)
        self.food = Category.objects.create(user=self.user, name="Jedzenie")
        self.add("Obiad", category=self.food)
        self.add("Wypłata", type=Transaction.Type.INCOME)

    def add(self, title, **fields):
        fields = {"user": self.user, "amount": Decimal("45.50"), "date": date(2026, 1, 2)} | fields
        return Transaction.objects.create(title=title, **fields)

    def export(self, **params):
        response = self.client.get(reverse("transactions:export"), params)
        self.assertIn("attachment", response["Content-Disposition"])
        return response.content

    def test_export_format(self):
        content = self.export(type="expense")
        self.assertTrue(content.startswith(b"\xef\xbb\xbf"))
        self.assertEqual(
            content.decode("utf-8-sig").splitlines(),
            [HEADER.strip(), "2026-01-02;Obiad;45,50;Wydatek;Jedzenie;"],
        )

    def test_export_contains_all_pages_but_only_own_data(self):
        for number in range(30):
            self.add(f"Zakup {number}")
        self.add("Cudze", user=User.objects.create_user("olek"))
        content = self.export().decode("utf-8-sig")
        self.assertEqual(len(content.splitlines()), 33)
        self.assertNotIn("Cudze", content)

    def test_formulas_are_escaped(self):
        self.add("=1+1")
        self.assertIn(";'=1+1;", self.export().decode("utf-8-sig"))

    def test_exported_file_can_be_imported(self):
        self.add('=SUMA(A1); "cudzysłów"', description="dwie\nlinie")
        self.add("'apostrof")
        content = self.export()
        olek = User.objects.create_user("olek")
        self.assertEqual(import_transactions(content, olek), (4, []))

        def data(user):
            rows = user.transactions.values_list(
                "title", "amount", "type", "date", "category__name", "description"
            )
            return sorted((*row[:5], "\n".join(row[5].splitlines())) for row in map(tuple, rows))

        self.assertEqual(
            [tuple(map(str, row)) for row in data(olek)],
            [tuple(map(str, row)) for row in data(self.user)],
        )
        # Kategorie są skopiowane, a nie współdzielone z drugim użytkownikiem
        self.assertEqual(olek.categories.get().name, "Jedzenie")


class ImportTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("ala")
        self.client.force_login(self.user)
        self.url = reverse("transactions:import")

    def run_import(self, text, encoding="utf-8"):
        return import_transactions(text.encode(encoding), self.user)

    def upload(self, text):
        file = SimpleUploadedFile("plik.csv", text.encode())
        return self.client.post(self.url, {"file": file}, follow=True)

    def test_upload_saves_and_redirects(self):
        food = Category.objects.create(user=self.user, name="Jedzenie")
        rows = "2026-01-02;Obiad;45,50;Wydatek;Jedzenie;\n2026-01-03;Bilet;4;Wydatek;Transport;\n"
        response = self.upload(HEADER + rows)
        self.assertRedirects(response, reverse("transactions:list"))
        self.assertContains(response, "Zaimportowano transakcje: 2.")
        self.assertEqual(self.user.transactions.get(title="Obiad").category, food)
        self.assertEqual(self.user.transactions.get(title="Bilet").category.name, "Transport")

    def test_excel_variants(self):
        cases = {
            "polskie daty i spacja w kwocie": (
                HEADER + "02.01.2026;Żółw;1 234,50;wydatek;;",
                "utf-8",
            ),
            "kodowanie Windows": (HEADER + "2026-01-02;Żółw;1234,50;Wydatek;;", "cp1250"),
            "przecinki": ('Data,Tytuł,Kwota,Typ\n2026-01-02,Żółw,"1234,50",expense', "utf-8"),
            "puste wiersze": (HEADER + "2026-01-02;Żółw;1234,50;Wydatek;;\n;;;;;\n\n", "utf-8"),
        }
        for name, (text, encoding) in cases.items():
            with self.subTest(name):
                Transaction.objects.all().delete()
                self.assertEqual(self.run_import(text, encoding), (1, []))
                saved = Transaction.objects.get()
                self.assertEqual(saved.title, "Żółw")
                self.assertEqual(saved.amount, Decimal("1234.50"))
                self.assertEqual(saved.date, date(2026, 1, 2))

    def test_one_bad_row_blocks_whole_import(self):
        rows = "2026-01-02;Obiad;45,50;Wydatek;Nowa;\n2026-01-03;;abc;Wydatek;;\n"
        response = self.upload(HEADER + rows)
        errors = response.context["import_errors"]
        self.assertEqual(len(errors), 2)
        self.assertTrue(errors[0].startswith("Wiersz 3, tytuł:"))
        self.assertTrue(errors[1].startswith("Wiersz 3, kwota:"))
        self.assertContains(response, "Nic nie zaimportowano")
        self.assertFalse(Transaction.objects.exists())
        self.assertFalse(Category.objects.exists())

    def test_invalid_values(self):
        tomorrow = (timezone.localdate() + timedelta(days=1)).isoformat()
        cases = {
            "data": f"{tomorrow};X;1;Wydatek;;",
            "kwota": "2026-01-02;X;NaN;Wydatek;;",
            "typ": "2026-01-02;X;1;Pożyczka;;",
            "kategoria": f"2026-01-02;X;1;Wydatek;{'k' * 51};",
        }
        for column, row in cases.items():
            with self.subTest(column=column):
                count, errors = self.run_import(HEADER + row)
                self.assertEqual((count, len(errors)), (0, 1))
                self.assertIn(f"Wiersz 2, {column}:", errors[0])

    def test_invalid_files(self):
        cases = {
            "Brakuje kolumn: kwota, typ.": "data;tytuł\n2026-01-02;X",
            "Brakuje kolumn: data": "",
            "Plik nie zawiera": HEADER,
            "za dużo kolumn": HEADER + "2026-01-02;X;1;Wydatek;;;nadmiar",
            "nie da się odczytać": HEADER + "x" * 200_000,
        }
        for message, text in cases.items():
            with self.subTest(message):
                count, errors = self.run_import(text)
                self.assertEqual((count, len(errors)), (0, 1))
                self.assertIn(message, errors[0])

    def test_limits(self):
        with patch("transactions.csv_io.MAX_ROWS", 1):
            _, errors = self.run_import(HEADER + "2026-01-02;X;1;Wydatek;;\n" * 2)
        self.assertIn("za dużo wierszy", errors[0])
        with patch.object(ImportForm, "MAX_SIZE", 10):
            response = self.upload(HEADER)
        self.assertIn("file", response.context["form"].errors)

    def test_query_count_does_not_grow_with_rows(self):
        # lista kategorii, początek i koniec transakcji, zapis kategorii, zapis transakcji
        with self.assertNumQueries(5):
            self.run_import(HEADER + "2026-01-02;X;1;Wydatek;Nowa;\n" * 100)

    def test_import_page_requires_login(self):
        self.assertContains(self.client.get(self.url), 'enctype="multipart/form-data"')
        self.client.logout()
        self.assertRedirects(self.client.get(self.url), f"{reverse('login')}?next={self.url}")
