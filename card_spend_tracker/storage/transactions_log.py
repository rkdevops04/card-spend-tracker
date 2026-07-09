from __future__ import annotations

from typing import Any, Dict, List

TRANSACTIONS_LOG_SHEET = "_transactions_log"


def _load_sheet_transactions(workbook, sheet_name: str) -> List[Dict[str, Any]]:
    if TRANSACTIONS_LOG_SHEET not in workbook.sheetnames:
        return []
    log_sheet = workbook[TRANSACTIONS_LOG_SHEET]
    rows = list(log_sheet.iter_rows(values_only=True))
    if not rows:
        return []
    headers = [str(x).strip() for x in rows[0]]
    transactions: List[Dict[str, Any]] = []
    for row in rows[1:]:
        if not any(cell not in (None, "") for cell in row):
            continue
        record = dict(zip(headers, row))
        if record.get("sheet_name") != sheet_name:
            continue
        transactions.append(
            {
                "date": record.get("date"),
                "description": record.get("description"),
                "amount": record.get("amount"),
                "card_name": record.get("card_name"),
            }
        )
    return transactions


def _append_sheet_transactions(workbook, sheet_name: str, transactions: List[Dict[str, Any]]) -> None:
    if TRANSACTIONS_LOG_SHEET not in workbook.sheetnames:
        log_sheet = workbook.create_sheet(TRANSACTIONS_LOG_SHEET)
        log_sheet.append(["date", "description", "amount", "card_name", "sheet_name"])
        log_sheet.sheet_state = "hidden"
    else:
        log_sheet = workbook[TRANSACTIONS_LOG_SHEET]
    for transaction in transactions:
        log_sheet.append(
            [
                transaction.get("date"),
                transaction.get("description"),
                transaction.get("amount"),
                transaction.get("card_name"),
                sheet_name,
            ]
        )
