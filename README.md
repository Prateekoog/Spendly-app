# Spendly

A multi-user expense tracking web application built with Flask and SQLite. Users can register an account, log expenses with categories, and view period-wise spending summaries — with every query scoped to the authenticated user.

**Live demo:** [ADD DEPLOYED URL]

---

## Features

- **User accounts** — registration and login with session-based authentication
- **Expense CRUD** — create, view, edit and delete expenses
- **Categories** — tag each expense and break spending down by category
- **Spending summaries** — period-wise totals and per-category aggregates
- **Per-user data isolation** — no user can read or modify another user's records

## Tech stack

| Layer | Choice |
|---|---|
| Language | Python 3.11+ |
| Web framework | Flask |
| ORM / data layer | SQLAlchemy (Flask-SQLAlchemy) |
| Database | SQLite |
| Templating | Jinja2 |
| Testing | pytest (35 tests) |

---

## Getting started

### 1. Clone and enter the project

```bash
git clone https://github.com/Prateekoog/spendly.git   # ⚠️ confirm the actual repo name
cd spendly
```

### 2. Create and activate a virtual environment

```bash
python3 -m venv venv
source venv/bin/activate        # macOS / Linux
# venv\Scripts\activate         # Windows
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

> ⚠️ If you don't have a `requirements.txt` yet, generate one inside the activated venv:
> `pip freeze > requirements.txt`

### 4. Configure environment variables

Create a `.env` file in the project root:

```
SECRET_KEY=your-secret-key-here
DATABASE_URL=sqlite:///spendly.db
FLASK_ENV=development
```

`.env` is gitignored and is never committed.

### 5. Initialise the database

```bash
python database.py        # ⚠️ replace with your actual DB init command / module
```

### 6. Run the application

```bash
flask run
```

The app will be available at `http://127.0.0.1:5000`.

---

## Running the tests

```bash
pytest
```

For a verbose run with coverage of what each test covers:

```bash
pytest -v
```

The suite contains 35 tests covering:

- **Authentication flows** — registration, login, logout, invalid credentials, duplicate accounts
- **CRUD operations** — creating, reading, updating and deleting expenses
- **Authorisation boundaries** — verifying one user cannot access another user's expenses
- **Data-layer edge cases** — invalid input, empty states, and constraint violations

---

## Project structure

> ⚠️ Replace this tree with the real output of `tree -L 2 -I 'venv|__pycache__|*.pyc'`

```
spendly/
├── app.py                  # application entry point and route registration
├── database.py             # schema definition, connection handling, seed data
├── models.py               # SQLAlchemy models (User, Expense)
├── templates/              # Jinja2 templates
├── static/                 # CSS and static assets
├── tests/                  # pytest suite
├── requirements.txt
└── README.md
```

---

## Data model

Two normalised tables with a foreign-key relationship:

- **users** — `id`, `username`, `email`, `password_hash`, `created_at`
- **expenses** — `id`, `user_id` (FK → `users.id`), `amount`, `category`, `description`, `date`

> ⚠️ Adjust the column lists above to match your actual schema.

The foreign key on `expenses.user_id` is what makes per-user isolation enforceable at the database level rather than only in application code.

---

## Security notes

- **Passwords** are stored as salted hashes; plaintext passwords are never written to the database or logs.
- **Sessions** are signed with `SECRET_KEY`, which is loaded from the environment and not committed.
- **SQL injection** — all database access uses parameterized queries / the ORM. No user input is ever concatenated into a query string.
- **Authorisation** — every expense query filters on the session's `user_id`, so a user cannot read or modify another user's records by guessing an expense ID. This is covered explicitly in the test suite.

---

## Development approach

Built feature by feature on isolated Git branches, with each feature specified in a written markdown spec before implementation and merged to `main` only once its tests passed.

---

## Roadmap

- [ ] Monthly budget limits with overspend warnings
- [ ] CSV export of expense history
- [ ] Recurring expenses
- [ ] Spending trend charts

---

## License

MIT
