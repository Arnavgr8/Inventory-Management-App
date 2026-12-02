# Inventory Management System

A lightweight, offline-first inventory management application built with **Python, Flask, and CSV storage**. Designed to simplify stock tracking, sales, purchases, exchanges, and payment management through a clean, table-based interface.

## Features

### 1. Stock Management
- Real-time stock tracking based on recorded transactions.
- Weighted average purchase rate for stock valuation.
- GST-inclusive and GST-exclusive stock valuation.
- Low-stock alerts based on configurable minimum thresholds.
- Search, filtering, and sorting.
- Filtered stock valuation summaries.
- Print-friendly stock reports.

### 2. Sales Management
- Create sales invoices containing multiple products.
- Customer details, invoice number, date, and remarks.
- Manually configurable selling rates.
- Cash, UPI, and Credit payment modes.
- Automatic stock deduction.
- GST inherited from the product master.
- Sales register with search, filters, sorting, and printing.

### 3. Purchase Management
- Create purchase invoices with multiple products.
- Vendor details, invoice number, date, and remarks.
- Purchase rates and GST selection per product.
- GST options: 0%, 5%, 12%, and 18%.
- Automatic stock updates.
- Weighted average purchase rate calculation.
- Purchase register with search, filters, sorting, and printing.

### 4. Exchange Management
- Dedicated Exchange section, separate from Sales and Purchases.
- Link exchanges to original sales invoices.
- Support for multiple returned and replacement products.
- Validate returned quantities against the original invoice.
- Automatically update stock for returned and replacement products.
- Manually enter the additional amount received.
- Supports ₹0 exchanges.
- Cash, UPI, and Credit payment options.
- Separate Exchange Register and Exchange Pending Payments.

### 5. Payment Management
- Separate pending payment tracking for Sales, Purchases, and Exchanges.
- Only Credit transactions appear in pending payments.
- Mark pending payments as fully completed.
- Cash or UPI settlement methods.
- Optional transaction references and remarks.
- Settlement dates and payment history.
- Updated received and spent summaries.

### 6. Item Management
- Centralised product master.
- Add new products and manage the item list.
- Configure GST and minimum stock thresholds.
- Search and sort products.
- Product selection integrated with Sales and Purchases.

## Technology Stack

| Component | Technology |
|---|---|
| Language | Python |
| Backend | Flask |
| Frontend | HTML, CSS, JavaScript |
| Data Storage | CSV |
| Desktop Packaging | PyInstaller |
| Build Automation | GitHub Actions |

## Project Structure

```text
Inventory-Management-App/
│
├── app.py
├── requirements.txt
├── build_windows.bat
│
├── templates/
│   ├── base.html
│   ├── stock.html
│   ├── sell.html
│   ├── purchase.html
│   ├── exchange.html
│   ├── exchange_logs.html
│   ├── logs.html
│   ├── payments.html
│   └── items.html
│
├── static/
│   ├── css/
│   │   └── style.css
│   └── js/
│       └── app.js
│
├── data/
│   ├── products.csv
│   ├── sales.csv
│   ├── sale_lines.csv
│   ├── purchases.csv
│   ├── purchase_lines.csv
│   ├── payments.csv
│   ├── exchanges.csv
│   └── exchange_lines.csv
│
├── tests/
│   └── test_app.py
│
└── .github/
    └── workflows/
        └── build-windows.yml
```

## Running Locally

### Prerequisites
- Python 3.10 or newer
- pip

### Installation

Clone the repository:

```bash
git clone https://github.com/Arnavgr8/Inventory-Management-App.git
cd Inventory-Management-App
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Run the application:

```bash
python app.py
```

Open the local application in your browser at:

```text
http://127.0.0.1:5000
```

## Building for Windows

The project supports standalone Windows builds using PyInstaller and GitHub Actions.

### Automated Build

1. Place `Inventory_Management_App_Complete.zip` in the repository root.
2. Ensure `.github/workflows/build-windows.yml` is present.
3. Push the changes to the `main` branch.
4. Open the **Actions** tab on GitHub.
5. Select **Build Windows Inventory App**.
6. Wait for the workflow to complete.
7. Download the `Inventory-Windows-x64` artifact.

The downloaded archive contains the portable Windows application folder.

### Portable Application

The Windows build uses PyInstaller's `--onedir` mode.

Keep the following components together:

```text
Inventory/
├── Inventory.exe
├── _internal/
└── data/
```

Run `Inventory.exe` from inside the `Inventory` folder. Do not separate the executable from `_internal`.

## Data Storage and Backup

- Application records are stored locally in CSV files.
- The application is designed for offline use.
- Transaction records drive stock calculations.
- Back up the `data` folder regularly.
- When updating the application, preserve your existing CSV files.
- Keep the `data` directory alongside the executable, not inside `_internal`.

**Important:** Always create a backup before replacing application files or updating an existing installation.

## Design Principles

- Separate workflows for Stock, Sales, Purchases, Exchanges, and Items.
- Table-based interface for easy record inspection.
- Transaction-driven stock updates.
- Weighted average purchase valuation.
- Explicit payment settlement tracking.
- Local-first data storage.

## License

This project is currently maintained as a personal software project. All rights reserved unless otherwise specified.

---

**Developed by Arnav Malhotra**

[GitHub Repository](https://github.com/Arnavgr8/Inventory-Management-App)
