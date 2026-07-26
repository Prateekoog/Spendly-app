# Spec: Spendly Database Layer

## Overview
Defines the SQLite database layer for Spendly, a Flask personal expense
tracker. All database access lives in `database/db.py` using the standard-library
`sqlite3` module with raw SQL. No ORM.

This document specifies the schema and the acceptance criteria the
implementation must satisfy. It does not contain application code.

## Scope
- Two tables: `users` and `expenses`.
- Three public functions in `database/db.py`: `get_db`, `init_db`, `seed_data`.
- Schema creation, connection handling, and development seed data.

Out of scope: routes, auth flows, templates, analytics queries.

## Schema

### Table: `users`
| Column          | Type     | Constraints                                   |
|-----------------|----------|-----------------------------------------------|
| `id`            | INTEGER  | PRIMARY KEY AUTOINCREMENT                      |
| `name`          | TEXT     | NOT NULL                                       |
| `email`         | TEXT     | NOT NULL, UNIQUE                               |
| `password_hash` | TEXT     | NOT NULL                                       |
| `created_at`    | TEXT     | NOT NULL, defaults to current timestamp        |

Notes:
- `email` must be unique across all users.
- `password_hash` stores a Werkzeug-generated hash — never a plaintext password.
- `created_at` is an ISO-8601 timestamp string.

### Table: `expenses`
| Column        | Type     | Constraints                                       |
|---------------|----------|---------------------------------------------------|
| `id`          | INTEGER  | PRIMARY KEY AUTOINCREMENT                          |
| `user_id`     | INTEGER  | NOT NULL, FOREIGN KEY → `users(id)`               |
| `amount`      | REAL     | NOT NULL                                          |
| `category`    | TEXT     | NOT NULL                                          |
| `date`        | TEXT     | NOT NULL, format `'YYYY-MM-DD'`                    |
| `description` | TEXT     | nullable                                          |

Notes:
- `user_id` references `users(id)`. Deleting a user should cascade to
  that user's expenses (`ON DELETE CASCADE`).
- `amount` is stored as `REAL`.
- `date` is stored as an ISO date string `'YYYY-MM-DD'` (text, not a number).

## Public Functions (`database/db.py`)
The following names must not change — other code depends on them.

- `get_db()` — returns a `sqlite3.Connection` with:
  - `row_factory` set to `sqlite3.Row` so rows are accessible by column name.
  - `PRAGMA foreign_keys = ON` executed on the connection.
- `init_db()` — creates both tables using `CREATE TABLE IF NOT EXISTS`.
  Safe to run when the tables already exist.
- `seed_data()` — inserts sample development data. Must be idempotent:
  running it repeatedly does not create duplicate rows or raise.

## Acceptance Criteria
The implementation is correct only if all of the following hold:

1. **Raw sqlite3 only** — uses the standard-library `sqlite3` module. No
   SQLAlchemy or any other ORM.
2. **Parameterized queries** — every query uses `?` placeholders. SQL is
   never built with f-strings, `%`, `.format()`, or string concatenation of
   user data.
3. **Foreign keys enforced** — every connection returned by `get_db()` has
   `PRAGMA foreign_keys = ON` applied.
4. **Password hashing** — passwords are hashed with Werkzeug
   (`generate_password_hash`) before storage; plaintext passwords are never
   written to the database.
5. **Amount type** — `amount` is stored as `REAL`.
6. **Date format** — `date` is stored as `'YYYY-MM-DD'` text.
7. **Idempotent seeding** — `seed_data()` can run repeatedly without creating
   duplicate rows or raising an error (e.g. guard on unique `email`, or use
   `INSERT OR IGNORE` / existence checks).
8. **Stable function names** — `get_db`, `init_db`, and `seed_data` keep
   exactly these names.
9. **Schema shape** — `users` and `expenses` have exactly the columns listed
   above, with the stated constraints and the `expenses.user_id → users.id`
   foreign key.

## Verification Checklist
- Running `init_db()` twice does not raise (uses `IF NOT EXISTS`).
- Running `seed_data()` twice leaves the same number of rows as running it once.
- Inserting an expense with a `user_id` that does not exist fails (FK enforced).
- Inserting a second user with an existing `email` fails (UNIQUE enforced).
- A stored password does not equal the plaintext value it was created from.
