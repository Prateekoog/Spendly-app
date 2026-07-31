import os
from datetime import date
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

from database.db import (
    create_expense,
    create_user,
    delete_expense as db_delete_expense,
    get_category_totals,
    get_expense_for_user,
    get_expense_summary,
    get_expenses_for_user,
    get_user_by_email,
    get_user_by_id,
    init_db,
    update_expense,
)

app = Flask(__name__)

# Required for signed-cookie sessions. Read from the environment in
# production; fall back to a dev-only value locally. Never commit a real secret.
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-change-me")

# Ensure the database and tables exist before the app serves requests.
init_db()

# Categories offered in the expense form. Kept here so routes and templates
# share one list.
CATEGORIES = [
    "Food",
    "Transport",
    "Entertainment",
    "Shopping",
    "Bills",
    "Health",
    "Other",
]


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


@app.route("/register", methods=["GET", "POST"])
@anonymous_only
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        if not name or not email or not password:
            flash("Please fill in your name, email, and password.")
            return render_template("register.html")

        if len(password) < 8:
            flash("Password must be at least 8 characters.")
            return render_template("register.html")

        if get_user_by_email(email) is not None:
            flash("An account with that email already exists.")
            return render_template("register.html")

        user_id = create_user(name, email, password)

        # Sign the new user in straight away.
        session.clear()
        session["user_id"] = user_id
        flash(f"Welcome to Spendly, {name}.")
        return redirect(url_for("dashboard"))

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
        return redirect(url_for("dashboard"))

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


@app.route("/dashboard")
@login_required
def dashboard():
    user_id = session["user_id"]
    # Optional date-range filter from the querystring ('YYYY-MM-DD' strings).
    start = request.args.get("start", "").strip() or None
    end = request.args.get("end", "").strip() or None

    summary = get_expense_summary(user_id, start, end)
    category_totals = get_category_totals(user_id, start, end)
    expenses = get_expenses_for_user(user_id, start, end)

    # Largest category total, used to scale the analytics bars.
    max_total = max((t for _, t in category_totals), default=0)

    return render_template(
        "dashboard.html",
        summary=summary,
        category_totals=category_totals,
        max_total=max_total,
        expenses=expenses,
        start=start or "",
        end=end or "",
    )


def _parse_expense_form():
    """Validate expense form input.

    Returns (data, error): data is a dict of clean fields on success, or None
    with an error message string on failure.
    """
    amount_raw = request.form.get("amount", "").strip()
    category = request.form.get("category", "").strip()
    date_str = request.form.get("date", "").strip()
    description = request.form.get("description", "").strip() or None

    if not amount_raw or not category or not date_str:
        return None, "Amount, category, and date are required."

    try:
        amount = float(amount_raw)
    except ValueError:
        return None, "Amount must be a number."
    if amount <= 0:
        return None, "Amount must be greater than zero."

    try:
        date.fromisoformat(date_str)  # enforce 'YYYY-MM-DD'
    except ValueError:
        return None, "Date must be a valid date."

    return {
        "amount": amount,
        "category": category,
        "date": date_str,
        "description": description,
    }, None


@app.route("/expenses/add", methods=["GET", "POST"])
@login_required
def add_expense():
    if request.method == "POST":
        data, error = _parse_expense_form()
        if error:
            flash(error)
            return render_template(
                "expense_form.html",
                categories=CATEGORIES,
                expense=request.form,
                mode="add",
            )
        create_expense(session["user_id"], **data)
        flash("Expense added.")
        return redirect(url_for("dashboard"))

    # Prefill the date with today for convenience.
    return render_template(
        "expense_form.html",
        categories=CATEGORIES,
        expense={"date": date.today().isoformat()},
        mode="add",
    )


@app.route("/expenses/<int:id>/edit", methods=["GET", "POST"])
@login_required
def edit_expense(id):
    expense = get_expense_for_user(id, session["user_id"])
    if expense is None:
        flash("That expense doesn't exist.")
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        data, error = _parse_expense_form()
        if error:
            flash(error)
            return render_template(
                "expense_form.html",
                categories=CATEGORIES,
                expense=request.form,
                mode="edit",
                expense_id=id,
            )
        update_expense(id, session["user_id"], **data)
        flash("Expense updated.")
        return redirect(url_for("dashboard"))

    return render_template(
        "expense_form.html",
        categories=CATEGORIES,
        expense=expense,
        mode="edit",
        expense_id=id,
    )


@app.route("/expenses/<int:id>/delete", methods=["POST"])
@login_required
def delete_expense(id):
    db_delete_expense(id, session["user_id"])
    flash("Expense deleted.")
    return redirect(url_for("dashboard"))


if __name__ == "__main__":
    app.run(debug=False, port=5001)
