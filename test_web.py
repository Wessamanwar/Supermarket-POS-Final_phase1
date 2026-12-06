import pytest
from app import app, SAMPLE_CART


@pytest.fixture
def client():
    app.config["TESTING"] = True
    app.config["SECRET_KEY"] = "test-secret-key"
    with app.test_client() as client:
        yield client


def login_as(client, username, password="123"):
    return client.post(
        "/login",
        data={"username": username, "password": password},
        follow_redirects=True,
    )


def test_unauthenticated_redirect_to_login(client):
    res_pos = client.get("/pos", follow_redirects=False)
    res_dash = client.get("/dashboard", follow_redirects=False)
    assert res_pos.status_code == 302
    assert "/login" in res_pos.headers["Location"]
    assert res_dash.status_code == 302
    assert "/login" in res_dash.headers["Location"]


def test_admin_can_access_dashboard_and_pos(client):
    res = login_as(client, "admin")
    assert res.status_code == 200
    assert b"Management Dashboard" in res.data

    pos_res = client.get("/pos")
    assert pos_res.status_code == 200
    assert b"Current Checkout Cart" in pos_res.data


def test_cashier_restricted_from_dashboard(client):
    login_as(client, "cashier")
    res = client.get("/dashboard", follow_redirects=True)
    assert res.status_code == 200
    assert b"Current Checkout Cart" in res.data
    assert b"Access restricted" in res.data


def test_apply_and_remove_valid_promo_code(client):
    login_as(client, "cashier")
    subtotal = sum(item["price"] * item["qty"] for item in SAMPLE_CART)

    # تطبيق SAVE10 (خصم 10%)
    res = client.post(
        "/pos",
        data={"action": "apply_promo", "promo_code": "save10"},
        follow_redirects=True,
    )
    assert res.status_code == 200
    expected_discount = round(subtotal * 0.10, 2)
    expected_total = round(subtotal - expected_discount, 2)
    assert f"{expected_discount:.2f} EGP".encode() in res.data
    assert f"{expected_total:.2f} EGP".encode() in res.data

    # إزالة كود الخصم
    remove_res = client.post(
        "/pos",
        data={"action": "remove_promo"},
        follow_redirects=True,
    )
    assert remove_res.status_code == 200
    assert b"Promo code removed." in remove_res.data


def test_invalid_promo_code_rejected(client):
    login_as(client, "cashier")
    res = client.post(
        "/pos",
        data={"action": "apply_promo", "promo_code": "WRONG999"},
        follow_redirects=True,
    )
    assert res.status_code == 200
    assert b"Invalid promo code" in res.data