from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List

from openpyxl import Workbook, load_workbook


def _load_existing_transactions(path: Path, sheet_name: str = "Transactions") -> List[Dict[str, Any]]:
    if not path.exists():
        return []
    workbook = load_workbook(path, read_only=True, data_only=True)
    if sheet_name not in workbook.sheetnames:
        return []
    sheet = workbook[sheet_name]
    rows = list(sheet.iter_rows(values_only=True))
    if not rows:
        return []
    headers = [str(x).strip() for x in rows[0]]
    transactions = []
    for row in rows[1:]:
        if not any(cell not in (None, "") for cell in row):
            continue
        transaction = dict(zip(headers, row))
        transactions.append(transaction)
    return transactions


def _write_workbook(transactions: List[Dict[str, Any]], output_path: Path, sheet_name: str) -> None:
    workbook = load_workbook(output_path) if output_path.exists() else Workbook()
    if sheet_name not in workbook.sheetnames:
        workbook.create_sheet(sheet_name)
    if "Transactions" not in workbook.sheetnames:
        workbook.create_sheet("Transactions")
    if "Summary" not in workbook.sheetnames:
        workbook.create_sheet("Summary")

    transactions_sheet = workbook[sheet_name]
    transactions_sheet.delete_rows(1, transactions_sheet.max_row)
    transactions_sheet.append(["date", "description", "amount", "card_name"])

    for transaction in transactions:
        transactions_sheet.append([transaction.get("date"), transaction.get("description"), transaction.get("amount"), transaction.get("card_name")])

    summary_sheet = workbook["Summary"]
    summary_sheet.delete_rows(1, summary_sheet.max_row)
    summary_sheet.append(["card_name", "total_expenses"])
    totals: Dict[str, float] = {}
    for transaction in transactions:
        card = transaction.get("card_name", "Unknown")
        totals[card] = totals.get(card, 0.0) + float(transaction.get("amount", 0.0))
    for card, total in sorted(totals.items()):
        summary_sheet.append([card, total])

    workbook.save(output_path)
