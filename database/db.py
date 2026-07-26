"""Database layer for Spendly.

Raw sqlite3 only — no ORM. All SQL lives here; routes call these helpers.
Public functions (do not rename): get_db, init_db, seed_data.
"""

import sqlite3

from werkzeug.security import generate_password_hash

DB_PATH = "spendly.db"


def get_db():
    """Open and return a database connection.

    Rows are accessible by column name, and foreign keys are enforced
    on every connection.
    """
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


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


def init_db():
    """Create tables if they don't already exist."""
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
