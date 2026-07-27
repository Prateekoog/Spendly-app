"""Tests for Spendly login/logout.

These mirror the Acceptance Criteria in specs/login-and-logout.md. Each test
runs against a fresh temporary database so the real spendly.db is never touched.
"""

import pytest
from werkzeug.security import generate_password_hash

import database.db as db
import app as app_module

EMAIL = "riya@spendly.com"
PASSWORD = "correct-horse"


@pytest.fixture
def client(tmp_path, monkeypatch):
    """A test client backed by a temp DB seeded with one known user."""
    test_db = tmp_path / "test_spendly.db"
    monkeypatch.setattr(db, "DB_PATH", str(test_db))
    db.init_db()

    conn = db.get_db()
    conn.execute(
        "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
        ("Riya Gupta", EMAIL, generate_password_hash(PASSWORD)),
    )
    conn.commit()
    conn.close()

    app_module.app.config["TESTING"] = True
    app_module.app.secret_key = "test-secret"
    return app_module.app.test_client()


def _login(client, email=EMAIL, password=PASSWORD):
    return client.post(
        "/login",
        data={"email": email, "password": password},
        follow_redirects=False,
    )


# 1. Successful login sets the session and redirects.
def test_login_success_sets_session(client):
    resp = _login(client)
    assert resp.status_code == 302
    with client.session_transaction() as sess:
        assert sess.get("user_id") is not None


# 2. Wrong password: no session, form re-rendered.
def test_wrong_password_no_session(client):
    resp = _login(client, password="nope")
    assert resp.status_code == 200
    with client.session_transaction() as sess:
        assert "user_id" not in sess


# 3. Unknown email behaves like wrong password.
def test_unknown_email_no_session(client):
    resp = _login(client, email="ghost@spendly.com")
    assert resp.status_code == 200
    with client.session_transaction() as sess:
        assert "user_id" not in sess


# 4. No user enumeration: unknown email and wrong password are indistinguishable.
def test_no_user_enumeration(client):
    wrong_pw = _login(client, password="nope")
    unknown = _login(client, email="ghost@spendly.com")
    assert wrong_pw.status_code == unknown.status_code
    assert wrong_pw.data == unknown.data


# 5. Logout clears the session.
def test_logout_clears_session(client):
    _login(client)
    resp = client.get("/logout")
    assert resp.status_code == 302
    with client.session_transaction() as sess:
        assert "user_id" not in sess


# 6. Logout is safe when nobody is signed in.
def test_logout_safe_when_anonymous(client):
    resp = client.get("/logout")
    assert resp.status_code == 302


# 7. login_required redirects anonymous users to /login.
def test_login_required_redirects_anonymous(client):
    @app_module.login_required
    def protected():
        return "secret"

    with app_module.app.test_request_context("/"):
        resp = protected()
        assert resp.status_code == 302
        assert "/login" in resp.headers["Location"]


# The reported bug: signed-in users must not reach /login or /register.
def test_login_redirects_when_authenticated(client):
    _login(client)
    resp = client.get("/login")
    assert resp.status_code == 302


def test_register_redirects_when_authenticated(client):
    _login(client)
    resp = client.get("/register")
    assert resp.status_code == 302
