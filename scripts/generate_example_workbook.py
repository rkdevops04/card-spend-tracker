"""Regenerate Payments.example.xlsx -- a fake-data sample of the dashboard
format, safe to commit (no real transactions or balances).

Run from the project root:
    python3 scripts/generate_example_workbook.py

Uses the real dashboard writer so the example always matches whatever the
current dashboard layout actually produces -- never hand-edit the .xlsx.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from openpyxl import Workbook

from card_spend_tracker.config import DEFAULT_CONFIG
from card_spend_tracker.dashboard.writer import _write_dashboard_sheet
from card_spend_tracker.dashboard.styles import DATA_FILL, _set_cell

OUTPUT_PATH = ROOT / "Payments.example.xlsx"

PREVIOUS_SHEET_NAME = "DEC-24"
EXAMPLE_SHEET_NAME = "JAN-25"

EXAMPLE_DEBT_LABELS = ["Mortgage", "Car Loan", "Student Loan", "Personal Loan"]
EXAMPLE_FAMILY_LABELS = ["Mom", "Dad", "Sister"]

EXAMPLE_DEBT_AMOUNTS = {"Mortgage": 1850.00, "Car Loan": 425.00, "Student Loan": 310.00, "Personal Loan": 150.00}
EXAMPLE_FAMILY_AMOUNTS = {"Mom": 200.00, "Dad": 150.00, "Sister": 100.00}

EXAMPLE_TRANSACTIONS = [
    {"date": "2025-01-03", "description": "TARGET STORE #1234", "amount": 84.32, "card_name": "BofA Credit"},
    {"date": "2025-01-07", "description": "STARBUCKS", "amount": 6.75, "card_name": "BofA Credit"},
    {"date": "2025-01-15", "description": "AMAZON.COM", "amount": 142.10, "card_name": "BofA Credit"},
    {"date": "2025-01-22", "description": "SHELL GAS STATION", "amount": 45.00, "card_name": "BofA Credit"},
    {"date": "2025-01-05", "description": "DELTA AIR LINES", "amount": 412.00, "card_name": "BofA Travel"},
    {"date": "2025-01-18", "description": "MARRIOTT HOTELS", "amount": 289.50, "card_name": "BofA Travel"},
    {"date": "2025-01-04", "description": "KROGER", "amount": 96.44, "card_name": "Discover"},
    {"date": "2025-01-12", "description": "COSTCO WHOLESALE", "amount": 210.33, "card_name": "Discover"},
    {"date": "2025-01-20", "description": "CHEVRON GAS", "amount": 38.20, "card_name": "Discover"},
    {"date": "2025-01-02", "description": "WHOLE FOODS MARKET", "amount": 128.90, "card_name": "Amex"},
    {"date": "2025-01-09", "description": "APPLE STORE", "amount": 999.00, "card_name": "Amex"},
    {"date": "2025-01-16", "description": "UBER EATS", "amount": 34.55, "card_name": "Amex"},
    {"date": "2025-01-25", "description": "NETFLIX.COM", "amount": 15.99, "card_name": "Amex"},
    {"date": "2025-01-06", "description": "APP STORE SUBSCRIPTION", "amount": 9.99, "card_name": "Apple"},
    {"date": "2025-01-19", "description": "APPLE MUSIC", "amount": 10.99, "card_name": "Apple"},
    {"date": "2025-01-08", "description": "HOME DEPOT", "amount": 156.20, "card_name": "Citi"},
    {"date": "2025-01-21", "description": "CVS PHARMACY", "amount": 42.15, "card_name": "Citi"},
]

EXAMPLE_ACCOUNT_SUMMARY = {
    "CC": 2340.50,
    "Travel": 890.25,
    "Discover": 1120.00,
    "Amex": 3450.75,
    "Apple Card": 210.40,
    "Citi Bank": 675.60,
}


def _seed_previous_month(workbook: Workbook) -> None:
    ws = workbook.create_sheet(PREVIOUS_SHEET_NAME)
    ws["A7"] = "Debt & Recurring Payments"
    ws["A8"] = "Status"
    ws["B8"] = "Payment"
    row = 9
    for label in EXAMPLE_DEBT_LABELS:
        ws[f"B{row}"] = label
        row += 1
    ws[f"B{row}"] = "Total"

    ws["F7"] = "Family & Recurring Payments"
    ws["F8"] = "Status"
    ws["G8"] = "Name"
    row = 9
    for label in EXAMPLE_FAMILY_LABELS:
        ws[f"G{row}"] = label
        row += 1
    ws[f"G{row}"] = "Total"


def _fill_example_amounts(ws) -> None:
    row = 9
    for label in EXAMPLE_DEBT_LABELS:
        _set_cell(ws, f"A{row}", "Paid", fill=DATA_FILL)
        _set_cell(ws, f"C{row}", EXAMPLE_DEBT_AMOUNTS[label], fill=DATA_FILL, number_format='"$"#,##0.00')
        row += 1

    row = 9
    for label in EXAMPLE_FAMILY_LABELS:
        _set_cell(ws, f"F{row}", "Paid", fill=DATA_FILL)
        _set_cell(ws, f"H{row}", EXAMPLE_FAMILY_AMOUNTS[label], fill=DATA_FILL, number_format='"$"#,##0.00')
        row += 1


def main() -> None:
    workbook = Workbook()
    del workbook["Sheet"]
    _seed_previous_month(workbook)

    _write_dashboard_sheet(workbook, EXAMPLE_SHEET_NAME, EXAMPLE_TRANSACTIONS, DEFAULT_CONFIG, EXAMPLE_ACCOUNT_SUMMARY)
    _fill_example_amounts(workbook[EXAMPLE_SHEET_NAME])

    workbook.save(OUTPUT_PATH)
    print(f"Wrote {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
