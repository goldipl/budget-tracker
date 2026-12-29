# 💰 Budget Tracker

A personal finance tracker built with **Python** and **Django**. Record your income and expenses, organize them into categories and see your balance at a glance.

> 🚧 **Work in progress.** I'm building this project step by step to learn Django. See the [roadmap](#roadmap) for what's done and what's next.

## Features

- Sign up, log in and reset a forgotten password; each user sees only their own data
- Record income and expenses with amount, date, category and description
- Add, edit and delete transactions and categories in the app, with server-side validation
- Organize transactions into categories
- See total income, total expenses and the current balance on a summary page
- Filter transactions by date range, category and type, with pagination
- Compare income, expenses and balance month by month
- Set monthly budgets per category and track how much is left
- See charts of income, expenses and spending by category
- Export transactions to CSV and import them back, with every row validated
- Use the same data through a REST API with OpenAPI documentation
- View the details of each transaction
- Manage all data through the built-in Django admin panel, with filters, search and date navigation

## Tech stack

- **Python 3.12**
- **Django 5.2 LTS**
- **Django REST Framework** and **drf-spectacular** (REST API and its documentation)
- **React**, **TypeScript** and **Vite** (single-page app), with TanStack Query and React Router
- **SQLite** (development database)
- **Pico.css** (lightweight styling for plain HTML)
- **Chart.js** (charts)

## Getting started

### Prerequisites

- Python 3.12 or newer
- Git
- Node.js 26 or newer (only for the React app)

### Installation

1. **Clone the repository**

   ```bash
   git clone https://github.com/goldipl/budget-tracker.git
   cd budget-tracker
   ```

2. **Create and activate a virtual environment**

   Windows (PowerShell):

   ```powershell
   py -3.12 -m venv .venv
   .venv\Scripts\Activate.ps1
   ```

   macOS / Linux:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

3. **Install dependencies**

   ```bash
   pip install -r requirements.txt
   ```

4. **Create the database and an admin account**

   ```bash
   python manage.py migrate
   python manage.py createsuperuser
   ```

   If you have a `db.sqlite3` created before Stage 4, rename or delete it first. The project now uses a custom user model, and an older database can't be migrated to it.

5. **Run the development server**

   ```bash
   python manage.py runserver
   ```

6. **Open the app**

   - Transaction list: http://127.0.0.1:8000/
   - Sign up: http://127.0.0.1:8000/accounts/signup/
   - Categories: http://127.0.0.1:8000/categories/
   - Admin panel: http://127.0.0.1:8000/admin/

## Development

Install the development tools and turn on the pre-commit hooks (once per clone):

```bash
pip install -r requirements-dev.txt
pre-commit install
```

| Task | Command |
| --- | --- |
| Run tests | `pytest` |
| Run tests with coverage | `coverage run -m pytest`, then `coverage report` |
| Check code and fix what can be fixed | `ruff check --fix .` |
| Format code | `ruff format .` |
| Run all hooks on all files | `pre-commit run --all-files` |

With the development tools installed, every page shows the **Django Debug Toolbar**. Its SQL panel lists the queries the page made.

To try the app with sample data, run `python manage.py seed_demo <username>`. It adds about 80 transactions from the last 6 months to an existing account.

Emails, such as password reset links, are printed in the terminal running the server instead of being sent.

GitHub Actions runs ruff, the tests and the frontend checks on every pull request.

## REST API

Interactive documentation (Swagger UI): http://127.0.0.1:8000/api/docs/

| Endpoint | Methods | Description |
| --- | --- | --- |
| `/api/transactions/` | GET, POST | List (20 per page) and create |
| `/api/transactions/<id>/` | GET, PUT, PATCH, DELETE | Single transaction |
| `/api/categories/` | GET, POST | List and create |
| `/api/categories/<id>/` | GET, PUT, PATCH, DELETE | Single category |
| `/api/summary/` | GET | Totals, overall and per month |

The transaction list and the summary accept the filters `date_from`, `date_to`, `category` and `type`.

The API uses the same session as the website: log in at `/accounts/login/` first. Requests that change data also need the CSRF token in the `X-CSRFToken` header; Swagger UI adds it for you. Amounts are returned as strings to keep them exact.

## React app

The React app in `frontend/` covers transactions, categories and the summary, and talks to Django through the REST API. Budgets, CSV import/export, sign-up and password reset are available only on the Django pages.

With the Django server running, open a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Then open http://localhost:5173/app/. Vite forwards every other address to Django, so the browser sees a single site and both versions share the same login.

| Task | Command (in `frontend/`) |
| --- | --- |
| Run tests | `npm test` |
| Check types | `npm run typecheck` |
| Check code | `npm run lint` |
| Build for production | `npm run build` |

TypeScript types are generated from the OpenAPI schema. After changing the API, run this in the main directory and commit the result:

```bash
python manage.py spectacular --file frontend/openapi.yaml
cd frontend
npm run api:types
```

## Project structure

```
budget-tracker/
├── config/                 # Project configuration (settings, root URLs)
├── accounts/               # Custom user model, sign-up, login and password reset
├── transactions/           # Transactions app
│   ├── models.py           # Category and Transaction models
│   ├── forms.py            # Transaction, category and filter forms
│   ├── services.py         # Filtering, summary and budget calculations
│   ├── api/                # REST API: serializers, views, URLs
│   ├── csv_io.py           # CSV export and import
│   ├── views.py            # List, detail, create, update and delete views
│   ├── urls.py             # App URL routes
│   ├── admin.py            # Admin panel configuration
│   ├── tests.py, test_*.py # Tests
│   ├── static/             # JavaScript for the charts
│   ├── management/         # seed_demo command
│   ├── migrations/         # Database schema history
│   └── templates/          # App templates
├── frontend/               # React app
├── templates/              # Shared templates (base layout)
├── .github/workflows/ci.yml  # Checks run on GitHub
├── .pre-commit-config.yaml   # Checks run before each commit
├── pyproject.toml          # ruff, pytest and coverage configuration
├── manage.py
├── requirements.txt        # App dependencies
└── requirements-dev.txt    # App dependencies + development tools
```

## Roadmap

- [x] **Stage 1: basics.** Models, migrations, admin panel, list and detail views, template inheritance, tests
- [x] **Stage 2: tooling.** ruff, pre-commit, pytest, coverage, GitHub Actions, Django Debug Toolbar
- [x] **Stage 3: CRUD and forms.** Add, edit and delete transactions from the app with `ModelForm` and class-based views
- [x] **Stage 4: users.** Sign-up and login, so each user sees only their own data
- [x] **Stage 5: filtering and reports.** Filters by date and category, monthly summaries, pagination
- [x] **Stage 6: extras.** Charts, monthly budgets per category, CSV import and export
- [x] **Stage 7: REST API.** Django REST Framework with OpenAPI docs
- [x] **Stage 8: frontend SPA.** React, TypeScript and Vite
- [ ] **Stage 9: production.** Environment variables, PostgreSQL, Docker, deployment
- [ ] **Stage 10 (optional): add-ons.** Background jobs, caching, multiple currencies, translations

Detailed plan (in Polish): [ROADMAP.md](ROADMAP.md).

## Note

This project is configured for local development only (`DEBUG = True`, development `SECRET_KEY`). Don't use it in production as it is. Production configuration is part of Stage 9.
