from __future__ import annotations

from typing import List

from .. import accounts
from . import styles


def _is_dashboard_sheet(ws) -> bool:
    return ws["A7"].value == "Debt & Recurring Payments" and ws["A8"].value == "Status"


def _find_carry_forward_sheet(workbook, sheet_name: str):
    candidates = []
    try:
        candidates.append(accounts._previous_month_sheet_name(sheet_name))
    except ValueError:
        pass
    candidates.append(accounts.REFERENCE_DASHBOARD_SHEET)

    for candidate in candidates:
        match = next((name for name in workbook.sheetnames if name.upper() == candidate.upper()), None)
        if match is None:
            continue
        ws = workbook[match]
        if _is_dashboard_sheet(ws):
            return ws
    return None


def _read_carry_forward_labels(ws, label_col: str) -> List[str]:
    labels: List[str] = []
    for row in range(9, ws.max_row + 1):
        value = ws[f"{label_col}{row}"].value
        text = str(value).strip() if value is not None else ""
        if text.upper() == "TOTAL":
            break
        if text:
            labels.append(text)
    return labels


def _write_label_table(ws, start_row: int, status_col: str, label_col: str, amount_col: str, extra_col: str, labels: List[str]) -> int | None:
    row = start_row
    for label in labels:
        styles._set_cell(ws, f"{status_col}{row}", None, fill=styles.DATA_FILL)
        styles._set_cell(ws, f"{label_col}{row}", label, fill=styles.DATA_FILL)
        styles._set_cell(ws, f"{amount_col}{row}", None, fill=styles.DATA_FILL, number_format=styles.CURRENCY_FORMAT)
        styles._set_cell(ws, f"{extra_col}{row}", None, fill=styles.DATA_FILL)
        row += 1

    if not labels:
        return None

    total_row = row
    styles._set_cell(ws, f"{status_col}{total_row}", None, bold=True, fill=styles.TOTAL_FILL)
    styles._set_cell(ws, f"{label_col}{total_row}", "Total", bold=True, fill=styles.TOTAL_FILL)
    styles._set_cell(ws, f"{amount_col}{total_row}", f"=SUM({amount_col}{start_row}:{amount_col}{total_row - 1})", bold=True, fill=styles.TOTAL_FILL, number_format=styles.CURRENCY_FORMAT)
    styles._set_cell(ws, f"{extra_col}{total_row}", f"=SUM({extra_col}{start_row}:{extra_col}{total_row - 1})", bold=True, fill=styles.TOTAL_FILL, number_format=styles.CURRENCY_FORMAT)
    return total_row
