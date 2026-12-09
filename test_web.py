import os
import tempfile
import unittest

import app as app_module


class TestInventoryEditDelete(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.orig_products_file = app_module.PRODUCTS_FILE
        app_module.PRODUCTS_FILE = os.path.join(self.temp_dir.name, "products.json")

        app_module.app.config["TESTING"] = True
        self.client = app_module.app.test_client()

        app_module.save_products(
            [
                {"id": 1, "name": "Milk", "price": 25.0, "stock": 15, "category": "Dairy"},
                {"id": 2, "name": "Bread", "price": 10.0, "stock": 30, "category": "Bakery"},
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

    def test_edit_product_success(self):
        response = self.client.post(
            "/inventory/edit/1",
            data={
                "name": "Full Cream Milk",
                "category": "Dairy",
                "price": "28.50",
                "stock": "12",
            },
            follow_redirects=True,
        )
        self.assertEqual(response.status_code, 200)
        products = app_module.load_products()
        updated = next((p for p in products if p["id"] == 1), None)
        self.assertIsNotNone(updated)
        self.assertEqual(updated["name"], "Full Cream Milk")
        self.assertEqual(updated["price"], 28.50)
        self.assertEqual(updated["stock"], 12)

    def test_edit_product_invalid_data_rejected(self):
        response = self.client.post(
            "/inventory/edit/1",
            data={
                "name": "",
                "category": "Dairy",
                "price": "-5",
                "stock": "-2",
            },
            follow_redirects=True,
        )
        self.assertEqual(response.status_code, 200)
        products = app_module.load_products()
        unchanged = next((p for p in products if p["id"] == 1), None)
        self.assertIsNotNone(unchanged)
        self.assertEqual(unchanged["name"], "Milk")
        self.assertEqual(unchanged["price"], 25.0)
        self.assertEqual(unchanged["stock"], 15)

    def test_delete_product_success(self):
        response = self.client.post("/inventory/delete/2", follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        products = app_module.load_products()
        ids = [p["id"] for p in products]
        self.assertNotIn(2, ids)
        self.assertIn(1, ids)


if __name__ == "__main__":
    unittest.main()
