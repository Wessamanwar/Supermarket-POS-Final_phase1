import tkinter as tk
from tkinter import ttk
from models import DataStorage
from inventory import InventoryTab
from sales import SalesTab
from reports import ReportsTab


class SupermarketPOSApp:
    def _init_(self, root: tk.Tk):
        self.root = root
        self.root.title("Supermarket POS System - Phase 1")
        self.root.geometry("950x620")

        self.storage = DataStorage("pos_data.json")
        self.products = self.storage.load_products()
        self.sales_history = []
        self.discount_percent = 0.0

        header = ttk.Label(root, text="Supermarket Point-of-Sale (POS) Management System", font=("Arial", 15, "bold"))
        header.pack(pady=10)

        self.notebook = ttk.Notebook(root)
        self.notebook.pack(fill="both", expand=True, padx=10, pady=5)

        self.sales_tab = SalesTab(self.notebook, self)
        self.inventory_tab = InventoryTab(self.notebook, self)
        self.reports_tab = ReportsTab(self.notebook, self)

        self.notebook.add(self.sales_tab.frame, text
