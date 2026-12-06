from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash

app = Flask(__name__)
app.secret_key = "supermarket-pos-secret-key-change-in-prod"

# كلمة السر للجميع: 123 (بدون إظهارها في واجهة تسجيل الدخول)
USERS = {
    "admin": {"password": "123", "role": "admin", "name": "Store Manager"},
    "cashier": {"password": "123", "role": "cashier", "name": "Cashier Desk 1"},
}

# أكواد الخصم المتاحة في النظام
PROMO_CODES = {
    "SAVE10": {"type": "percent", "value": 10, "min_total": 0, "description": "10% off total bill"},
    "WELCOME20": {"type": "fixed", "value": 20.0, "min_total": 100.0, "description": "20 EGP off orders >= 100 EGP"},
    "VIP15": {"type": "percent", "value": 15, "min_total": 200.0, "description": "15% off orders >= 200 EGP"},
}

SAMPLE_CART = [
    {"name": "Fresh Milk 1L", "price": 45.0, "qty": 2},
    {"name": "Whole Wheat Bread", "price": 25.0, "qty": 1},
    {"name": "Cheddar Cheese 250g", "price": 65.0, "qty": 1},
]


def calculate_promo_discount(code: str, subtotal: float):
    code = (code or "").strip().upper()
    if not code:
        return 0.0, "Please enter a promo code."

    promo = PROMO_CODES.get(code)
    if not promo:
        return 0.0, f"Invalid promo code '{code}'."

    if subtotal < promo["min_total"]:
        return 0.0, f"Minimum order of {promo['min_total']:.2f} EGP required for '{code}'."

    if promo["type"] == "percent":
        discount = round(subtotal * (promo["value"] / 100.0), 2)
    else:
        discount = min(float(promo["value"]), subtotal)

    return discount, None


def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "user" not in session:
            flash("Please sign in first to continue.", "warning")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated_function


def role_required(*allowed_roles):
    def decorator(f):
        @wraps(f)
        @login_required
        def decorated_function(*args, **kwargs):
            if session.get("role") not in allowed_roles:
                flash("Access restricted: Cashier accounts can only access POS.", "danger")
                return redirect(url_for("pos"))
            return f(*args, **kwargs)
        return decorated_function
    return decorator


@app.route("/", methods=["GET", "POST"])
@app.route("/login", methods=["GET", "POST"])
def login():
    if "user" in session:
        return redirect(url_for("dashboard" if session.get("role") == "admin" else "pos"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()

        user = USERS.get(username)
        if user and user["password"] == password:
            session["user"] = username
            session["role"] = user["role"]
            session["name"] = user["name"]
            return redirect(url_for("dashboard" if user["role"] == "admin" else "pos"))

        flash("Invalid username or password.", "danger")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have signed out.", "info")
    return redirect(url_for("login"))


@app.route("/dashboard")
@role_required("admin")
def dashboard():
    return render_template("dashboard.html", name=session.get("name"), role=session.get("role"))


@app.route("/pos", methods=["GET", "POST"])
@login_required
def pos():
    subtotal = round(sum(item["price"] * item["qty"] for item in SAMPLE_CART), 2)

    if request.method == "POST":
        action = request.form.get("action")
        if action == "apply_promo":
            code = request.form.get("promo_code", "").strip().upper()
            discount, error = calculate_promo_discount(code, subtotal)
            if error:
                session.pop("promo_code", None)
                flash(error, "danger")
            else:
                session["promo_code"] = code
                flash(f"Promo code '{code}' applied! You saved {discount:.2f} EGP.", "success")
        elif action == "remove_promo":
            session.pop("promo_code", None)
            flash("Promo code removed.", "info")

        return redirect(url_for("pos"))

    applied_code = session.get("promo_code")
    discount = 0.0
    if applied_code:
        discount, error = calculate_promo_discount(applied_code, subtotal)
        if error:
            session.pop("promo_code", None)
            applied_code = None

    final_total = round(max(subtotal - discount, 0.0), 2)

    return render_template(
        "pos.html",
        name=session.get("name"),
        role=session.get("role"),
        cart=SAMPLE_CART,
        subtotal=subtotal,
        discount=discount,
        final_total=final_total,
        applied_code=applied_code,
        promo_codes=PROMO_CODES,
    )


if __name__ == "__main__":
    app.run(debug=True)