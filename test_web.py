from datetime import date
import os
import tempfile
import unittest

import app as app_module


class TestInventoryAlertsAndCrud(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.orig_products_file = app_module.PRODUCTS_FILE
        app_module.PRODUCTS_FILE = os.path.join(self.temp_dir.name, "products.json")

        app_module.app.config["TESTING"] = True
        self.client = app_module.app.test_client()

        app_module.save_products(
            [
                {
                    "id": 1,
                    "name": "Milk",
                    "price": 25.0,
                    "stock": 15,
                    "category": "Dairy",
                    "expiry_date": "2026-12-25",
                },
                {
                    "id": 2,
                    "name": "Bread",
                    "price": 10.0,
                    "stock": 3,
                    "category": "Bakery",
                    "expiry_date": "2026-12-10",
                },
            ]
        )

        self.client.post(
            "/login",
            data={"username": "admin", "password": "123"},
            follow_redirects=True,
        )

    def tearDown(self):
        app_module.PRODUCTS_FILE = self.orig_products_file
        self.temp_dir.cleanup()

    def test_evaluate_product_alerts_states(self):
        ref = date(2026, 12, 9)

        expired_prod = app_module.evaluate_product_alerts(
            {"id": 1, "name": "Yogurt", "stock": 10, "expiry_date": "2026-12-05"},
            reference_date=ref,
        )
        self.assertEqual(expired_prod["expiry_status"], "expired")
        self.assertTrue(expired_prod["has_alert"])

        soon_prod = app_module.evaluate_product_alerts(
            {"id": 2, "name": "Juice", "stock": 10, "expiry_date": "2026-12-13"},
            reference_date=ref,
        )
        self.assertEqual(soon_prod["expiry_status"], "expiring_soon")
        self.assertTrue(soon_prod["has_alert"])

        low_stock_prod = app_module.evaluate_product_alerts(
            {"id": 3, "name": "Butter", "stock": 2, "expiry_date": "2026-12-30"},
            reference_date=ref,
        )
        self.assertEqual(low_stock_prod["stock_status"], "low_stock")
        self.assertTrue(low_stock_prod["has_alert"])

        out_stock_prod = app_module.evaluate_product_alerts(
            {"id": 4, "name": "Cheese", "stock": 0, "expiry_date": "2026-12-30"},
            reference_date=ref,
        )
        self.assertEqual(out_stock_prod["stock_status"], "out_of_stock")
        self.assertTrue(out_stock_prod["has_alert"])

    def test_edit_and_delete_product_with_expiry(self):
        resp_edit = self.client.post(
            "/inventory/edit/1",
            data={
                "name": "Fresh Milk",
                "category": "Dairy",
                "price": "30.00",
                "stock": "12",
                "expiry_date": "2026-12-28",
            },
            follow_redirects=True,
        )
        self.assertEqual(resp_edit.status_code, 200)
        products = app_module.load_products()
        updated = next((p for p in products if p["id"] == 1), None)
        self.assertIsNotNone(updated)
        self.assertEqual(updated["name"], "Fresh Milk")
        self.assertEqual(updated["expiry_date"], "2026-12-28")

        resp_del = self.client.post("/inventory/delete/2", follow_redirects=True)
        self.assertEqual(resp_del.status_code, 200)
        remaining_ids = [p["id"] for p in app_module.load_products()]
        self.assertNotIn(2, remaining_ids)

    def test_cart_quantity_controls_and_change_calculator(self):
        self.client.get("/pos")
        resp_inc = self.client.post(
            "/pos",
            data={"action": "update_qty", "product_id": "1", "delta": "1"},
            follow_redirects=True,
        )
        self.assertEqual(resp_inc.status_code, 200)
        with self.client.session_transaction() as sess:
            milk_item = next((i for i in sess["cart"] if i["id"] == 1), None)
            self.assertIsNotNone(milk_item)
            self.assertEqual(milk_item["qty"], 3)

        change_ok = app_module.calculate_change(100.0, 150.0)
        self.assertTrue(change_ok["valid"])
        self.assertEqual(change_ok["change"], 50.0)

        change_low = app_module.calculate_change(100.0, 80.0)
        self.assertFalse(change_low["valid"])

    def test_hold_and_resume_customer_carts(self):
        self.client.get("/pos")
        resp_hold = self.client.post(
            "/pos",
            data={"action": "hold_cart", "hold_label": "Customer A"},
            follow_redirects=True,
        )
        self.assertEqual(resp_hold.status_code, 200)
        with self.client.session_transaction() as sess:
            self.assertEqual(sess["cart"], [])
            self.assertEqual(len(sess["held_carts"]), 1)
            hold_id = sess["held_carts"][0]["id"]

        resp_resume = self.client.post(
            "/pos",
            data={"action": "resume_cart", "hold_id": str(hold_id)},
            follow_redirects=True,
        )
        self.assertEqual(resp_resume.status_code, 200)
        with self.client.session_transaction() as sess:
            self.assertGreater(len(sess["cart"]), 0)
            self.assertEqual(len(sess["held_carts"]), 0)

    def test_admin_sales_analytics_dashboard(self):
        metrics = app_module.compute_sales_analytics(
            [
                {"id": 1, "total": 100.0, "payment_method": "Cash", "category": "Dairy"},
                {"id": 2, "total": 200.0, "payment_method": "Card", "category": "Bakery"},
            ],
            app_module.load_products(),
        )
        self.assertEqual(metrics["total_revenue"], 300.0)
        self.assertEqual(metrics["total_orders"], 2)
        self.assertEqual(metrics["avg_order_value"], 150.0)

        resp = self.client.get("/dashboard")
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b"Sales Analytics Dashboard", resp.data)

    def test_responsive_dark_light_mode_toggle(self):
        resp_toggle = self.client.post(
            "/theme/toggle",
            data={"next": "/dashboard"},
            follow_redirects=True,
        )
        self.assertEqual(resp_toggle.status_code, 200)
        with self.client.session_transaction() as sess:
            self.assertEqual(sess.get("theme"), "dark")
        self.assertIn(b'data-theme="dark"', resp_toggle.data)

    def test_filter_sales_reports_by_date_and_payment_method(self):
        sample = [
            {"id": 1, "date": "2026-12-01", "total": 50.0, "payment_method": "Cash", "category": "Dairy"},
            {"id": 2, "date": "2026-12-10", "total": 120.0, "payment_method": "Card", "category": "Bakery"},
            {"id": 3, "date": "2026-12-15", "total": 80.0, "payment_method": "Cash", "category": "Dairy"},
        ]
        filtered = app_module.filter_sales_records(
            sample,
            start_date="2026-12-09",
            end_date="2026-12-15",
            payment_method="Cash",
        )
        self.assertEqual(len(filtered), 1)
        self.assertEqual(filtered[0]["id"], 3)

        resp = self.client.get("/dashboard?payment_method=Card")
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b"120.00", resp.data)

    def test_printable_customer_receipt_view(self):
        receipt_obj = app_module.build_receipt_data(
            [{"id": 1, "name": "Milk", "price": 25.0, "qty": 2}],
            applied_code="SAVE10",
            cashier_name="Cashier Desk 1",
            cash_received_raw="100",
        )
        self.assertEqual(receipt_obj["subtotal"], 50.0)
        self.assertEqual(receipt_obj["discount"], 5.0)
        self.assertEqual(receipt_obj["total"], 45.0)

        self.client.get("/pos")
        resp = self.client.get("/pos/receipt")
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b"Supermarket POS Receipt", resp.data)


if __name__ == "__main__":
    unittest.main()
