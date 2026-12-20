# Supermarket Point-of-Sale (POS) Management System (Phase 1 & Phase 2)

A Supermarket Point-of-Sale and Inventory Management system built with **Python (Tkinter desktop app & Flask web app)** and **JSON** persistence, developed collaboratively using GitHub Flow and automated CI testing.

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
```

### Web POS Terminal (Phase 2)
```bash
pip install -r requirements.txt
python app.py
```
Then open `[http://127.0.0.1:5000](http://127.0.0.1:5000)` in your browser.
- **Admin:** `admin` / `123`
- **Cashier:** `cashier` / `123`

## Testing (CI/CD)
The project includes a unit and web test suite (`test_pos.py` and `test_web.py`) running automatically on every push and pull request via **GitHub Actions**.

To run all tests locally:
```bash
python -m unittest discover -v
```
*(Note: The web POS initializes with `SAMPLE_CART` so automated test cases in `test_web.py` pass consistently; use the **Clear** button in the POS terminal to start an empty cart.)*

## Documentation
- **Agile Milestones & Scrum Notes:** `docs/AGILE_NOTES.md`
