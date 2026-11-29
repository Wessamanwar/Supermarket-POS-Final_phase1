import csv
import tkinter as tk
from tkinter import ttk, messagebox


class ReportsTab:
    def __init__(self, parent, app):
        self.app = app
        self.frame = ttk.Frame(parent, padding=10)
        self._build_ui()

    def _build_ui(self):
        top = ttk.Frame(self.frame)
        top.pack(fill="x", pady=5)

        self.revenue_label = ttk.Label(
            top,
            text="Total Revenue: 0.00 EGP | Cash: 0.00 EGP | Card: 0.00 EGP | Sales: 0",
            font=("Arial", 10, "bold"),
        )
        self.revenue_label.pack(side="left", padx=5)

        ttk.Button(top, text="Export Sales to CSV", command=self.export_csv).pack(side="right", padx=5)

        cols = ("sale_id", "items_count", "payment", "total", "timestamp")
        self.tree = ttk.Treeview(self.frame, columns=cols, show="headings", height=10)
        for c in cols:
            self.tree.heading(c, text=c.replace("_", " ").capitalize())
            self.tree.column(c, width=160, anchor="center")
        self.tree.pack(fill="x", pady=5)
        self.tree.bind("<<TreeviewSelect>>", self.show_receipt)

        self.receipt_text = tk.Text(self.frame, height=10, font=("Courier", 10))
        self.receipt_text.pack(fill="both", expand=True, pady=5)

    def refresh_reports(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        total_rev = sum(s.total for s in self.app.sales_history)
        cash_rev = sum(s.total for s in self.app.sales_history if s.payment_method == "Cash")
        card_rev = sum(s.total for s in self.app.sales_history if s.payment_method == "Card")
        self.revenue_label.config(
            text=f"Total Revenue: {total_rev:.2f} EGP | Cash: {cash_rev:.2f} EGP | Card: {card_rev:.2f} EGP | Sales: {len(self.app.sales_history)}"
        )
        for s in self.app.sales_history:
            self.tree.insert("", "end", values=(s.sale_id, len(s.items), s.payment_method, f"{s.total:.2f}", s.timestamp))

    def show_receipt(self, _event=None):
        selected = self.tree.selection()
        if not selected:
            return
        sid = int(self.tree.item(selected[0])["values"][0])
        sale = next(s for s in self.app.sales_history if s.sale_id == sid)
        lines = [
            "=========================================",
            f"       SUPERMARKET POS RECEIPT #{sale.sale_id}",
            f"       Date: {sale.timestamp}",
            "=========================================",
        ]
        for item in sale.items:
            lines.append(f"{item.product.name:<22} x{item.quantity:<3} {item.sub_total:>8.2f} EGP")
        lines.append("-----------------------------------------")
        lines.append(f"Payment Method: {sale.payment_method}")
        lines.append(f"TOTAL PAID (incl. Tax):   {sale.total:>8.2f} EGP")
        lines.append("=========================================")
        self.receipt_text.delete("1.0", tk.END)
        self.receipt_text.insert(tk.END, "\n".join(lines))

    def export_csv(self):
        if not self.app.sales_history:
            messagebox.showinfo("No Data", "No sales available to export.")
            return
        with open("sales_report.csv", "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["Sale ID", "Items Count", "Payment Method", "Total EGP", "Timestamp"])
            for s in self.app.sales_history:
                writer.writerow([s.sale_id, len(s.items), s.payment_method, s.total, s.timestamp])
        messagebox.showinfo("Exported", "Sales exported to sales_report.csv successfully.")
