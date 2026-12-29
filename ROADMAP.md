# 🗺️ Roadmapa: Budget Tracker

Plan nauki budowania aplikacji fullstack z Pythonem, etap po etapie. Każdy etap opiera się na poprzednim. Odhaczaj zadania (`- [x]`) w miarę postępów.

## Docelowy stack

| Warstwa  | Technologia                                                        |
| -------- | ------------------------------------------------------------------ |
| Backend  | Django 5.2 + Django REST Framework                                 |
| Frontend | szablony Django (etapy 1–6), potem React + TypeScript + Vite (etap 8) |
| Baza     | SQLite, później PostgreSQL                                         |
| Infra    | Docker Compose, GitHub Actions, hosting (np. Render, Fly.io albo VPS) |

**Dlaczego najpierw szablony, a React dopiero na końcu?** Dopóki formularze, walidacja, uprawnienia i raporty są w Django, uczysz się backendu bez dokładania do tego JavaScriptu. API i SPA dochodzą potem jako nowa warstwa nad kodem, który już znasz.

## Zasady na cały projekt

- Każdy etap to osobna gałąź i PR, a merge dopiero przy zielonym CI
- Funkcja jest skończona dopiero wtedy, gdy ma testy
- Po każdym etapie aktualizujesz roadmapę w `README.md` i dopisujesz w sekcji „Czego się nauczyłem” parę zdań o tym, czego się nauczyłeś

---

## Etap 1 ✅ Fundamenty

- [x] Modele `Category` i `Transaction`, migracje
- [x] Panel admina z filtrami, wyszukiwaniem i nawigacją po datach
- [x] Widoki listy i szczegółów, dziedziczenie szablonów
- [x] Testy modeli i widoków

## Etap 2 ✅ Narzędzia i dobre nawyki

- [x] `ruff` (sprawdzanie i formatowanie kodu) + `pre-commit`
- [x] `pytest` + `pytest-django` (obecne testy `TestCase` działają bez przepisywania) i `coverage`
- [x] GitHub Actions, które przy każdym PR uruchamia testy i ruff
- [x] Osobny `requirements-dev.txt` na narzędzia deweloperskie
- [x] `django-debug-toolbar`, który pokazuje, ile zapytań SQL robi każda strona

**Nauczysz się:** CI, lintingu, czytania zapytań generowanych przez ORM.

## Etap 3 ✅ CRUD i formularze

- [x] `TransactionForm` (ModelForm) oraz widoki `CreateView`, `UpdateView` i `DeleteView`, z potwierdzeniem usunięcia
- [x] To samo dla kategorii
- [x] Przepisanie obecnych widoków na `ListView` i `DetailView` oraz porównanie z wersją funkcyjną
- [x] Komunikaty typu „Zapisano” (messages framework) i wzorzec Post/Redirect/Get
- [x] Własna walidacja w `clean()`, np. odrzucanie dat z przyszłości
- [x] Testy wysyłania formularza: dobre dane dają przekierowanie i nowy rekord, złe dane wracają z błędami

**Nauczysz się:** różnicy GET i POST, CSRF, walidacji po stronie serwera, widoków klasowych i mixinów.

## Etap 4 ✅ Użytkownicy

- [x] **Najpierw własny model użytkownika:** aplikacja `accounts`, klasa `User(AbstractUser)`, ustawienie `AUTH_USER_MODEL`. Django zaleca go od początku projektu. Dopóki nic nie odwołuje się do użytkownika, zmiana jest tania: kasujesz lokalne `db.sqlite3` i migrujesz od nowa.
- [x] Logowanie, wylogowanie, rejestracja i reset hasła (maile wypisywane w konsoli przez `console.EmailBackend`)
- [x] Pole `user` w `Transaction` i `Category`
- [x] Migracja danych (`RunPython`) przypisująca istniejące rekordy do użytkownika
- [x] W `Category.name` zmiana `unique=True` na `UniqueConstraint(fields=["user", "name"])`, żeby dwie osoby mogły mieć kategorię „Jedzenie”
- [x] `LoginRequiredMixin` i filtrowanie danych po `request.user` w `get_queryset()`
- [x] W formularzu tylko kategorie zalogowanego użytkownika
- [x] Link „Panel admina” widoczny tylko dla `is_staff`
- [x] Testy bezpieczeństwa: użytkownik A dostaje 404 na transakcji użytkownika B (podgląd, edycja i usuwanie)

**Nauczysz się:** sesji i ciasteczek, różnicy między uwierzytelnianiem a autoryzacją, czym jest luka IDOR (dostęp do cudzych danych po zmianie id w adresie).

## Etap 5 ✅ Filtrowanie, raporty, paginacja

- [x] Filtry w parametrach adresu: zakres dat, kategoria, typ. Najpierw ręcznie, potem możesz spróbować `django-filter`.
- [x] Paginacja, która nie gubi ustawionych filtrów
- [x] Podsumowanie miesięczne z `TruncMonth` + `values()` + `annotate()` (czyli GROUP BY)
- [x] Liczenie przychodów i wydatków jednym zapytaniem zamiast dwóch: `aggregate(income=Sum("amount", filter=Q(...)), ...)`
- [x] Przeniesienie liczenia podsumowań z widoku do osobnego modułu, np. `transactions/services.py` (przyda się w API)
- [x] Indeks na `(user, date)` w `Meta.indexes` i sprawdzenie liczby zapytań w debug toolbarze

**Nauczysz się:** zaawansowanego ORM, agregacji, indeksów.

## Etap 6 ✅ Funkcje dodatkowe

- [x] Miesięczne budżety na kategorię (nowy model) z paskiem wykorzystania
- [x] Wykresy w Chart.js, z danymi przekazanymi z Pythona przez `json_script`
- [x] Eksport transakcji do CSV
- [x] Import z CSV z walidacją każdego wiersza i listą błędów
- [ ] (opcjonalnie) HTMX: filtrowanie i usuwanie bez przeładowania strony

**Nauczysz się:** obsługi przesyłanych plików, przetwarzania danych, przekazywania danych z Pythona do JavaScriptu.

## Etap 7 ✅ REST API (Django REST Framework)

- [x] Serializery dla `Category` i `Transaction`
- [x] ViewSety i router
- [x] Endpoint `/api/summary/` korzystający z `services.py` z etapu 5
- [x] Uprawnienia: każdy widzi tylko swoje dane, a przy zapisie sprawdzasz, że kategoria należy do tego użytkownika
- [x] Filtrowanie i paginacja w API
- [x] Dokumentacja OpenAPI przez `drf-spectacular`, ze Swagger UI
- [x] Testy z `APIClient` na kody 200, 201, 400, 403 i 404

**Nauczysz się:** REST, kodów HTTP, serializacji, projektowania API.

## Etap 8 ✅ Frontend SPA (React + TypeScript)

- [x] Katalog `frontend/` z Vite
- [x] Proxy Vite do Django w trakcie developmentu, więc nie trzeba konfigurować CORS
- [x] Logowanie przez sesję i ciasteczko CSRF. Gdy frontend i backend są w tej samej domenie, to prostsze i bezpieczniejsze niż JWT trzymany w localStorage.
- [x] TanStack Query do pobierania danych, React Router do nawigacji
- [x] Formularze pokazujące błędy walidacji zwrócone przez API
- [x] Typy TypeScript generowane ze schematu OpenAPI (`openapi-typescript`)
- [x] Odtworzenie w React: listy z filtrami, formularzy, podsumowań i wykresów
- [x] Testy komponentów w Vitest
- [ ] (opcjonalnie) testy end-to-end w Playwright
- [x] Decyzja: wersja na szablonach Django zostaje obok SPA czy znika. **Zostaje:** SPA działa pod `/app/`, a budżety, CSV, rejestracja i reset hasła są tylko w Django.

**Nauczysz się:** różnicy między SPA a renderowaniem na serwerze, CORS i CSRF w praktyce, utrzymywania wspólnego kontraktu frontendu i backendu.

## Etap 9: Produkcja

- [ ] Ustawienia ze zmiennych środowiskowych (`django-environ`): `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`, `DATABASE_URL`, z plikiem `.env.example` w repo
- [ ] PostgreSQL lokalnie przez Docker Compose (backend, baza i frontend)
- [ ] Dockerfile z `gunicorn` i `whitenoise` (pliki statyczne)
- [ ] Wieloetapowy build frontendu w Dockerze
- [ ] `python manage.py check --deploy` bez ostrzeżeń
- [ ] Logowanie zdarzeń, (opcjonalnie) Sentry
- [ ] Deploy, np. na Render, Fly.io albo VPS
- [ ] Automatyczne wdrożenie z GitHub Actions po merge do `main`

**Nauczysz się:** zasad 12-factor, kontenerów, różnic między środowiskiem deweloperskim a produkcyjnym.

## Etap 10 (opcjonalny): Rozszerzenia

- [ ] Zadania w tle w Celery + Redis: cykliczne transakcje, miesięczny raport mailem
- [ ] Cache
- [ ] Kilka walut z kursami z API NBP
- [ ] Tłumaczenia (i18n)
