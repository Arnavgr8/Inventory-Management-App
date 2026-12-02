INVENTORY MANAGEMENT APP
========================

RUN FROM SOURCE
1. Install Python 3.10 or newer.
2. Open this folder in VS Code / terminal.
3. Run: py -m pip install -r requirements.txt
4. Run: py app.py
5. The browser opens at http://127.0.0.1:5000/

BUILD PORTABLE WINDOWS APP
1. On a Windows 10/11 64-bit PC with Python installed, run build_windows.bat.
2. Distribute the COMPLETE dist\Inventory folder, not only Inventory.exe.
3. The recipient does not need Python, Flask, SQL or VS Code.
4. Double-click Inventory.exe to run.
5. Keep the data folder beside Inventory.exe. Move the entire folder to move
   the application and all its records to another Windows PC.

MAIN NAVIGATION (exactly four)
- Stock
- Sell: Create Entry / Total Sales / Pending Payments
- Purchase: Create Entry / Total Purchases / Pending Payments
- Items: Add New Item / Item List

INVENTORY AND GST
- Stock cannot be manually edited; it is derived from purchases minus sales.
- Sell product dropdown includes only products with positive available stock.
- Purchase dropdown includes all products in the Items master list.
- New products can be added from Items or directly inside Purchase.
- GST is selected on each purchase line (0%, 5%, 12%, 18%). The latest
  purchase's GST becomes the product's current GST for subsequent sales.
- Historical purchase/sale lines retain the GST rate used on that invoice.
- Stock valuation uses weighted-average purchase rate before GST.
- Selling rate is entered manually for each sale line; GST is inherited.

PAYMENT TRACKING
- Both Sell and Purchase invoices require Cash, UPI or Credit payment mode.
- Cash and UPI invoices are recorded as immediately received (sales) or spent
  (purchases). Credit invoices are automatically marked Pending.
- Pending Payments is available under both Sell and Purchase.
- Pending Payments contains Credit invoices only. Cash and UPI invoices, already
  settled at invoice creation, do not appear in this section. Completed Credit
  settlements remain in its history.
- Pending records show invoice, customer/vendor, amount, pending date, status,
  completion date, settlement method (Cash/UPI) and completion remark. Filters
  and sorting are provided.
- Mark as Complete settles the FULL amount only; partial settlement is not
  supported. The optional remark can contain a UPI transaction ID / UTR or
  other payment details.
- Completion date/time and remark are retained in the payment history.
- Completing a payment does not create another invoice or change stock.
- Total Sales / Total Purchases show gross invoice totals, credit invoice totals,
  immediate Cash/UPI totals, and credit settled during the selected completion
  date range. Pending payments remain visible in payment history as completed.

LOGS AND PRINTING
- Sales and purchase logs are all-time and include date, invoice, product,
  customer/vendor and sorting filters. Summary amounts recalculate from the
  invoices matching the filters.
- Print Stock, Items list, Total Sales, Total Purchases and Pending Payments
  using the browser print dialog. Print uses the currently filtered/sorted view.
- Duplicate invoice numbers are rejected within each register.
- A product may appear once per invoice; combine quantities on the same line.

CSV DATA
Created in data\: products.csv, purchases.csv, purchase_lines.csv, sales.csv,
sale_lines.csv and payments.csv. Files start empty with headers only. No seed
script or sample records are included. CSV files can be opened in spreadsheet
software, so back up the complete data folder regularly.

LIMITATIONS / IMPORTANT
- CSV files are plain text and unencrypted in this version.
- Email alerts are postponed for a later phase.
- Designed for one local PC / one app instance at a time. Do not run multiple
  app instances against the same data directory.
- This application is an inventory/payment tracker, not certified accounting
  or tax-compliance software. Verify GST/accounting treatment with an accountant.


EXCHANGE WORKFLOW
- Open Sell > Exchange.
- Load the original sales invoice. Returned items are limited to remaining quantities from that invoice.
- Add one or more returned products and one or more replacement products.
- Replacement quantities are validated against available stock (including products returned in the same exchange).
- Enter the extra amount manually; product reference values do not calculate it.
- Cash and UPI extra payments are recorded as completed; Credit appears under Exchange Pending Payments.
- Stock quantity changes immediately: returns add stock and replacement items deduct stock.
- Use Exchange Register to filter, sort and print exchange history.

NAVIGATION UPDATE
The main navigation contains five separate sections: Stock, Sell, Purchase, Exchange, and Items. Exchange is a standalone section, not a subtab within Sell. Its Create Exchange, Exchange Register, and Pending Payments pages are kept together under Exchange. Exchange records and credit-payment records remain separate from sales and purchase registers.
