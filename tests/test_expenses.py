"""Tests for Spendly expenses: db helpers, CRUD routes, filtering, analytics.

Each test runs against a fresh temporary database so the real spendly.db is
never touched.
"""

import pytest
from werkzeug.security import generate_password_hash

import database.db as db
import app as app_module


@pytest.fixture
def ctx(tmp_path, monkeypatch):
    """Temp DB with two users. Returns (client, alice_id, bob_id)."""
    test_db = tmp_path / "test_spendly.db"
    monkeypatch.setattr(db, "DB_PATH", str(test_db))
    db.init_db()

    alice = db.create_user("Alice", "alice@spendly.com", "password123")
    bob = db.create_user("Bob", "bob@spendly.com", "password123")

    app_module.app.config["TESTING"] = True
    app_module.app.secret_key = "test-secret"
    client = app_module.app.test_client()
    return client, alice, bob


def _login(client, user_id):
    with client.session_transaction() as sess:
        sess["user_id"] = user_id


# --- db helpers -----------------------------------------------------------

def test_create_and_list(ctx):
    _, alice, _ = ctx
    db.create_expense(alice, 12.5, "Food", "2026-07-20", "Lunch")
    db.create_expense(alice, 30.0, "Transport", "2026-07-21")
    rows = db.get_expenses_for_user(alice)
    assert len(rows) == 2
    # Newest first.
    assert rows[0]["date"] == "2026-07-21"


def test_amount_stored_as_real(ctx):
    _, alice, _ = ctx
    eid = db.create_expense(alice, 12.5, "Food", "2026-07-20")
    row = db.get_expense_for_user(eid, alice)
    assert isinstance(row["amount"], float)


def test_date_range_filter(ctx):
    _, alice, _ = ctx
    db.create_expense(alice, 5, "Food", "2026-07-01")
    db.create_expense(alice, 5, "Food", "2026-07-15")
    db.create_expense(alice, 5, "Food", "2026-07-31")
    rows = db.get_expenses_for_user(alice, start="2026-07-10", end="2026-07-20")
    assert len(rows) == 1
    assert rows[0]["date"] == "2026-07-15"


def test_summary_and_category_totals(ctx):
    _, alice, _ = ctx
    db.create_expense(alice, 10, "Food", "2026-07-01")
    db.create_expense(alice, 20, "Food", "2026-07-02")
    db.create_expense(alice, 5, "Transport", "2026-07-03")
    summary = db.get_expense_summary(alice)
    assert summary["count"] == 3
    assert summary["total"] == 35
    totals = dict(db.get_category_totals(alice))
    assert totals["Food"] == 30
    assert totals["Transport"] == 5


def test_summary_empty_is_zero(ctx):
    _, alice, _ = ctx
    summary = db.get_expense_summary(alice)
    assert summary["total"] == 0
    assert summary["count"] == 0


# --- ownership isolation --------------------------------------------------

def test_cannot_read_others_expense(ctx):
    _, alice, bob = ctx
    eid = db.create_expense(alice, 10, "Food", "2026-07-01")
    assert db.get_expense_for_user(eid, bob) is None


def test_cannot_update_others_expense(ctx):
    _, alice, bob = ctx
    eid = db.create_expense(alice, 10, "Food", "2026-07-01")
    affected = db.update_expense(eid, bob, 999, "Food", "2026-07-01", None)
    assert affected == 0
    assert db.get_expense_for_user(eid, alice)["amount"] == 10


def test_cannot_delete_others_expense(ctx):
    _, alice, bob = ctx
    eid = db.create_expense(alice, 10, "Food", "2026-07-01")
    affected = db.delete_expense(eid, bob)
    assert affected == 0
    assert db.get_expense_for_user(eid, alice) is not None


# --- routes ---------------------------------------------------------------

def test_dashboard_requires_login(ctx):
    client, _, _ = ctx
    resp = client.get("/dashboard")
    assert resp.status_code == 302
    assert "/login" in resp.headers["Location"]


def test_add_expense_route(ctx):
    client, alice, _ = ctx
    _login(client, alice)
    resp = client.post(
        "/expenses/add",
        data={"amount": "42.50", "category": "Food",
              "date": "2026-07-20", "description": "Dinner"},
    )
    assert resp.status_code == 302
    rows = db.get_expenses_for_user(alice)
    assert len(rows) == 1
    assert rows[0]["amount"] == 42.5


def test_add_expense_rejects_bad_amount(ctx):
    client, alice, _ = ctx
    _login(client, alice)
    resp = client.post(
        "/expenses/add",
        data={"amount": "-5", "category": "Food", "date": "2026-07-20"},
    )
    assert resp.status_code == 200  # re-rendered form
    assert db.get_expense_summary(alice)["count"] == 0


def test_edit_expense_route(ctx):
    client, alice, _ = ctx
    _login(client, alice)
    eid = db.create_expense(alice, 10, "Food", "2026-07-01")
    resp = client.post(
        f"/expenses/{eid}/edit",
        data={"amount": "99", "category": "Bills", "date": "2026-07-05"},
    )
    assert resp.status_code == 302
    row = db.get_expense_for_user(eid, alice)
    assert row["amount"] == 99
    assert row["category"] == "Bills"


def test_delete_expense_route(ctx):
    client, alice, _ = ctx
    _login(client, alice)
    eid = db.create_expense(alice, 10, "Food", "2026-07-01")
    resp = client.post(f"/expenses/{eid}/delete")
    assert resp.status_code == 302
    assert db.get_expense_for_user(eid, alice) is None


def test_edit_others_expense_redirects(ctx):
    client, alice, bob = ctx
    eid = db.create_expense(alice, 10, "Food", "2026-07-01")
    _login(client, bob)
    resp = client.get(f"/expenses/{eid}/edit")
    assert resp.status_code == 302  # bounced to dashboard, not shown
    assert db.get_expense_for_user(eid, alice)["amount"] == 10
