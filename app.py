from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash

app = Flask(__name__)
app.secret_key = "supermarket-pos-secret-key-change-in-prod"

# كلمة السر للجميع: 123 (بدون إظهارها في واجهة تسجيل الدخول)
USERS = {
    "admin": {"password": "123", "role": "admin", "name": "Store Manager"},
    "cashier": {"password": "123", "role": "cashier", "name": "Cashier Desk 1"},
}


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


@app.route("/pos")
@login_required
def pos():
    return render_template("pos.html", name=session.get("name"), role=session.get("role"))


if __name__ == "__main__":
    app.run(debug=True)