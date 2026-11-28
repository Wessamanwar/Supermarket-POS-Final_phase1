import tkinter as tk
from tkinter import ttk, messagebox
from models import Product


class InventoryTab:
    def _init_(self, parent, app):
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

        ttk.Label(form, text="Price:").g
