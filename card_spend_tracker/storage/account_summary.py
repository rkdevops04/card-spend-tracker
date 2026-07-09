from __future__ import annotations

from typing import Dict

ACCOUNT_SUMMARY_SHEET = "_account_summary"


def _load_account_summary(workbook, sheet_name: str) -> Dict[str, float]:
    if ACCOUNT_SUMMARY_SHEET not in workbook.sheetnames:
        return {}
    summary_sheet = workbook[ACCOUNT_SUMMARY_SHEET]
    rows = list(summary_sheet.iter_rows(values_only=True))
    if not rows:
        return {}
    headers = [str(x).strip() for x in rows[0]]
    result: Dict[str, float] = {}
    for row in rows[1:]:
        if not any(cell not in (None, "") for cell in row):
            continue
        record = dict(zip(headers, row))
        if record.get("sheet_name") != sheet_name:
            continue
        account = record.get("account")
        balance = record.get("new_balance_total")
        if account is not None and balance is not None:
            result[str(account)] = float(balance)
    return result


def _set_account_summary(workbook, sheet_name: str, account: str, new_balance_total: float) -> None:
    if ACCOUNT_SUMMARY_SHEET not in workbook.sheetnames:
        summary_sheet = workbook.create_sheet(ACCOUNT_SUMMARY_SHEET)
        summary_sheet.append(["sheet_name", "account", "new_balance_total"])
        summary_sheet.sheet_state = "hidden"
    else:
        summary_sheet = workbook[ACCOUNT_SUMMARY_SHEET]

    for row in summary_sheet.iter_rows(min_row=2):
        if row[0].value == sheet_name and row[1].value == account:
            row[2].value = new_balance_total
            return
    summary_sheet.append([sheet_name, account, new_balance_total])
