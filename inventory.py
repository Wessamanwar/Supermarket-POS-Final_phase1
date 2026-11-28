import tkinter as tk
from tkinter import ttk, messagebox
from models import Product


class InventoryTab:
    def __init__(self, parent, app):
        self.app = app
        self.frame = ttk.Frame(parent, padding=10)
        self._build_ui()

    def _build_ui(self):
        form = ttk.LabelFrame(self.frame, text="Add / Update Product", padding=10)
        form.pack(fill="x", pady=5)

        ttk.Label(form, text="ID:").grid(row=0, column=0, padx=5)
        self.id_var = tk.StringVar()
        ttk.Entry(form, textvariable=self.id_var, width=10).grid(row=0, column=1, padx=5)

        ttk.Label(form, text="Name:").grid(row=0, column=2, padx=5)
        self.name_var = tk.StringVar()
        ttk.Entry(form, textvariable=self.name_var, width=20).grid(row=0, column=3, padx=5)

        ttk.Label(form, text="Category:").grid(row=0, column=4, padx=5)
        self.cat_var = tk.StringVar()
        ttk.Entry(form, textvariable=self.cat_var, width=15).grid(row=0, column=5, padx=5)

        ttk.Label(form, text="Price:").grid(row=1, column=0, padx=5, pady=5)
        self.price_var = tk.StringVar()
        ttk.Entry(form, textvariable=self.price_var, width=10).grid(row=1, column=1, padx=5, pady=5)

        ttk.Label(form, text="Stock:").grid(row=1, column=2, padx=5, pady=5)
        self.stock_var = tk.StringVar()
        ttk.Entry(form, textvariable=self.stock_var, width=10).grid(row=1, column=3, padx=5, pady=5)

        ttk.Button(form, text="Save Product", command=self.add_or_update_product).grid(row=1, column=4, padx=5)
        ttk.Button(form, text="Delete Selected", command=self.delete_product).grid(row=1, column=5, padx=5)

        search_bar = ttk.Frame(self.frame)
        search_bar.pack(fill="x", pady=5)
        ttk.Label(search_bar, text="Search Product:").pack(side="left", padx=5)
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *_: self.refresh_table())
        ttk.Entry(search_bar, textvariable=self.search_var, width=30).pack(side="left", padx=5)

        self.low_stock_label = ttk.Label(search_bar, text="", foreground="red", font=("Arial", 9, "bold"))
        self.low_stock_label.pack(side="right", padx=10)

        cols = ("id", "name", "category", "price", "stock", "status")
        self.tree = ttk.Treeview(self.frame, columns=cols, show="headings", height=14)
        for c in cols:
            self.tree.heading(c, text=c.capitalize())
            self.tree.column(c, width=115, anchor="center")
        self.tree.pack(fill="both", expand=True, pady=5)
        self.refresh_table()

    def refresh_table(self):
        query = self.search_var.get().strip().lower() if hasattr(self, "search_var") else ""
        for row in self.tree.get_children():
            self.tree.delete(row)
        low_count = 0
        for p in self.app.products:
            if query and query not in p.name.lower() and query not in p.category.lower():
                continue
            status = "LOW STOCK" if p.stock <= 5 else "In Stock"
            if p.stock <= 5:
                low_count += 1
            self.tree.insert("", "end", values=(p.product_id, p.name, p.category, f"{p.price:.2f}", p.stock, status))
        if hasattr(self, "low_stock_label"):
            self.low_stock_label.config(text=f"Low Stock Alerts: {low_count}" if low_count else "")

    def add_or_update_product(self):
        try:
            pid = int(self.id_var.get())
            name = self.name_var.get().strip()
            cat = self.cat_var.get().strip() or "General"
            price = float(self.price_var.get())
            stock = int(self.stock_var.get())
            if not name:
                raise ValueError("Product name is required.")
            existing = next((p for p in self.app.products if p.product_id == pid), None)
            if existing:
                existing.name, existing.category, existing.price, existing.stock = name, cat, price, stock
            else:
                self.app.products.append(Product(pid, name, cat, price, stock))
            self.app.storage.save_products(self.app.products)
            self.app.refresh_all_tabs()
            messagebox.showinfo("Success", "Inventory updated successfully.")
        except Exception as e:
            messagebox.showerror("Input Error", str(e))

    def delete_product(self):
        selected = self.tree.selection()
        if not selected:
            return
        pid = int(self.tree.item(selected[0])["values"][0])
        self.app.products = [p for p in self.app.products if p.product_id != pid]
        self.app.storage.save_products(self.app.products)
        self.app.refresh_all_tabs()
