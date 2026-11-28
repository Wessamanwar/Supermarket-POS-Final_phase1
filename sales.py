import tkinter as tk
from tkinter import ttk, messagebox
from models import OrderItem, SaleRecord


class SalesTab:
    def __init__(self, parent, app):
        self.app = app
        self.cart = []
        self.frame = ttk.Frame(parent, padding=10)
        self._build_ui()

    def _build_ui(self):
        top = ttk.LabelFrame(self.frame, text="Point of Sale - Add to Cart", padding=10)
        top.pack(fill="x", pady=5)

        ttk.Label(top, text="Product:").grid(row=0, column=0, padx=5)
        self.product_combo = ttk.Combobox(top, state="readonly", width=28)
        self.product_combo.grid(row=0, column=1, padx=5)

        ttk.Label(top, text="Qty:").grid(row=0, column=2, padx=5)
        self.qty_var = tk.StringVar(value="1")
        ttk.Entry(top, textvariable=self.qty_var, width=6).grid(row=0, column=3, padx=5)

        ttk.Button(top, text="Add to Cart", command=self.add_to_cart).grid(row=0, column=4, padx=4)
        ttk.Button(top, text="Remove Selected", command=self.remove_selected_item).grid(row=0, column=5, padx=4)
        ttk.Button(top, text="Clear Cart", command=self.clear_cart).grid(row=0, column=6, padx=4)

        cols = ("name", "price", "qty", "subtotal")
        self.tree = ttk.Treeview(self.frame, columns=cols, show="headings", height=12)
        for c in cols:
            self.tree.heading(c, text=c.capitalize())
            self.tree.column(c, width=150, anchor="center")
        self.tree.pack(fill="both", expand=True, pady=8)

        bottom = ttk.LabelFrame(self.frame, text="Checkout Summary", padding=10)
        bottom.pack(fill="x", pady=5)

        ttk.Label(bottom, text="Discount (%):").grid(row=0, column=0, padx=5)
        self.discount_var = tk.StringVar(value="0")
        ttk.Entry(bottom, textvariable=self.discount_var, width=8).grid(row=0, column=1, padx=5)
        ttk.Button(bottom, text="Apply Discount", command=self.apply_discount).grid(row=0, column=2, padx=5)

        ttk.Label(bottom, text="Payment:").grid(row=0, column=3, padx=5)
        self.payment_var = tk.StringVar(value="Cash")
        ttk.Combobox(bottom, textvariable=self.payment_var, values=["Cash", "Card"], state="readonly", width=10).grid(row=0, column=4, padx=5)

        self.total_label = ttk.Label(bottom, text="Total (incl. 10% Tax): 0.00 EGP", font=("Arial", 11, "bold"))
        self.total_label.grid(row=0, column=5, padx=15)

        ttk.Button(bottom, text="Complete Checkout", command=self.checkout).grid(row=0, column=6, padx=5)
        self.refresh_products_dropdown()

    def refresh_products_dropdown(self):
        self.product_combo["values"] = [f"{p.product_id} - {p.name} ({p.price} EGP | Stock: {p.stock})" for p in self.app.products]

    def add_to_cart(self):
        try:
            if not self.product_combo.get():
                raise ValueError("Select a product first.")
            pid = int(self.product_combo.get().split(" - ")[0])
            qty = int(self.qty_var.get())
            product = next(p for p in self.app.products if p.product_id == pid)
            if qty <= 0 or qty > product.stock:
                raise ValueError("Invalid quantity or insufficient stock.")
            product.stock -= qty
            existing = next((item for item in self.cart if item.product.product_id == pid), None)
            if existing:
                existing.quantity += qty
            else:
                self.cart.append(OrderItem(product, qty))
            self.refresh_cart()
            self.refresh_products_dropdown()
        except Exception as e:
            messagebox.showerror("Cart Error", str(e))

    def remove_selected_item(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Selection Required", "Select an item in the cart to remove.")
            return
        item_name = self.tree.item(selected[0])["values"][0]
        target = next((i for i in self.cart if i.product.name == item_name), None)
        if target:
            target.product.stock += target.quantity
            self.cart.remove(target)
            self.refresh_cart()
            self.refresh_products_dropdown()

    def apply_discount(self):
        try:
            val = float(self.discount_var.get())
            if val < 0 or val > 100:
                raise ValueError("Discount must be between 0 and 100.")
            self.app.discount_percent = val
            self.refresh_cart()
        except Exception as e:
            messagebox.showerror("Discount Error", str(e))

    def clear_cart(self):
        for item in self.cart:
            item.product.stock += item.quantity
        self.cart.clear()
        self.app.discount_percent = 0.0
        self.discount_var.set("0")
        self.refresh_cart()
        self.refresh_products_dropdown()

    def calculate_total(self) -> float:
        subtotal = sum(item.sub_total for item in self.cart)
        after_discount = subtotal * (1 - self.app.discount_percent / 100.0)
        return round(after_discount * 1.10, 2)

    def refresh_cart(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        for item in self.cart:
            self.tree.insert("", "end", values=(item.product.name, f"{item.product.price:.2f}", item.quantity, f"{item.sub_total:.2f}"))
        self.total_label.config(text=f"Total (incl. 10% Tax): {self.calculate_total():.2f} EGP")

    def checkout(self):
        if not self.cart:
            messagebox.showwarning("Empty Cart", "Add items before checkout.")
            return
        total = self.calculate_total()
        record = SaleRecord(len(self.app.sales_history) + 1, list(self.cart), total, self.payment_var.get())
        self.app.sales_history.append(record)
        self.app.storage.save_products(self.app.products)
        self.cart.clear()
        self.app.discount_percent = 0.0
        self.discount_var.set("0")
        self.refresh_cart()
        self.app.refresh_all_tabs()
        messagebox.showinfo("Checkout Complete", f"Sale #{record.sale_id} recorded! Total: {total:.2f} EGP")
