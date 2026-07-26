# Spendly — Expense Tracker

## Project Overview
Spendly is a Flask web app for personal expense tracking. Users register,
log in, record expenses (amount, category, date), filter by date range, and
see category-wise spending summaries. Data is stored in SQLite.
This project began from a skeleton: the landing page works; the register and
login UI exist but have no backend yet.

## Architecture
spendly/
├── app.py            # Flask routes + app config
├── database/db.py    # data-access layer (currently a stub; raw sqlite3 once built)
├── templates/        # Jinja2 templates: base.html + one file per page
├── static/css/       # vanilla CSS (style.css)
└── requirements.txt

- Routes live in app.py.
- All SQL lives in database/db.py. Keep SQL out of route functions —
  call db helpers instead.
- Templates extend base.html.

## Code Style
- Python 3.11+, PEP 8, snake_case for functions and variables.
- Keep functions small and single-purpose.
- In templates, always link with url_for(); never hardcode URLs.
- Reuse the existing CSS variables and classes (.btn, .auth, .feature)
  in style.css before inventing new ones.
- User-facing messages go through flash(); write copy in plain, active voice.

## Preferred Libraries & Tools
- Backend: Flask. Templating: Jinja2 (bundled with Flask).
- Passwords: Werkzeug (generate_password_hash / check_password_hash).
- Database: the standard-library sqlite3 module (raw SQL).
- Tests: pytest + pytest-flask.
- Do NOT add new dependencies without asking first.
- Do NOT introduce SQLAlchemy or any other ORM.

## Commands
# create + activate a virtual environment
python3 -m venv venv
source venv/bin/activate

# install dependencies
pip install -r requirements.txt

# run the dev server -> http://localhost:5001
python3 app.py

# run tests
pytest

## Critical Rules
- Database access uses raw SQL only — no ORM, ever.
- Always use parameterized queries. Never build SQL with f-strings or
  string concatenation.
- Enable foreign keys on every connection: PRAGMA foreign_keys = ON.
- Hash all passwords with Werkzeug. Never store plaintext passwords.
- Store amounts as REAL. Store dates as 'YYYY-MM-DD' strings.
- The dev server runs on port 5001, not 5000 (macOS uses 5000 for AirPlay).
- Never commit spendly.db, venv/, or .env (already in .gitignore).
- IMPORTANT: do not rename the public functions in database/db.py
  (get_db, init_db, seed_data) — other code depends on those names.

## Development Roadmap
| Feature                        | Status      |
|--------------------------------|-------------|
| Landing page                   | Done        |
| Footer links + T&C page (Ch 4) | Done        |
| Database layer (users, expenses)| Pending (Ch 8) |
| Auth: register / login / logout | Pending (Ch 9) |
| Dashboard (summary + history)  | Pending     |
| Date-range filtering           | Pending     |
| CRUD on expenses               | Pending     |
| Category analytics (charts)    | Pending     |
| Deployment                     | Pending     |