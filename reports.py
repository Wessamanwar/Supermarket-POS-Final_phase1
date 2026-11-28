import csv
import tkinter as tk
from tkinter import ttk, messagebox


class ReportsTab:
    def _init_(self, parent, app):
        self.app = app
        self.frame = ttk.Frame(parent, padding=10)
        self._build_ui()

    def _build_ui(self):
        top = ttk.Frame(self.frame)
        top.pack(fill="x", pady=5)

        self.revenue_label = ttk.Label(top, text="Total Revenue: 0.00 EGP | Total Sales: 0", font=("Arial", 11, "bold"))
        self.revenue_label.pack(side="left", padx=5)

        ttk.Button(top, text="Export Sales to CSV", command=self.export_csv).pack(side="right", padx=5)

        cols = ("sale_id", "items_count", "payment", "total", "timestamp")
        self.tree = ttk.Treeview(self.frame, columns=cols, show="headings", height=10)
        for c in cols:
            self.tree.heading(c, text=c.replace("_", " ").capitalize())
            self.tree.column(c, width=160, anchor="center")
        self.tree.pack(fill="x", pady=5)
        self.tree.bind("<<TreeviewSelect>>", self.show_receipt)
