from django import forms

from .models import Category, Transaction


class TransactionForm(forms.ModelForm):
    """Pola, etykiety i walidację ModelForm bierze z modelu Transaction."""

    class Meta:
        model = Transaction
        # Zawsze wymieniamy pola wprost. "__all__" wystawiłoby też pola dodane w przyszłości.
        fields = ["title", "amount", "type", "category", "date", "description"]
        widgets = {
            # <input type="date"> rozumie tylko format RRRR-MM-DD. Bez format=...
            # Django wpisałoby datę po polsku i przy edycji pole byłoby puste.
            "date": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
            "description": forms.Textarea(attrs={"rows": 3}),
        }


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ["name"]
