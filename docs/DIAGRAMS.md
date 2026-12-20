# System Design & Modeling (UML Diagrams)

## 1. Use Case Diagram
```mermaid
flowchart LR
    Admin([Admin])
    Cashier([Cashier])

    subgraph POS_System[Supermarket POS System]
        UC1(Login / Logout)
        UC2(Manage Inventory CRUD)
        UC3(View Stock & Expiry Alerts)
        UC4(View Sales Analytics Dashboard)
        UC5(Filter Sales Reports)
        UC6(Add / Update / Remove Cart Items)
        UC7(Apply Promo Code)
        UC8(Hold / Resume Cart)
        UC9(Checkout & Deduct Stock)
        UC10(Print Customer Receipt)
    end

    Admin --> UC1
    Admin --> UC2
    Admin --> UC3
    Admin --> UC4
    Admin --> UC5

    Cashier --> UC1
    Cashier --> UC6
    Cashier --> UC7
    Cashier --> UC8
    Cashier --> UC9
    Cashier --> UC10
```

## 2. Class Diagram
```mermaid
classDiagram
    class Product {
        +int id
        +string name
        +float price
        +int stock
        +string category
        +string expiry_date
    }

    class CartItem {
        +int id
        +string name
        +float price
        +int qty
    }

    class SaleRecord {
        +int id
        +string date
        +float total
        +string payment_method
        +string category
    }

    class User {
        +string username
        +string role
        +string name
    }

    User "1" --> "*" SaleRecord : processes
    SaleRecord "*" --> "*" CartItem : includes
    CartItem "*" --> "1" Product : references
```

## 3. Sequence Diagram (Checkout Flow)
```mermaid
sequenceDiagram
    actor Cashier
    participant WebUI as POS Web UI
    participant Flask as app.py (Flask)
    participant JSON as products.json / sales.json

    Cashier->>WebUI: Click Checkout (Cash/Card)
    WebUI->>Flask: POST /pos (action=checkout)
    Flask->>JSON: Load products & validate stock
    alt Sufficient Stock
        Flask->>JSON: Deduct stock & save products.json
        Flask->>JSON: Record sale in sales.json
        Flask->>WebUI: Save receipt in session & clear cart
        WebUI-->>Cashier: Show success message & updated cart
    else Insufficient Stock
        WebUI-->>Cashier: Show stock error alert
    end
```
