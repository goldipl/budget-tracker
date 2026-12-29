from django.conf import settings
from django.contrib.auth.hashers import make_password
from django.db import migrations


def assign_user(apps, schema_editor):
    """Przypisuje rekordy bez właściciela najstarszemu superuserowi (albo użytkownikowi)."""
    # W migracji używamy apps.get_model, bo daje model w wersji z tego punktu historii,
    # a import z models.py dałby wersję dzisiejszą
    Category = apps.get_model("transactions", "Category")
    Transaction = apps.get_model("transactions", "Transaction")
    User = apps.get_model(settings.AUTH_USER_MODEL)

    categories = Category.objects.filter(user=None)
    transactions = Transaction.objects.filter(user=None)
    if not categories.exists() and not transactions.exists():
        return

    owner = User.objects.order_by("-is_superuser", "pk").first()
    if owner is None:
        # Nie ma komu oddać danych: konto bez hasła, które admin może potem przejąć
        owner = User.objects.create(username="legacy", password=make_password(None))
    categories.update(user=owner)
    transactions.update(user=owner)


class Migration(migrations.Migration):
    """Krok 2 z 3: dane."""

    dependencies = [("transactions", "0002_add_user")]

    # noop: przy cofaniu nie ma nic do zrobienia, kolumnę usunie cofnięcie 0002
    operations = [migrations.RunPython(assign_user, migrations.RunPython.noop)]
