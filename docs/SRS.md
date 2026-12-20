# Software Requirements Specification (SRS)
**Project:** Supermarket Point-of-Sale (POS) Management System (Phase 1 & Phase 2)

## 1. Purpose
Provide a desktop (Tkinter) and web (Flask) Point-of-Sale and Inventory Management system with role-based access, cart management, promo codes, stock deduction on checkout, sales reporting, and JSON persistence.

## 2. User Roles
- **Admin:** Access to Dashboard, Sales Analytics, Sales Report Filters, and Inventory CRUD (add, edit, delete products, view low-stock and expiry alerts).
- **Cashier:** Access to POS Terminal (add/update/remove cart items, promo codes, hold/resume carts, calculate change, checkout, printable receipt).

## 3. Functional Requirements
- **Authentication & RBAC:** Login/logout with session-based role checks (`admin`, `cashier`).
- **Inventory Management:** Track product ID, name, price, stock, category, and expiry date; evaluate `out_of_stock`, `low_stock`, `expired`, and `expiring_soon` alerts.
- **POS & Checkout:** Support `SAMPLE_CART` initialization, cart clear, quantity controls, hold/resume carts, promo codes (`SAVE10`, `WELCOME20`, `VIP15`), stock validation, stock deduction in `products.json`, and sales logging in `sales.json`.
- **Reporting & Receipt:** Filter sales by date range and payment method (`Cash`/`Card`), compute revenue metrics, and generate a printable receipt view.
- **UI & Theme:** Responsive Bootstrap layout with dark/light mode toggle.

## 4. Non-Functional Requirements
- **Reliability & CI/CD:** Automated unit and web tests (`test_pos.py`, `test_web.py`) executed via GitHub Actions.
- **Usability:** Clear flash notifications, input validation, and browser-based POS workflow.
- **Maintainability:** Modular GitHub Flow with feature branches, pull requests, and tracked backlog issues.

## 5. Data Storage
- `products.json`: Stores product catalog and live stock quantities.
- `sales.json`: Stores completed orders, totals, dates, payment methods, and categories.
