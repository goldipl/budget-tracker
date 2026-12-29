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

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        # Właściciela ustawia serwer. Gdyby był polem formularza, dałoby się go podmienić.
        self.instance.user = user
        # Ogranicza listę wyboru i zarazem walidację: cudze id kategorii zostanie odrzucone
        self.fields["category"].queryset = Category.objects.filter(user=user)


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ["name"]

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.instance.user = user

    def clean_name(self):
        # ModelForm pomija ograniczenia z polami, których nie ma w formularzu (tu: user).
        # Bez tego sprawdzenia powtórzona nazwa skończyłaby się błędem 500 z bazy.
        name = self.cleaned_data["name"]
        same_name = Category.objects.filter(user=self.instance.user, name=name)
        if same_name.exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("Masz już kategorię o tej nazwie.")
        return name
