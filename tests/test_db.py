"""Tests for the Spendly database layer.

These mirror the Verification Checklist in specs/database.md. Each test runs
against a fresh temporary database so the real spendly.db is never touched.
"""

import sqlite3

import pytest

import database.db as db


@pytest.fixture
def clean_db(tmp_path, monkeypatch):
    """Point db.DB_PATH at a per-test temp file with tables created."""
    test_db = tmp_path / "test_spendly.db"
    monkeypatch.setattr(db, "DB_PATH", str(test_db))
    db.init_db()
    return test_db


def _add_user(conn, email="a@b.com"):
    conn.execute(
        "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
        ("A", email, "hash"),
    )
    conn.commit()
    return conn.execute(
        "SELECT id FROM users WHERE email = ?", (email,)
    ).fetchone()[0]


def test_init_db_is_idempotent(clean_db):
    # Running init_db again must not raise (CREATE TABLE IF NOT EXISTS).
    db.init_db()
    db.init_db()


def test_seed_data_is_idempotent(clean_db):
    db.seed_data()
    db.seed_data()
    conn = db.get_db()
    users = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    expenses = conn.execute("SELECT COUNT(*) FROM expenses").fetchone()[0]
    conn.close()
    assert users == 1
    assert expenses == 3


def test_foreign_key_is_enforced(clean_db):
    conn = db.get_db()
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            "INSERT INTO expenses (user_id, amount, category, date) "
            "VALUES (?, ?, ?, ?)",
            (999, 5.0, "Food", "2026-07-01"),
        )
        conn.commit()
    conn.close()


def test_unique_email_is_enforced(clean_db):
    conn = db.get_db()
    _add_user(conn, "dup@spendly.com")
    with pytest.raises(sqlite3.IntegrityError):
        _add_user(conn, "dup@spendly.com")
    conn.close()


def test_seeded_password_is_hashed(clean_db):
    db.seed_data()
    conn = db.get_db()
    ph = conn.execute(
        "SELECT password_hash FROM users WHERE email = ?",
        ("demo@spendly.com",),
    ).fetchone()[0]
    conn.close()
    assert ph != "demo123"


def test_amount_column_is_real(clean_db):
    conn = db.get_db()
    cols = {
        row["name"]: row["type"]
        for row in conn.execute("PRAGMA table_info(expenses)")
    }
    conn.close()
    assert cols["amount"] == "REAL"


def test_date_stored_as_iso_text(clean_db):
    db.seed_data()
    conn = db.get_db()
    date = conn.execute(
        "SELECT date FROM expenses ORDER BY id LIMIT 1"
    ).fetchone()[0]
    conn.close()
    assert isinstance(date, str)
    # 'YYYY-MM-DD' shape
    assert len(date) == 10 and date[4] == "-" and date[7] == "-"


def test_foreign_keys_pragma_on(clean_db):
    conn = db.get_db()
    assert conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1
    conn.close()
