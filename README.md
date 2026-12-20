# Supermarket Point-of-Sale (POS) Management System (Phase 1 & Phase 2)

A Supermarket Point-of-Sale and Inventory Management system built with **Python (Tkinter desktop app & Flask web app)** and **JSON** persistence, developed collaboratively using GitHub Flow and automated CI testing.

## Live Deployment (Mandatory Live Demo)
The Flask web application is deployed and running live on **PythonAnywhere**:
- **Live URL:** https://WessamAnwar219.pythonanywhere.com
- **POS Terminal (Cashier):** https://WessamAnwar219.pythonanywhere.com/pos
- **Analytics Dashboard (Admin):** https://WessamAnwar219.pythonanywhere.com/dashboard
- **Demo Credentials:** Admin (`admin` / `123`) | Cashier (`cashier` / `123`)
- **Free Tier Renewal Note:** Hosted on the free plan; log in at least once a month and click **Run until 1 month from today** in the **Web** tab to keep it active (current expiry shown in dashboard: Wednesday, 20 January 2027).

## Team Members & Responsibilities
- **Wessam Anwar (`Wessamanwar`):** Project Lead, Core Data Models (`models.py`), Auth & RBAC, Promo Codes, Checkout Stock Deduction, Unit Testing (`test_pos.py`, `test_web.py`), CI/CD & Documentation.
- **Zyad El-Kholy (`Zyad1905`):** Inventory Management Module (`inventory.py`), Web Inventory CRUD, Expiry Date Tracking & Low Stock Alerts.
- **Abdelrahman Embaby (`Abdelrahman-E1`):** Shopping Cart & Checkout Logic (`sales.py`), Cart Quantity Controls, Change Calculator, Hold & Resume Carts.
- **Omar Ali (`omaraly20`):** Main Tkinter GUI Dashboard (`main.py`), Admin Sales Analytics Dashboard, Responsive UI & Dark/Light Mode.
- **Ali Negm (`a-ahmed2484`):** Sales Reports & CSV Export (`reports.py`), Date & Payment Method Filtering, Printable Customer Receipt View.

## How to Run Locally

### Desktop App (Phase 1)
```bash
python main.py
