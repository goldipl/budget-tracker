import random
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from transactions.models import Category, Transaction

EXPENSES = {
    "Jedzenie": ["Zakupy", "Obiad", "Kawa"],
    "Transport": ["Paliwo", "Bilet miesięczny"],
    "Rozrywka": ["Kino", "Książka"],
}
DAYS = 180


class Command(BaseCommand):
    help = "Dodaje użytkownikowi przykładowe transakcje z ostatnich 6 miesięcy."

    def add_arguments(self, parser):
        parser.add_argument("username", help="nazwa istniejącego użytkownika")

    # atomic: przy błędzie w połowie baza zostaje taka, jak była
    @transaction.atomic
    def handle(self, *args, username, **options):
        User = get_user_model()
        try:
            user = User.objects.get(username=username)
        except User.DoesNotExist as error:
            raise CommandError(f"Nie ma użytkownika „{username}”.") from error

        today = timezone.localdate()
        salary, _ = Category.objects.get_or_create(user=user, name="Wypłata")
        transactions = [
            Transaction(
                user=user,
                title="Wypłata",
                amount=Decimal("6000"),
                type=Transaction.Type.INCOME,
                category=salary,
                date=today - timedelta(days=days),
            )
            for days in range(0, DAYS, 30)
        ]
        for name, titles in EXPENSES.items():
            category, _ = Category.objects.get_or_create(user=user, name=name)
            transactions += [
                Transaction(
                    user=user,
                    title=random.choice(titles),
                    amount=Decimal(random.randint(500, 30000)) / 100,
                    category=category,
                    date=today - timedelta(days=random.randrange(DAYS)),
                )
                for _ in range(25)
            ]
        # Jeden INSERT zamiast osobnego dla każdego rekordu
        Transaction.objects.bulk_create(transactions)
        self.stdout.write(self.style.SUCCESS(f"Dodano transakcje: {len(transactions)}."))
