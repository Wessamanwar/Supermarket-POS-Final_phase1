import tkinter as tk
from tkinter import ttk
from models import DataStorage
from inventory import InventoryTab
from sales import SalesTab
from reports import ReportsTab


class SupermarketPOSApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Supermarket POS System - Phase 1")
        self.root.geometry("980x650")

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

        self.notebook.add(self.sales_tab.frame, text="Cashier & Cart")
        self.notebook.add(self.inventory_tab.frame, text="Inventory Management")
        self.notebook.add(self.reports_tab.frame, text="Sales Reports & Receipts")

        self.status_bar = ttk.Label(
            root,
            text=f"Status: Ready | Products Loaded: {len(self.products)} | Tax Rate: 10%",
            relief="sunken",
            anchor="w",
            padding=(10, 4),
        )
        self.status_bar.pack(fill="x", side="bottom")

    def refresh_all_tabs(self):
        self.inventory_tab.refresh_table()
        self.sales_tab.refresh_products_dropdown()
        self.reports_tab.refresh_reports()
        self.status_bar.config(
            text=f"Status: Synced | Products: {len(self.products)} | Completed Sales: {len(self.sales_history)}"
        )


if __name__ == "__main__":
    root = tk.Tk()
    app = SupermarketPOSApp(root)
    root.mainloop()