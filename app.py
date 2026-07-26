import os
from functools import wraps

from flask import (
    Flask,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash

from database.db import get_user_by_email, get_user_by_id, init_db

app = Flask(__name__)

# Required for signed-cookie sessions. Read from the environment in
# production; fall back to a dev-only value locally. Never commit a real secret.
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-change-me")

# Ensure the database and tables exist before the app serves requests.
init_db()


# ------------------------------------------------------------------ #
# Auth helpers                                                        #
# ------------------------------------------------------------------ #

def current_user():
    """Return the signed-in user's row, or None if nobody is signed in."""
    user_id = session.get("user_id")
    if user_id is None:
        return None
    return get_user_by_id(user_id)


@app.context_processor
def inject_user():
    """Expose the current user to every template (for nav state, etc.)."""
    return {"current_user": current_user()}


def login_required(view):
    """Redirect anonymous users to the login page."""
    @wraps(view)
    def wrapped(*args, **kwargs):
        if session.get("user_id") is None:
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


def anonymous_only(view):
    """Keep already-signed-in users off pages meant for guests (login/register)."""
    @wraps(view)
    def wrapped(*args, **kwargs):
        if session.get("user_id") is not None:
            return redirect(url_for("landing"))
        return view(*args, **kwargs)
    return wrapped


# ------------------------------------------------------------------ #
# Routes                                                              #
# ------------------------------------------------------------------ #

@app.route("/")
def landing():
    return render_template("landing.html")


@app.route("/register")
@anonymous_only
def register():
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
@anonymous_only
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        user = get_user_by_email(email)
        # One generic message for both cases, so we never reveal which
        # accounts exist.
        if user is None or not check_password_hash(
            user["password_hash"], password
        ):
            flash("Invalid email or password.")
            return render_template("login.html")

        session.clear()
        session["user_id"] = user["id"]
        flash(f"Welcome back, {user['name']}.")
        return redirect(url_for("landing"))

    return render_template("login.html")


@app.route("/terms")
def terms():
    return render_template("terms.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been signed out.")
    return redirect(url_for("landing"))


@app.route("/profile")
def profile():
    return "Profile page — coming in Step 4"


@app.route("/expenses/add")
def add_expense():
    return "Add expense — coming in Step 7"


@app.route("/expenses/<int:id>/edit")
def edit_expense(id):
    return "Edit expense — coming in Step 8"


@app.route("/expenses/<int:id>/delete")
def delete_expense(id):
    return "Delete expense — coming in Step 9"


if __name__ == "__main__":
    app.run(debug=True, port=5001)
