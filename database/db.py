"""Database layer for Spendly.

Raw sqlite3 only — no ORM. All SQL lives here; routes call these helpers.
Public functions (do not rename): get_db, init_db, seed_data.
"""

import os
import sqlite3

from werkzeug.security import generate_password_hash

# Where the SQLite file lives. In production, point this at a persistent
# disk (e.g. /var/data/spendly.db on Render) via the DATABASE_PATH env var.
# Locally it defaults to a file in the working directory.
DB_PATH = os.environ.get("DATABASE_PATH", "spendly.db")


def get_db():
    """Open and return a database connection.

    Rows are accessible by column name, and foreign keys are enforced
    on every connection.
    """
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def create_user(name, email, password):
    """Insert a new user with a hashed password and return the new id.

    Raises sqlite3.IntegrityError if the email is already taken (UNIQUE).
    """
    db = get_db()
    cur = db.execute(
        "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
        (name, email, generate_password_hash(password)),
    )
    db.commit()
    new_id = cur.lastrowid
    db.close()
    return new_id


def get_user_by_email(email):
    """Return the user row matching an email, or None if there is none."""
    db = get_db()
    row = db.execute(
        "SELECT * FROM users WHERE email = ?", (email,)
    ).fetchone()
    db.close()
    return row


def get_user_by_id(user_id):
    """Return the user row matching an id, or None if there is none."""
    db = get_db()
    row = db.execute(
        "SELECT * FROM users WHERE id = ?", (user_id,)
    ).fetchone()
    db.close()
    return row


# ------------------------------------------------------------------ #
# Expenses                                                            #
# ------------------------------------------------------------------ #

def _date_filter(start, end):
    """Build an optional 'date' range clause and its params.

    Dates are 'YYYY-MM-DD' text, so lexicographic comparison is correct.
    Returns (sql_fragment, params_list); the fragment is empty when no
    bounds are given and always begins with ' AND ' otherwise.
    """
    clause = ""
    params = []
    if start:
        clause += " AND date >= ?"
        params.append(start)
    if end:
        clause += " AND date <= ?"
        params.append(end)
    return clause, params


def create_expense(user_id, amount, category, date, description=None):
    """Insert an expense for a user and return the new id."""
    db = get_db()
    cur = db.execute(
        """
        INSERT INTO expenses (user_id, amount, category, date, description)
        VALUES (?, ?, ?, ?, ?)
        """,
        (user_id, amount, category, date, description),
    )
    db.commit()
    new_id = cur.lastrowid
    db.close()
    return new_id


def get_expense_for_user(expense_id, user_id):
    """Return an expense only if it belongs to this user, else None.

    Scoping by user_id here is the authorization check — a user can never
    read another user's expense through this helper.
    """
    db = get_db()
    row = db.execute(
        "SELECT * FROM expenses WHERE id = ? AND user_id = ?",
        (expense_id, user_id),
    ).fetchone()
    db.close()
    return row


def get_expenses_for_user(user_id, start=None, end=None):
    """Return a user's expenses (newest first), optionally date-filtered."""
    clause, params = _date_filter(start, end)
    db = get_db()
    rows = db.execute(
        "SELECT * FROM expenses WHERE user_id = ?" + clause
        + " ORDER BY date DESC, id DESC",
        [user_id] + params,
    ).fetchall()
    db.close()
    return rows


def update_expense(expense_id, user_id, amount, category, date, description=None):
    """Update an expense the user owns. Returns rows affected (0 if not owned)."""
    db = get_db()
    cur = db.execute(
        """
        UPDATE expenses
        SET amount = ?, category = ?, date = ?, description = ?
        WHERE id = ? AND user_id = ?
        """,
        (amount, category, date, description, expense_id, user_id),
    )
    db.commit()
    affected = cur.rowcount
    db.close()
    return affected


def delete_expense(expense_id, user_id):
    """Delete an expense the user owns. Returns rows affected (0 if not owned)."""
    db = get_db()
    cur = db.execute(
        "DELETE FROM expenses WHERE id = ? AND user_id = ?",
        (expense_id, user_id),
    )
    db.commit()
    affected = cur.rowcount
    db.close()
    return affected


def get_expense_summary(user_id, start=None, end=None):
    """Return {'total': float, 'count': int} for a user's expenses."""
    clause, params = _date_filter(start, end)
    db = get_db()
    row = db.execute(
        "SELECT COALESCE(SUM(amount), 0) AS total, COUNT(*) AS count "
        "FROM expenses WHERE user_id = ?" + clause,
        [user_id] + params,
    ).fetchone()
    db.close()
    return {"total": row["total"], "count": row["count"]}


def get_category_totals(user_id, start=None, end=None):
    """Return [(category, total), ...] sorted by total desc, for analytics."""
    clause, params = _date_filter(start, end)
    db = get_db()
    rows = db.execute(
        "SELECT category, SUM(amount) AS total "
        "FROM expenses WHERE user_id = ?" + clause
        + " GROUP BY category ORDER BY total DESC",
        [user_id] + params,
    ).fetchall()
    db.close()
    return [(r["category"], r["total"]) for r in rows]


def init_db():
    """Create tables if they don't already exist."""
    # Make sure the directory for the database file exists (e.g. a mounted
    # persistent disk in production). No-op for a bare filename locally.
    parent = os.path.dirname(DB_PATH)
    if parent:
        os.makedirs(parent, exist_ok=True)
    db = get_db()
    db.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            name          TEXT NOT NULL,
            email         TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            created_at    TEXT NOT NULL DEFAULT (datetime('now'))
        )
        """
    )
    db.execute(
        """
        CREATE TABLE IF NOT EXISTS expenses (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id     INTEGER NOT NULL,
            amount      REAL NOT NULL,
            category    TEXT NOT NULL,
            date        TEXT NOT NULL,
            description TEXT,
            FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
        )
        """
    )
    db.commit()
    db.close()


def seed_data():
    """Insert demo data. Idempotent — safe to run repeatedly."""
    db = get_db()

    existing = db.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    if existing > 0:
        db.close()
        return  # Data already seeded; don't insert again.

    db.execute(
        "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
        (
            "Demo User",
            "demo@spendly.com",
            generate_password_hash("demo123"),
        ),
    )
    user_id = db.execute(
        "SELECT id FROM users WHERE email = ?", ("demo@spendly.com",)
    ).fetchone()[0]

    sample_expenses = [
        (user_id, 12.50, "Food", "2026-07-20", "Lunch"),
        (user_id, 45.00, "Transport", "2026-07-21", "Monthly metro pass"),
        (user_id, 9.99, "Entertainment", "2026-07-22", "Streaming subscription"),
    ]
    db.executemany(
        """
        INSERT INTO expenses (user_id, amount, category, date, description)
        VALUES (?, ?, ?, ?, ?)
        """,
        sample_expenses,
    )

    db.commit()
    db.close()


if __name__ == "__main__":
    init_db()
    seed_data()
    print("Database initialized and seeded.")
