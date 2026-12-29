from django import forms
from django.db.models import Q

from .models import Budget, Category, Transaction


class DateInput(forms.DateInput):
    """Pole daty z kalendarzem przeglądarki.

    <input type="date"> rozumie tylko format RRRR-MM-DD. Bez format=...
    Django wpisałoby datę po polsku i przy edycji pole byłoby puste.
    """

    input_type = "date"

    def __init__(self, attrs=None):
        super().__init__(attrs, format="%Y-%m-%d")


class TransactionForm(forms.ModelForm):
    """Pola, etykiety i walidację ModelForm bierze z modelu Transaction."""

    class Meta:
        model = Transaction
        # Zawsze wymieniamy pola wprost. "__all__" wystawiłoby też pola dodane w przyszłości.
        fields = ["title", "amount", "type", "category", "date", "description"]
        widgets = {
            "date": DateInput,
            "description": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        # Właściciela ustawia serwer. Gdyby był polem formularza, dałoby się go podmienić.
        self.instance.user = user
        # Ogranicza listę wyboru i zarazem walidację: cudze id kategorii zostanie odrzucone
        self.fields["category"].queryset = Category.objects.filter(user=user)


class TransactionFilterForm(forms.Form):
    """Filtry listy, wysyłane przez GET, więc widać je w adresie i można go zapisać."""

    date_from = forms.DateField(label="Od", required=False, widget=DateInput)
    date_to = forms.DateField(label="Do", required=False, widget=DateInput)
    category = forms.ModelChoiceField(
        label="Kategoria", queryset=None, required=False, empty_label="Wszystkie"
    )
    type = forms.ChoiceField(
        label="Typ", choices=[("", "Wszystkie"), *Transaction.Type.choices], required=False
    )

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["category"].queryset = Category.objects.filter(user=user)

    def clean(self):
        cleaned_data = super().clean()
        date_from, date_to = cleaned_data.get("date_from"), cleaned_data.get("date_to")
        if date_from and date_to and date_from > date_to:
            self.add_error("date_to", "Data końcowa jest wcześniejsza niż początkowa.")
        return cleaned_data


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


class BudgetForm(forms.ModelForm):
    class Meta:
        model = Budget
        fields = ["category", "amount"]

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        # Własne kategorie bez budżetu, a przy edycji także ta obecnie wybrana
        available = Q(budget=None)
        if self.instance.pk:
            available |= Q(budget=self.instance)
        self.fields["category"].queryset = Category.objects.filter(available, user=user)


class ImportForm(forms.Form):
    MAX_SIZE = 1024 * 1024

    file = forms.FileField(
        label="Plik CSV", widget=forms.FileInput(attrs={"accept": ".csv,text/csv"})
    )

    def clean_file(self):
        file = self.cleaned_data["file"]
        # accept w HTML to tylko podpowiedź dla przeglądarki, serwer sprawdza sam
        if file.size > self.MAX_SIZE:
            raise forms.ValidationError("Plik jest za duży (limit: 1 MB).")
        return file
