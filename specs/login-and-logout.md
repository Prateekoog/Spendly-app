# Spec: Login and Logout

## Overview
Adds session-based authentication to Spendly so a registered user can sign in,
stay signed in across requests, and sign out. Builds directly on the database
layer (`users` table, Werkzeug password hashes) specified in `database.md`.

Login verifies an email/password pair against the stored `password_hash` and,
on success, records the user's `id` in a Flask session. Logout clears that
session. A reusable `login_required` guard protects routes that need an
authenticated user.

This document specifies behaviour and acceptance criteria. It does not contain
application code.

## Scope
- `GET`/`POST` on `/login`, and `/logout`.
- Session management via Flask's signed-cookie session (`app.secret_key`).
- A `login_required` decorator for protecting future routes.
- Making the signed-in user's identity available to templates (nav state).

Out of scope: user registration backend (its own step), password reset,
"remember me", rate limiting, expenses/dashboard routes.

## Dependencies
- The database layer from `database.md` — `get_db()` and the `users` table
  with a Werkzeug `password_hash` column.
- `werkzeug.security.check_password_hash` (already a dependency).
- Flask's built-in `session`, `flash`, `redirect`, `url_for`, `request`.
- No new third-party packages.

## Routes to Implement
| Method     | Path      | Purpose                                                        |
|------------|-----------|----------------------------------------------------------------|
| `GET`      | `/login`  | Render the sign-in form (`login.html`).                        |
| `POST`     | `/login`  | Validate credentials; on success set the session and redirect. |
| `GET`      | `/logout` | Clear the session and redirect to the landing page.            |

Behaviour:
- **`GET /login`** — if a user is already signed in, redirect them away from
  the form (to the landing page for now); otherwise render `login.html`.
- **`POST /login`** — read `email` and `password` from the form. Look up the
  user by `email` with a parameterized query. If the user exists **and**
  `check_password_hash(row["password_hash"], password)` is true, store
  `session["user_id"]` (and optionally `session["user_name"]`), flash a success
  message, and redirect. If either check fails, flash a single generic error
  ("Invalid email or password.") and re-render the form. Never reveal whether
  it was the email or the password that was wrong.
- **`GET /logout`** — call `session.clear()` (or pop `user_id`), flash a
  sign-out message, and redirect to the landing page. Safe to hit when not
  signed in (no error).

The existing placeholder `logout` route in `app.py` is replaced by the real one.

## Database Changes
None. This feature only reads the `users` table (`SELECT ... WHERE email = ?`).
No schema, column, or migration changes.

## Templates to Create / Modify
- **`templates/login.html`** (modify) — already posts to `/login`. Switch its
  error display from the ad-hoc `{% if error %}` block to rendering Flask
  flashed messages, so error and success copy is consistent app-wide.
- **`templates/base.html`** (modify) —
  - Render flashed messages once, near the top of `main`, so every page shows
    them.
  - Make the navbar auth-aware: when signed in, show the user's name / a
    "Sign out" link (`url_for('logout')`); when signed out, keep the existing
    "Sign in" / "Get started" links.

## Files Modified
- `app.py` — add `app.secret_key`; implement `GET`/`POST` `/login`; replace the
  placeholder `/logout`; add the `login_required` decorator (and a small helper
  to fetch the current user for templates, e.g. a `context_processor`).
- `templates/login.html` — use flashed messages (see above).
- `templates/base.html` — flash rendering + auth-aware navbar.
- `static/css/style.css` — only if a flash/message style is needed; reuse
  existing `.auth-error` and CSS variables before adding anything new.

## New Files Created
- None required. (If the auth helpers grow, they may later move to an
  `auth.py`, but this step keeps them in `app.py`.)
- Tests: `tests/test_auth.py` (see Acceptance Criteria) — new test file.

## New Dependencies
None.

## Rules of Implementation
Follow `CLAUDE.md`. Specifically:
- **Parameterized queries only** — look users up with `?` placeholders; never
  build SQL from form input.
- **Password checking** — verify with `check_password_hash`. Never compare
  plaintext, never log or flash the password, never store it in the session.
- **Hash on the way in only** — this step does not create users, so it does not
  call `generate_password_hash`; it only checks.
- **Sessions** — require `app.secret_key`. Read it from an environment variable
  with a dev fallback; never commit a real secret. Store only the `user_id`
  (and display name) in the session — no sensitive data.
- **Generic auth errors** — one message for both "no such email" and "wrong
  password", to avoid leaking which accounts exist.
- **User-facing copy via `flash()`** — plain, active voice.
- **Templates use `url_for()`** — never hardcode `/login` or `/logout` in
  templates.
- **Port 5001** for the dev server; **`spendly.db`, `venv/`, `.env` stay
  gitignored.**
- Keep route functions thin; keep any SQL in `database/db.py` if a reusable
  helper (e.g. `get_user_by_email`) is warranted, rather than inline in the
  route.

## Acceptance Criteria (Definition of Done)
The implementation is correct only if all of the following hold:

1. **Successful login** — posting a valid email + correct password sets
   `session["user_id"]` to that user's `id` and redirects (302) away from the
   form.
2. **Wrong password** — posting a valid email with the wrong password does not
   set the session and re-shows the form with the generic error.
3. **Unknown email** — posting an email not in the database behaves identically
   to the wrong-password case (same generic message, no session).
4. **No user enumeration** — the response for "unknown email" and "wrong
   password" is indistinguishable (same status, same message).
5. **Logout clears session** — visiting `/logout` removes `user_id` from the
   session and redirects to the landing page; a subsequent request is treated
   as signed out.
6. **Logout is safe when signed out** — hitting `/logout` without a session
   does not error.
7. **`login_required` guard** — a route decorated with `login_required`
   redirects anonymous users to `/login`; signed-in users reach it.
8. **Secret key present** — `app.secret_key` is configured so sessions work; it
   is not a hardcoded committed secret.
9. **Parameterized lookup** — the user lookup uses a `?` placeholder, not string
   formatting.
10. **Passwords never exposed** — the plaintext password is never stored in the
    session, logged, or flashed; the stored hash never equals the plaintext.
11. **Auth-aware UI** — when signed in, the navbar shows a working "Sign out"
    link; when signed out, it shows "Sign in" / "Get started".

## Verification Checklist
- Seed a known user (e.g. via `/seed-user` or `seed_data`), then log in with
  its email and `check_password_hash`-valid password → redirected, session set.
- Log in with that email but a wrong password → generic error, no session.
- Log in with a nonexistent email → identical generic error, no session.
- After login, hit `/logout` → session cleared, landing page, nav shows signed-out.
- Request a `login_required`-protected route while anonymous → redirected to
  `/login`.
- `tests/test_auth.py` covers criteria 1–7 using the pytest + pytest-flask
  setup already in `requirements.txt`.
