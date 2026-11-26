# Spendly

A multi-user expense tracking web app built with Flask and SQLite. Users register, log expenses by category, and
see their spending totals for any date range, with every query scoped to the logged-in user.

---

## Features

- **User accounts**: registration and login with session-based authentication; passwords are hashed (werkzeug)
- **Expense CRUD**: add, edit and delete expenses
- **Categories**: Food, Transport, Entertainment, Shopping, Bills, Health, Other
- **Dashboard**: total spending and per-category totals for an optional date range, with category bars
- **Per-user data isolation**: every expense query filters on the logged-in user, so nobody can read or change
  another user's records

## Tech stack

| Layer | Choice |
|---|---|
| Language | Python 3.11 |
| Web framework | Flask 3.1 |
| Data layer | Raw `sqlite3` with parameterized SQL (no ORM); all queries live in `database/db.py` |
| Database | SQLite, with foreign keys enforced |
| Templating | Jinja2 |
| Auth | Flask sessions + werkzeug password hashing |
| Testing | pytest + pytest-flask (35 tests) |
| Deployment | Render Blueprint (`render.yaml`) + gunicorn |

---

## Getting started

```bash
git clone https://github.com/Prateekoog/Spendly-app.git
cd Spendly-app
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
python app.py                   # creates the tables on startup
```

The app runs at `http://127.0.0.1:5001`.

**Optional demo data:** `python database/db.py` creates the tables and a demo account
(`demo@spendly.com` / `demo123`) with a few sample expenses. It only runs if there are no users yet.

**Configuration** (environment variables, see `.env.example`):

| Variable | Default | Purpose |
|---|---|---|
| `SECRET_KEY` | `dev-only-change-me` | Signs session cookies. Set a strong value in production. |
| `DATABASE_PATH` | `spendly.db` | Where the SQLite file lives. |

---

## Running the tests

```bash
pytest -v
```

The 35 tests cover:

- **Authentication (13)**: login success and failure, no user enumeration on bad logins, logout, login-required
  redirects, and registration rules (duplicate email, short password, missing fields)
- **Expenses (14)**: create and list, date-range filtering, summary and category totals, the add, edit and delete
  routes, rejecting a bad amount, and that a user **cannot read, update or delete another user's expense**
- **Database (8)**: init and seed are idempotent, foreign keys and unique emails are enforced, the seeded password
  is hashed, and column types are correct

---

## Project structure

```
app.py               Flask app: routes, login_required decorator, form validation
database/db.py       all SQL: schema, seed data and query helpers (no ORM)
templates/           Jinja2 pages: landing, login, register, dashboard, expense form, terms
static/              CSS and JavaScript
tests/               pytest suite: test_auth.py, test_expenses.py, test_db.py
specs/               written feature specs (database, login and logout)
.claude/             Claude Code slash commands (create-spec, seed-user) and a run-tests skill
render.yaml          Render Blueprint: gunicorn start command, generated SECRET_KEY
```

---

## Data model

- **users**: `id`, `name`, `email` (unique), `password_hash`, `created_at`
- **expenses**: `id`, `user_id` (FK → `users.id`, `ON DELETE CASCADE`), `amount` (REAL), `category`,
  `date` (ISO text), `description`

The foreign key on `expenses.user_id` is enforced by SQLite, and the test suite checks that it is.

---

## Security notes

- **Passwords** are stored as salted hashes, never in plain text.
- **Sessions** are signed with `SECRET_KEY`, read from the environment. On Render, the Blueprint generates a strong one.
- **SQL injection**: every query uses `?` placeholders. User input is never concatenated into SQL.
- **Authorization**: expense lookups filter on both the expense id and the session's `user_id`, so guessing an
  expense id gets you nothing. Tests cover read, update and delete.
- **No user enumeration**: a wrong password and an unknown email give the same error.

---

## How it was built

Built spec-first with an AI coding agent (Claude Code). Each feature was written up as a markdown spec in
`specs/` before it was implemented. Project rules live in `CLAUDE.md` files, custom slash commands
(`/create-spec`, `/seed-user`) and a run-tests skill automate the repetitive steps, and every change was reviewed
and checked against the test suite before deployment.

## Deployment

`render.yaml` is a Render Blueprint: it installs `requirements.txt`, starts the app with `gunicorn app:app`, and
generates `SECRET_KEY`. It uses the free plan, which has no persistent disk, so the SQLite file resets whenever
the service redeploys or restarts. For durable data, attach a disk and point `DATABASE_PATH` at it.

---

## Roadmap

- [ ] Monthly budget limits with overspend warnings
- [ ] CSV export of expense history
- [ ] Recurring expenses
- [ ] Spending trend charts
