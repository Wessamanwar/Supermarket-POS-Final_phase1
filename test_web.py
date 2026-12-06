import unittest
from app import app, SAMPLE_CART


class TestWebPOS(unittest.TestCase):
    def setUp(self):
        app.config["TESTING"] = True
        app.config["SECRET_KEY"] = "test-secret-key"
        self.client = app.test_client()

    def login_as(self, username, password="123"):
        return self.client.post(
            "/login",
            data={"username": username, "password": password},
            follow_redirects=True,
        )

    def test_unauthenticated_redirect_to_login(self):
        res_pos = self.client.get("/pos", follow_redirects=False)
        res_dash = self.client.get("/dashboard", follow_redirects=False)
        self.assertEqual(res_pos.status_code, 302)
        self.assertIn("/login", res_pos.headers["Location"])
        self.assertEqual(res_dash.status_code, 302)
        self.assertIn("/login", res_dash.headers["Location"])

    def test_admin_can_access_dashboard_and_pos(self):
        res = self.login_as("admin")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Management Dashboard", res.data)

        pos_res = self.client.get("/pos")
        self.assertEqual(pos_res.status_code, 200)
        self.assertIn(b"Current Checkout Cart", pos_res.data)

    def test_cashier_restricted_from_dashboard(self):
        self.login_as("cashier")
        res = self.client.get("/dashboard", follow_redirects=True)
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Current Checkout Cart", res.data)
        self.assertIn(b"Access restricted", res.data)

    def test_apply_and_remove_valid_promo_code(self):
        self.login_as("cashier")
        subtotal = sum(item["price"] * item["qty"] for item in SAMPLE_CART)

        # تطبيق SAVE10 (خصم 10%)
        res = self.client.post(
            "/pos",
            data={"action": "apply_promo", "promo_code": "save10"},
            follow_redirects=True,
        )
        self.assertEqual(res.status_code, 200)
        expected_discount = round(subtotal * 0.10, 2)
        expected_total = round(subtotal - expected_discount, 2)
        self.assertIn(f"{expected_discount:.2f} EGP".encode(), res.data)
        self.assertIn(f"{expected_total:.2f} EGP".encode(), res.data)

        # إزالة كود الخصم
        remove_res = self.client.post(
            "/pos",
            data={"action": "remove_promo"},
            follow_redirects=True,
        )
        self.assertEqual(remove_res.status_code, 200)
        self.assertIn(b"Promo code removed.", remove_res.data)

    def test_invalid_promo_code_rejected(self):
        self.login_as("cashier")
        res = self.client.post(
            "/pos",
            data={"action": "apply_promo", "promo_code": "WRONG999"},
            follow_redirects=True,
        )
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Invalid promo code", res.data)


if __name__ == "__main__":
    unittest.main()