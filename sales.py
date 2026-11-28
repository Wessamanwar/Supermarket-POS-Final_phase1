import tkinter as tk
from tkinter import ttk, messagebox
from models import OrderItem, SaleRecord


class SalesTab:
    def _init_(self, parent, app):
        self.app = app
        self.cart = []
        self.frame = ttk.Frame(parent, padding=10)
        self._build_ui()

    def _build_ui(self):
        top = ttk.LabelFrame(self.frame, text="Point of Sale - Add to Cart", padding=10)
        top.pack(fill="x", pady=5)

        ttk.Label(top, text="Product:").grid(row=0, column=0, padx=5)
        self.product_combo = ttk.Combobox(top, state="readonly", width=30)
        self.product_combo.grid(row=0, column=1, padx=5)

        ttk.Label(top, text="Qty:").grid(row=0, column=2, padx=5)
        self.qty_var = tk.StringVar(value="1")
        ttk.Entry(top, textvariable=self.qty_var, width=8).grid(row=0, column=3, padx=5)

        ttk.Button(top, text="Add to Cart", command=self.add_to_cart).grid(row=0, column=4, padx=5)
        ttk.Button(top, text="Clear Cart", command=self.clear_cart).grid(row=0, column=5, pa
