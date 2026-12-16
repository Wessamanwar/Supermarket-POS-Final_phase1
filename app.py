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
SALES_FILE = os.path.join(BASE_DIR, "sales.json")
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

SAMPLE_SALES = [
    {"id": 101, "date": "2026-12-10", "total": 120.0, "payment_method": "Card", "category": "Dairy"},
    {"id": 102, "date": "2026-12-12", "total": 75.0, "payment_method": "Cash", "category": "Bakery"},
    {"id": 103, "date": "2026-12-14", "total": 155.0, "payment_method": "Cash", "category": "Dairy"},
]


def normalize_theme_mode(mode_value):
    cleaned = str(mode_value or "light").strip().lower()
    if cleaned in ("dark", "light"):
        return cleaned
    return "light"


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


def load_sales():
    if not os.path.exists(SALES_FILE):
        default_sales = [dict(rec) for rec in SAMPLE_SALES]
        save_sales(default_sales)
        return default_sales

    with open(SALES_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
        if isinstance(data, list):
            return data
        return data.get("sales", [])


def save_sales(sales_records):
    with open(SALES_FILE, "w", encoding="utf-8") as f:
        json.dump(sales_records, f, indent=2, ensure_ascii=False)


def find_product_index(products, product_id):
    for idx, item in enumerate(products):
        if str(item.get("id")) == str(product_id):
            return idx
    return -1


def find_product_by_id(products, product_id):
    for item in products:
        if str(item.get("id")) == str(product_id):
            return item
    return None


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


def calculate_cart_totals(cart, applied_code):
    subtotal = round(sum(float(item["price"]) * int(item["qty"]) for item in cart), 2)
    discount = 0.0
    valid_code = applied_code

    if valid_code and valid_code in PROMO_CODES:
        rule = PROMO_CODES[valid_code]
        if subtotal >= rule["min_total"]:
            if rule["type"] == "percent":
                discount = round(subtotal * (rule["value"] / 100.0), 2)
            elif rule["type"] == "fixed":
                discount = round(min(float(rule["value"]), subtotal), 2)
        else:
            valid_code = None
            discount = 0.0
    else:
        valid_code = None

    total = round(max(subtotal - discount, 0.0), 2)
    return subtotal, discount, total, valid_code


def calculate_change(total, cash_received):
    total_val = round(float(total), 2)
    cash_val = round(float(cash_received), 2)
    if cash_val < 0:
        return {"valid": False, "error": "Cash received cannot be negative.", "change": 0.0}
    if cash_val < total_val:
        shortage = round(total_val - cash_val, 2)
        return {
            "valid": False,
            "error": f"Insufficient cash. Missing {shortage:.2f}.",
            "change": 0.0,
        }
    return {"valid": True, "error": None, "change": round(cash_val - total_val, 2)}


def build_held_cart_entry(hold_id, label, cart_items, applied_code):
    copied_items = [dict(item) for item in cart_items]
    sub_val, _, tot_val, _ = calculate_cart_totals(copied_items, applied_code)
    return {
        "id": hold_id,
        "label": label,
        "items": copied_items,
        "item_count": len(copied_items),
        "promo_code": applied_code,
        "subtotal": sub_val,
        "total": tot_val,
        "held_at": datetime.now().strftime("%H:%M:%S"),
    }


def build_receipt_data(cart_items, applied_code=None, cashier_name="Cashier Desk 1", cash_received_raw=""):
    items = []
    for item in cart_items or []:
        qty = int(item.get("qty", 0))
        price = float(item.get("price", 0.0))
        items.append(
            {
                "id": item.get("id"),
                "name": item.get("name", "Item"),
                "price": round(price, 2),
                "qty": qty,
                "line_total": round(price * qty, 2),
            }
        )

    subtotal, discount, total, valid_code = calculate_cart_totals(items, applied_code)
    cash_info = None
    if str(cash_received_raw).strip() != "":
        try:
            cash_val = float(str(cash_received_raw).strip())
            cash_info = {"cash_received": round(cash_val, 2), **calculate_change(total, cash_val)}
        except ValueError:
            cash_info = None

    return {
        "receipt_number": f"RCPT-{datetime.now().strftime('%Y%m%d%H%M%S')}",
        "issued_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "cashier_name": cashier_name or "Cashier Desk 1",
        "items": items,
        "subtotal": subtotal,
        "discount": discount,
        "total": total,
        "promo_code": valid_code,
        "cash_info": cash_info,
    }


def filter_sales_records(sales_records, start_date="", end_date="", payment_method="All"):
    method_clean = str(payment_method or "All").strip()
    start_dt = parse_expiry_date(start_date) if start_date else None
    end_dt = parse_expiry_date(end_date) if end_date else None

    filtered = []
    for rec in sales_records or []:
        rec_method = str(rec.get("payment_method", "Other")).strip()
        if method_clean and method_clean.lower() != "all":
            if rec_method.lower() != method_clean.lower():
                continue

        rec_dt = parse_expiry_date(rec.get("date", ""))
        if start_dt and (rec_dt is None or rec_dt < start_dt):
            continue
        if end_dt and (rec_dt is None or rec_dt > end_dt):
            continue

        filtered.append(dict(rec))

    return filtered


def compute_sales_analytics(sales_records=None, products=None):
    records = sales_records if sales_records is not None else load_sales()
    prod_list = products if products is not None else []

    total_revenue = round(sum(float(r.get("total", 0.0)) for r in records), 2)
    total_orders = len(records)
    avg_order_value = round(total_revenue / total_orders, 2) if total_orders > 0 else 0.0

    payment_totals = {}
    category_totals = {}
    for rec in records:
        pm = str(rec.get("payment_method", "Other"))
        cat = str(rec.get("category", "General"))
        amt = float(rec.get("total", 0.0))
        payment_totals[pm] = round(payment_totals.get(pm, 0.0) + amt, 2)
        category_totals[cat] = round(category_totals.get(cat, 0.0) + amt, 2)

    inventory_value = round(
        sum(float(p.get("price", 0.0)) * int(p.get("stock", 0)) for p in prod_list), 2
    )

    return {
        "total_revenue": total_revenue,
        "total_orders": total_orders,
        "avg_order_value": avg_order_value,
        "payment_totals": payment_totals,
        "category_totals": category_totals,
        "inventory_value": inventory_value,
    }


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


@app.route("/theme/toggle", methods=["POST"])
@login_required
def toggle_theme():
    current_theme = normalize_theme_mode(session.get("theme", "light"))
    requested_theme = request.form.get("theme")
    if requested_theme in ("light", "dark"):
        next_theme = requested_theme
    else:
        next_theme = "dark" if current_theme == "light" else "light"
    session["theme"] = next_theme
    next_url = request.form.get("next") or request.referrer or url_for("dashboard")
    if not str(next_url).startswith("/"):
        next_url = url_for("dashboard")
    return redirect(next_url)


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
    start_date = request.args.get("start_date", "").strip()
    end_date = request.args.get("end_date", "").strip()
    payment_method = request.args.get("payment_method", "All").strip() or "All"

    all_sales = load_sales()
    filtered_sales = filter_sales_records(
        all_sales,
        start_date=start_date,
        end_date=end_date,
        payment_method=payment_method,
    )

    products = load_products()
    enriched_products = [evaluate_product_alerts(p) for p in products]
    alert_count = sum(1 for p in enriched_products if p["has_alert"])
    analytics = compute_sales_analytics(filtered_sales, products)
    theme_mode = normalize_theme_mode(session.get("theme", "light"))
    payment_methods = sorted({str(r.get("payment_method", "Other")) for r in all_sales} | {"Cash", "Card"})

    return render_template(
        "dashboard.html",
        products=enriched_products,
        promo_codes=PROMO_CODES,
        analytics=analytics,
        sales_records=filtered_sales,
        start_date=start_date,
        end_date=end_date,
        payment_method=payment_method,
        payment_methods=payment_methods,
        alert_count=alert_count,
        theme_mode=theme_mode,
    )


@app.route("/pos", methods=["GET", "POST"])
@login_required
def pos():
    products = load_products()
    if "cart" not in session:
        session["cart"] = [dict(item) for item in SAMPLE_CART]
    if "held_carts" not in session:
        session["held_carts"] = []

    cart = session.get("cart", [])
    held_carts = session.get("held_carts", [])
    applied_code = session.get("promo_code")
    cash_received_raw = session.get("cash_received", "")

    if request.method == "POST":
        action = request.form.get("action", "promo").strip()

        if action == "add_item":
            product_id = request.form.get("product_id")
            prod = find_product_by_id(products, product_id)
            if not prod:
                flash("Product not found.", "danger")
            else:
                stock_limit = int(prod.get("stock", 0))
                if stock_limit <= 0:
                    flash(f"'{prod['name']}' is out of stock.", "warning")
                else:
                    existing = next((c for c in cart if str(c["id"]) == str(prod["id"])), None)
                    current_qty = int(existing["qty"]) if existing else 0
                    if current_qty + 1 > stock_limit:
                        flash(f"Only {stock_limit} units of '{prod['name']}' available in stock.", "warning")
                    else:
                        if existing:
                            existing["qty"] = current_qty + 1
                            existing["price"] = float(prod["price"])
                        else:
                            cart.append(
                                {
                                    "id": prod["id"],
                                    "name": prod["name"],
                                    "price": float(prod["price"]),
                                    "qty": 1,
                                }
                            )
                        session["cart"] = cart
                        flash(f"Added '{prod['name']}' to cart.", "success")

        elif action == "update_qty":
            product_id = request.form.get("product_id")
            delta_raw = request.form.get("delta")
            exact_qty_raw = request.form.get("qty")
            item_idx = next((i for i, c in enumerate(cart) if str(c["id"]) == str(product_id)), -1)

            if item_idx == -1:
                flash("Item not found in cart.", "warning")
            else:
                current_item = cart[item_idx]
                prod = find_product_by_id(products, product_id)
                stock_limit = int(prod.get("stock", current_item["qty"])) if prod else int(current_item["qty"])

                if delta_raw is not None and delta_raw != "":
                    try:
                        new_qty = int(current_item["qty"]) + int(delta_raw)
                    except ValueError:
                        new_qty = int(current_item["qty"])
                elif exact_qty_raw is not None and exact_qty_raw != "":
                    try:
                        new_qty = int(exact_qty_raw)
                    except ValueError:
                        flash("Quantity must be a valid number.", "danger")
                        new_qty = int(current_item["qty"])
                else:
                    new_qty = int(current_item["qty"])

                if new_qty <= 0:
                    removed = cart.pop(item_idx)
                    session["cart"] = cart
                    flash(f"Removed '{removed['name']}' from cart.", "info")
                elif new_qty > stock_limit:
                    flash(f"Cannot exceed available stock ({stock_limit}) for '{current_item['name']}'.", "warning")
                else:
                    current_item["qty"] = new_qty
                    session["cart"] = cart
                    flash(f"Updated '{current_item['name']}' quantity to {new_qty}.", "success")

        elif action == "remove_item":
            product_id = request.form.get("product_id")
            new_cart = [c for c in cart if str(c["id"]) != str(product_id)]
            if len(new_cart) < len(cart):
                session["cart"] = new_cart
                flash("Item removed from cart.", "info")

        elif action == "clear_cart":
            session["cart"] = []
            session.pop("promo_code", None)
            session.pop("cash_received", None)
            flash("Cart cleared.", "info")

        elif action == "checkout":
            if not cart:
                flash("Cart is empty. Add items before checkout.", "warning")
            else:
                stock_error = None
                for item in cart:
                    prod = find_product_by_id(products, item["id"])
                    req_qty = int(item.get("qty", 0))
                    if not prod:
                        stock_error = f"Product '{item.get('name', 'Item')}' is no longer available."
                        break
                    avail_qty = int(prod.get("stock", 0))
                    if req_qty > avail_qty:
                        stock_error = f"Not enough stock for '{prod['name']}' (requested {req_qty}, available {avail_qty})."
                        break

                if stock_error:
                    flash(stock_error, "danger")
                else:
                    for item in cart:
                        p_idx = find_product_index(products, item["id"])
                        if p_idx != -1:
                            products[p_idx]["stock"] = int(products[p_idx].get("stock", 0)) - int(item["qty"])
                    save_products(products)

                    _, _, total_due, valid_code = calculate_cart_totals(cart, applied_code)
                    payment_method = request.form.get("payment_method", "Cash").strip() or "Cash"
                    if payment_method not in ("Cash", "Card"):
                        payment_method = "Cash"

                    first_prod = find_product_by_id(products, cart[0]["id"])
                    main_category = (first_prod.get("category") if first_prod else None) or "General"

                    sales_records = load_sales()
                    next_order_id = max([int(r.get("id", 100)) for r in sales_records] + [100]) + 1
                    new_sale = {
                        "id": next_order_id,
                        "date": datetime.now().strftime("%Y-%m-%d"),
                        "total": round(float(total_due), 2),
                        "payment_method": payment_method,
                        "category": main_category,
                    }
                    sales_records.append(new_sale)
                    save_sales(sales_records)

                    session["last_receipt"] = build_receipt_data(
                        cart,
                        applied_code=valid_code,
                        cashier_name=session.get("name", "Cashier Desk 1"),
                        cash_received_raw=cash_received_raw,
                    )
                    session["cart"] = []
                    session.pop("promo_code", None)
                    session.pop("cash_received", None)
                    flash(f"Checkout completed! Order #{next_order_id} ({total_due:.2f} - {payment_method}).", "success")

        elif action == "hold_cart":
            if not cart:
                flash("Cannot hold an empty cart.", "warning")
            else:
                label = request.form.get("hold_label", "").strip()
                if not label:
                    label = f"Held Cart #{len(held_carts) + 1}"
                next_hold_id = max([int(h.get("id", 0)) for h in held_carts] + [0]) + 1
                held_carts.append(build_held_cart_entry(next_hold_id, label, cart, applied_code))
                session["held_carts"] = held_carts
                session["cart"] = []
                session.pop("promo_code", None)
                session.pop("cash_received", None)
                flash(f"Cart '{label}' placed on hold.", "success")

        elif action == "resume_cart":
            hold_id = request.form.get("hold_id")
            found_idx = next((i for i, h in enumerate(held_carts) if str(h.get("id")) == str(hold_id)), -1)
            if found_idx == -1:
                flash("Held cart not found.", "danger")
            else:
                if cart:
                    auto_id = max([int(h.get("id", 0)) for h in held_carts] + [0]) + 1
                    held_carts.append(
                        build_held_cart_entry(
                            auto_id,
                            f"Auto-Held #{len(held_carts) + 1}",
                            cart,
                            applied_code,
                        )
                    )
                    found_idx = next((i for i, h in enumerate(held_carts) if str(h.get("id")) == str(hold_id)), -1)

                resumed = held_carts.pop(found_idx)
                session["held_carts"] = held_carts
                session["cart"] = [dict(item) for item in resumed.get("items", [])]
                if resumed.get("promo_code"):
                    session["promo_code"] = resumed["promo_code"]
                else:
                    session.pop("promo_code", None)
                session.pop("cash_received", None)
                flash(f"Resumed '{resumed['label']}'.", "success")

        elif action == "delete_held_cart":
            hold_id = request.form.get("hold_id")
            updated_held = [h for h in held_carts if str(h.get("id")) != str(hold_id)]
            if len(updated_held) < len(held_carts):
                session["held_carts"] = updated_held
                flash("Held cart removed.", "info")

        elif action == "calculate_change":
            cash_input = request.form.get("cash_received", "").strip()
            session["cash_received"] = cash_input
            cash_received_raw = cash_input

        else:
            code = request.form.get("promo_code", "").strip().upper()
            if not code:
                session.pop("promo_code", None)
                applied_code = None
                flash("Promo code cleared.", "info")
            elif code not in PROMO_CODES:
                flash("Invalid promo code.", "danger")
            else:
                subtotal_check, _, _, _ = calculate_cart_totals(cart, None)
                rule = PROMO_CODES[code]
                if subtotal_check < rule["min_total"]:
                    flash(
                        f"Code {code} requires a minimum subtotal of {rule['min_total']:.2f}.",
                        "warning",
                    )
                else:
                    session["promo_code"] = code
                    applied_code = code
                    flash(f"Promo code {code} applied!", "success")

        return redirect(url_for("pos"))

    subtotal, discount, total, valid_code = calculate_cart_totals(cart, applied_code)
    if valid_code != applied_code:
        session.pop("promo_code", None)
        applied_code = valid_code

    change_info = None
    if str(cash_received_raw).strip() != "":
        try:
            cash_val = float(str(cash_received_raw).strip())
            change_info = calculate_change(total, cash_val)
            if not change_info["valid"] and change_info["error"]:
                flash(change_info["error"], "warning")
        except ValueError:
            flash("Please enter a valid cash amount.", "danger")

    return render_template(
        "pos.html",
        products=products,
        cart=cart,
        held_carts=held_carts,
        subtotal=subtotal,
        discount=discount,
        total=total,
        applied_code=applied_code,
        promo_codes=PROMO_CODES,
        cash_received=cash_received_raw,
        change_info=change_info,
    )


@app.route("/pos/receipt")
@login_required
def receipt():
    current_cart = session.get("cart", [])
    if current_cart:
        receipt_data = build_receipt_data(
            current_cart,
            applied_code=session.get("promo_code"),
            cashier_name=session.get("name", "Cashier Desk 1"),
            cash_received_raw=session.get("cash_received", ""),
        )
    elif session.get("last_receipt"):
        receipt_data = session["last_receipt"]
    else:
        receipt_data = build_receipt_data(
            [],
            applied_code=None,
            cashier_name=session.get("name", "Cashier Desk 1"),
            cash_received_raw="",
        )
    return render_template("receipt.html", receipt=receipt_data)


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
