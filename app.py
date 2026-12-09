import json
import os
from datetime import datetime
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

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "supermarket-pos-secret-key")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PRODUCTS_FILE = os.path.join(BASE_DIR, "products.json")
LOW_STOCK_THRESHOLD = 5
EXPIRING_SOON_DAYS = 7

USERS = {
    "admin": {"password": "123", "role": "admin", "name": "Store Manager"},
    "cashier": {"password": "123", "role": "cashier", "name": "Cashier Desk 1"},
}

PROMO_CODES = {
    "SAVE10": {"type": "percent", "value": 10, "min_total": 0, "description": "10% off total bill"},
    "WELCOME20": {"type": "percent", "value": 20, "min_total": 50, "description": "20% off orders >= 50"},
    "VIP15": {"type": "fixed", "value": 15, "min_total": 100, "description": "$15 off orders >= 100"},
}

SAMPLE_CART = [
    {"id": 1, "name": "Milk", "price": 25.0, "qty": 2},
    {"id": 2, "name": "Bread", "price": 10.0, "qty": 3},
]


def load_products():
    if not os.path.exists(PRODUCTS_FILE):
        default_products = [
            {
                "id": 1,
                "name": "Milk",
                "price": 25.0,
                "stock": 20,
                "category": "Dairy",
                "expiry_date": "2026-12-20",
            },
            {
                "id": 2,
                "name": "Bread",
                "price": 10.0,
                "stock": 4,
                "category": "Bakery",
                "expiry_date": "2026-12-12",
            },
            {
                "id": 3,
                "name": "Eggs",
                "price": 60.0,
                "stock": 0,
                "category": "Dairy",
                "expiry_date": "2026-12-01",
            },
        ]
        save_products(default_products)
        return default_products

    with open(PRODUCTS_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
        if isinstance(data, list):
            return data
        return data.get("products", [])


def save_products(products):
    with open(PRODUCTS_FILE, "w", encoding="utf-8") as f:
        json.dump(products, f, indent=2, ensure_ascii=False)


def find_product_index(products, product_id):
    for idx, item in enumerate(products):
        if str(item.get("id")) == str(product_id):
            return idx
    return -1


def parse_expiry_date(date_str):
    if not date_str:
        return None
    cleaned = str(date_str).strip()
    if not cleaned:
        return None
    try:
        return datetime.strptime(cleaned, "%Y-%m-%d").date()
    except ValueError:
        return None


def evaluate_product_alerts(product, reference_date=None):
    today = reference_date or datetime.now().date()
    stock = int(product.get("stock", 0))
    expiry_raw = str(product.get("expiry_date") or "").strip()
    expiry_dt = parse_expiry_date(expiry_raw)

    if stock <= 0:
        stock_status = "out_of_stock"
    elif stock <= LOW_STOCK_THRESHOLD:
        stock_status = "low_stock"
    else:
        stock_status = "ok"

    if not expiry_raw:
        expiry_status = "no_expiry"
    elif expiry_dt is None:
        expiry_status = "invalid_date"
    else:
        days_left = (expiry_dt - today).days
        if days_left < 0:
            expiry_status = "expired"
        elif days_left <= EXPIRING_SOON_DAYS:
            expiry_status = "expiring_soon"
        else:
            expiry_status = "valid"

    has_alert = (stock_status in ("out_of_stock", "low_stock")) or (
        expiry_status in ("expired", "expiring_soon")
    )

    enriched = dict(product)
    enriched["expiry_date"] = expiry_raw
    enriched["stock_status"] = stock_status
    enriched["expiry_status"] = expiry_status
    enriched["has_alert"] = has_alert
    return enriched


def login_required(view_func):
    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if "user" not in session:
            flash("Please log in first.", "warning")
            return redirect(url_for("login"))
        return view_func(*args, **kwargs)

    return wrapped


def role_required(*allowed_roles):
    def decorator(view_func):
        @wraps(view_func)
        def wrapped(*args, **kwargs):
            if "user" not in session:
                flash("Please log in first.", "warning")
                return redirect(url_for("login"))
            user_role = session.get("role")
            if user_role not in allowed_roles:
                flash("Access denied: insufficient permissions.", "danger")
                return redirect(url_for("pos"))
            return view_func(*args, **kwargs)

        return wrapped

    return decorator


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip().lower()
        password = request.form.get("password", "").strip()
        user = USERS.get(username)
        if user and user["password"] == password:
            session["user"] = username
            session["role"] = user["role"]
            session["name"] = user["name"]
            flash(f"Welcome back, {user['name']}!", "success")
            if user["role"] == "admin":
                return redirect(url_for("dashboard"))
            return redirect(url_for("pos"))
        flash("Invalid username or password.", "danger")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("login"))


@app.route("/")
@login_required
def home():
    if session.get("role") == "admin":
        return redirect(url_for("dashboard"))
    return redirect(url_for("pos"))


@app.route("/dashboard")
@role_required("admin")
def dashboard():
    products = load_products()
    return render_template("dashboard.html", products=products, promo_codes=PROMO_CODES)


@app.route("/pos", methods=["GET", "POST"])
@login_required
def pos():
    products = load_products()
    cart = session.get("cart", list(SAMPLE_CART))
    applied_code = session.get("promo_code")

    subtotal = sum(item["price"] * item["qty"] for item in cart)
    discount = 0.0

    if request.method == "POST":
        code = request.form.get("promo_code", "").strip().upper()
        if not code:
            session.pop("promo_code", None)
            applied_code = None
            flash("Promo code cleared.", "info")
        elif code not in PROMO_CODES:
            flash("Invalid promo code.", "danger")
        else:
            rule = PROMO_CODES[code]
            if subtotal < rule["min_total"]:
                flash(
                    f"Code {code} requires a minimum subtotal of {rule['min_total']:.2f}.",
                    "warning",
                )
            else:
                session["promo_code"] = code
                applied_code = code
                flash(f"Promo code {code} applied!", "success")

    if applied_code and applied_code in PROMO_CODES:
        rule = PROMO_CODES[applied_code]
        if subtotal >= rule["min_total"]:
            if rule["type"] == "percent":
                discount = round(subtotal * (rule["value"] / 100.0), 2)
            elif rule["type"] == "fixed":
                discount = round(min(float(rule["value"]), subtotal), 2)
        else:
            session.pop("promo_code", None)
            applied_code = None
            discount = 0.0

    total = round(max(subtotal - discount, 0.0), 2)
    return render_template(
        "pos.html",
        products=products,
        cart=cart,
        subtotal=round(subtotal, 2),
        discount=discount,
        total=total,
        applied_code=applied_code,
        promo_codes=PROMO_CODES,
    )


@app.route("/inventory", methods=["GET", "POST"])
@role_required("admin")
def inventory():
    raw_products = load_products()

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        category = request.form.get("category", "General").strip() or "General"
        price_raw = request.form.get("price", "").strip()
        stock_raw = request.form.get("stock", "").strip()
        expiry_raw = request.form.get("expiry_date", "").strip()

        if not name:
            flash("Product name is required.", "danger")
            return redirect(url_for("inventory"))

        try:
            price = float(price_raw)
            stock = int(stock_raw)
        except ValueError:
            flash("Price must be a valid number and stock must be a valid integer.", "danger")
            return redirect(url_for("inventory"))

        if price <= 0:
            flash("Price must be greater than 0.", "danger")
            return redirect(url_for("inventory"))

        if stock < 0:
            flash("Stock cannot be negative.", "danger")
            return redirect(url_for("inventory"))

        if expiry_raw and parse_expiry_date(expiry_raw) is None:
            flash("Expiry date must be in YYYY-MM-DD format.", "danger")
            return redirect(url_for("inventory"))

        next_id = max([int(p.get("id", 0)) for p in raw_products] + [0]) + 1
        new_product = {
            "id": next_id,
            "name": name,
            "price": round(price, 2),
            "stock": stock,
            "category": category,
            "expiry_date": expiry_raw,
        }
        raw_products.append(new_product)
        save_products(raw_products)
        flash(f"Product '{name}' added successfully.", "success")
        return redirect(url_for("inventory"))

    enriched_products = [evaluate_product_alerts(p) for p in raw_products]
    alert_count = sum(1 for p in enriched_products if p["has_alert"])
    return render_template(
        "inventory.html",
        products=enriched_products,
        editing_product=None,
        alert_count=alert_count,
    )


@app.route("/inventory/edit/<int:product_id>", methods=["GET", "POST"])
@role_required("admin")
def edit_product(product_id):
    raw_products = load_products()
    idx = find_product_index(raw_products, product_id)

    if idx == -1:
        flash("Product not found.", "danger")
        return redirect(url_for("inventory"))

    product = raw_products[idx]
    enriched_products = [evaluate_product_alerts(p) for p in raw_products]
    alert_count = sum(1 for p in enriched_products if p["has_alert"])

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        category = request.form.get("category", product.get("category", "General")).strip() or "General"
        price_raw = request.form.get("price", "").strip()
        stock_raw = request.form.get("stock", "").strip()
        expiry_raw = request.form.get("expiry_date", "").strip()

        if not name:
            flash("Product name cannot be empty.", "danger")
            return render_template(
                "inventory.html",
                products=enriched_products,
                editing_product=product,
                alert_count=alert_count,
            )

        try:
            price = float(price_raw)
            stock = int(stock_raw)
        except ValueError:
            flash("Invalid price or stock value.", "danger")
            return render_template(
                "inventory.html",
                products=enriched_products,
                editing_product=product,
                alert_count=alert_count,
            )

        if price <= 0:
            flash("Price must be greater than zero.", "danger")
            return render_template(
                "inventory.html",
                products=enriched_products,
                editing_product=product,
                alert_count=alert_count,
            )

        if stock < 0:
            flash("Stock quantity cannot be negative.", "danger")
            return render_template(
                "inventory.html",
                products=enriched_products,
                editing_product=product,
                alert_count=alert_count,
            )

        if expiry_raw and parse_expiry_date(expiry_raw) is None:
            flash("Expiry date must be in YYYY-MM-DD format.", "danger")
            return render_template(
                "inventory.html",
                products=enriched_products,
                editing_product=product,
                alert_count=alert_count,
            )

        raw_products[idx] = {
            **product,
            "id": product["id"],
            "name": name,
            "price": round(price, 2),
            "stock": stock,
            "category": category,
            "expiry_date": expiry_raw,
        }
        save_products(raw_products)
        flash(f"Product '{name}' updated successfully.", "success")
        return redirect(url_for("inventory"))

    return render_template(
        "inventory.html",
        products=enriched_products,
        editing_product=product,
        alert_count=alert_count,
    )


@app.route("/inventory/delete/<int:product_id>", methods=["POST"])
@role_required("admin")
def delete_product(product_id):
    raw_products = load_products()
    idx = find_product_index(raw_products, product_id)

    if idx == -1:
        flash("Product not found or already deleted.", "warning")
        return redirect(url_for("inventory"))

    deleted_name = raw_products[idx].get("name", "Product")
    raw_products.pop(idx)
    save_products(raw_products)
    flash(f"Product '{deleted_name}' deleted successfully.", "success")
    return redirect(url_for("inventory"))


if __name__ == "__main__":
    app.run(debug=True)
