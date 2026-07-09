from __future__ import annotations

import re
from typing import Any, Dict, List, Tuple

MONTH_ORDER = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]

ACCOUNT_LABELS = {
    "BofA Credit": "CC",
    "BofA Travel": "Travel",
    "Discover": "Discover",
    "Amex": "Amex",
    "Apple": "Apple Card",
    "Citi": "Citi Bank",
    "BofA Savings": "Savings",
}

ACCOUNT_ORDER = ["CC", "Travel", "Discover", "Amex", "Apple Card", "Citi Bank", "Savings"]

REFERENCE_DASHBOARD_SHEET = "JUN-26"


def _account_label(card_name: str) -> str:
    return ACCOUNT_LABELS.get(card_name, card_name)


def _is_month_sheet_name(sheet_name: str) -> bool:
    return bool(re.fullmatch(r"[A-Z]{3}-\d{2}", sheet_name))


def _previous_month_sheet_name(sheet_name: str) -> str:
    match = re.fullmatch(r"([A-Z]{3})-(\d{2})", sheet_name.upper())
    if not match:
        raise ValueError(f"Sheet name must be in MON-YY format, got {sheet_name!r}.")
    month_token, year_token = match.group(1), match.group(2)
    month_index = MONTH_ORDER.index(month_token)
    year = int(year_token)
    if month_index == 0:
        month_index = len(MONTH_ORDER) - 1
        year -= 1
    else:
        month_index -= 1
    return f"{MONTH_ORDER[month_index]}-{year % 100:02d}"


def _sheet_name_for_date(date_str: str) -> str | None:
    match = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", str(date_str).strip())
    if not match:
        return None
    year, month = int(match.group(1)), int(match.group(2))
    if not (1 <= month <= 12):
        return None
    return f"{MONTH_ORDER[month - 1]}-{year % 100:02d}"


def _sheet_sort_key(sheet_name: str) -> Tuple[int, int]:
    match = re.fullmatch(r"([A-Z]{3})-(\d{2})", sheet_name.upper())
    if not match:
        return (0, 0)
    month_token, year_token = match.groups()
    month_index = MONTH_ORDER.index(month_token) if month_token in MONTH_ORDER else 0
    return (int(year_token), month_index)


def _group_transactions_by_sheet(
    transactions: List[Dict[str, Any]], fallback_sheet_name: str
) -> Dict[str, List[Dict[str, Any]]]:
    groups: Dict[str, List[Dict[str, Any]]] = {}
    for transaction in transactions:
        sheet = _sheet_name_for_date(transaction.get("date")) or fallback_sheet_name
        groups.setdefault(sheet, []).append(transaction)
    groups.setdefault(fallback_sheet_name, [])
    return groups
