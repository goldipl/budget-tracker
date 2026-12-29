"""Eksport i import transakcji w CSV.

Format jest dobrany pod polskiego Excela: średnik między kolumnami, przecinek w kwotach
i UTF-8 z BOM (znacznikiem na początku pliku, bez którego Excel psuje polskie znaki).
"""

import csv
import io

from django import forms
from django.core.exceptions import ValidationError
from django.db import transaction

from .models import Category, Transaction

# Kolumna w pliku -> pole modelu. Kategorię obsługujemy osobno, bo w pliku jest jej nazwa.
COLUMNS = {
    "data": "date",
    "tytuł": "title",
    "kwota": "amount",
    "typ": "type",
    "kategoria": None,
    "opis": "description",
}
REQUIRED_COLUMNS = ["data", "tytuł", "kwota", "typ"]
MAX_ROWS = 5000

# Komórkę zaczynającą się od tych znaków Excel może potraktować jak formułę i wykonać
# (CSV injection). Przy eksporcie dodajemy przed nią apostrof, przy imporcie zdejmujemy.
FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r", "'")


def escape_cell(value):
    return f"'{value}" if value.startswith(FORMULA_PREFIXES) else value


def unescape_cell(value):
    if value.startswith("'") and value[1:].startswith(FORMULA_PREFIXES):
        return value[1:]
    return value


def write_transactions(file, transactions):
    """Zapisuje transakcje do obiektu plikopodobnego, np. do HttpResponse."""
    writer = csv.writer(file, delimiter=";")
    writer.writerow(COLUMNS)
    for item in transactions:
        writer.writerow(
            [
                item.date.isoformat(),
                escape_cell(item.title),
                str(item.amount).replace(".", ","),
                item.get_type_display(),
                escape_cell(item.category.name) if item.category else "",
                escape_cell(item.description),
            ]
        )


class RowForm(forms.ModelForm):
    """Sprawdza jeden wiersz tymi samymi regułami co formularz na stronie."""

    class Meta:
        model = Transaction
        fields = ["date", "title", "amount", "type", "description"]


def import_transactions(content, user):
    """Importuje plik (bytes) i zwraca (liczba dodanych transakcji, lista błędów).

    Wszystko albo nic: gdy choć jeden wiersz jest błędny, nie zapisujemy żadnego.
    Dzięki temu po poprawieniu pliku można go wczytać ponownie bez duplikatów.
    """
    try:
        rows = read_rows(content)
    except ValidationError as error:
        return 0, error.messages

    categories = {category.name: category for category in Category.objects.filter(user=user)}
    transactions, errors = [], []
    # Wiersz 1 to nagłówek
    for number, row in enumerate(rows, start=2):
        if not any(row.values()):
            continue  # Excel lubi zostawiać na końcu puste wiersze
        if None in row:
            errors.append(f"Wiersz {number}: za dużo kolumn.")
            continue
        form = RowForm(get_form_data(row), instance=Transaction(user=user))
        for field, messages in form.errors.items():
            column = next(name for name, model_field in COLUMNS.items() if model_field == field)
            errors += [f"Wiersz {number}, {column}: {message}" for message in messages]

        name = unescape_cell((row.get("kategoria") or "").strip())
        if name and name not in categories:
            category = Category(user=user, name=name)
            try:
                category.clean_fields(exclude=["user"])
            except ValidationError as error:
                errors += [f"Wiersz {number}, kategoria: {message}" for message in error.messages]
            categories[name] = category
        form.instance.category = categories.get(name)
        transactions.append(form.instance)

    if not errors and not transactions:
        errors.append("Plik nie zawiera żadnych transakcji.")
    if errors:
        return 0, errors

    with transaction.atomic():
        for category in categories.values():
            if category.pk is None:
                category.save()
        Transaction.objects.bulk_create(transactions)
    return len(transactions), []


def read_rows(content):
    """Zamienia bajty na listę słowników {kolumna: tekst}."""
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        # Starszy polski Excel zapisuje CSV w kodowaniu Windows
        text = content.decode("cp1250", errors="replace")

    header = text.partition("\n")[0]
    delimiter = ";" if ";" in header else ","
    reader = csv.DictReader(io.StringIO(text, newline=""), delimiter=delimiter)
    try:
        reader.fieldnames = [name.strip().lower() for name in reader.fieldnames or []]
        missing = [name for name in REQUIRED_COLUMNS if name not in reader.fieldnames]
        if missing:
            raise ValidationError(f"Brakuje kolumn: {', '.join(missing)}.")
        rows = list(reader)
    except csv.Error as error:
        raise ValidationError("Tego pliku nie da się odczytać jako CSV.") from error
    if len(rows) > MAX_ROWS:
        raise ValidationError(f"Plik ma za dużo wierszy (limit: {MAX_ROWS}).")
    return rows


def get_form_data(row):
    data = {
        field: unescape_cell((row.get(column) or "").strip())
        for column, field in COLUMNS.items()
        if field
    }
    # "1 234,50" -> "1234.50"; \xa0 to twarda spacja, którą wstawia Excel
    data["amount"] = data["amount"].replace(" ", "").replace("\xa0", "").replace(",", ".")
    # W pliku jest etykieta ("Wydatek"), w bazie wartość ("expense")
    types = {label.lower(): value for value, label in Transaction.Type.choices}
    data["type"] = types.get(data["type"].lower(), data["type"])
    return data
