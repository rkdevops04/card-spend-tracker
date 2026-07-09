from __future__ import annotations

from typing import Any, Dict, List

from .. import accounts
from . import carry_forward, styles


def _write_dashboard_sheet(
    workbook,
    sheet_name: str,
    transactions: List[Dict[str, Any]],
    config: Dict[str, Any],
    account_summary: Dict[str, float],
) -> None:
    carry_forward_sheet = carry_forward._find_carry_forward_sheet(workbook, sheet_name)
    debt_labels = carry_forward._read_carry_forward_labels(carry_forward_sheet, "B") if carry_forward_sheet else []
    family_labels = carry_forward._read_carry_forward_labels(carry_forward_sheet, "G") if carry_forward_sheet else []

    original_index = workbook.sheetnames.index(sheet_name) if sheet_name in workbook.sheetnames else None
    if sheet_name in workbook.sheetnames:
        del workbook[sheet_name]
    ws = workbook.create_sheet(sheet_name)
    if original_index is not None:
        workbook.move_sheet(sheet_name, offset=original_index - workbook.sheetnames.index(sheet_name))

    ws.merge_cells("A1:Y1")
    styles._set_cell(ws, "A1", "Personal Finance Dashboard", bold=True, size=18, color="FFFFFFFF", fill=styles.TITLE_FILL)
    ws.merge_cells("A2:Y2")

    for coord, label in {
        "A4": "Total Payments Made",
        "F4": "Family Payments Total",
        "K4": "Total Spent",
        "M4": "Total Budget",
        "P4": "Small Transactions Total",
    }.items():
        styles._set_cell(ws, coord, label, bold=True, size=9, color="FF595959", fill=styles.SUMMARY_FILL)

    for coord, title in {
        "A7": "Debt & Recurring Payments",
        "F7": "Family & Recurring Payments",
        "K7": "Spending vs. Budget by Account",
        "P7": "Transaction Detail",
        "T7": "By Account",
        "W7": "Savings Transactions",
    }.items():
        styles._set_cell(ws, coord, title, bold=True, size=13)

    for coord, label in {
        "A8": "Status", "B8": "Payment", "C8": "Amount", "D8": "india rs",
        "F8": "Status", "G8": "Name", "H8": "Amount", "I8": "india rs",
        "K8": "Account", "L8": "Spent", "M8": "Budget", "N8": "Remaining",
        "P8": "Account", "Q8": "Merchant", "R8": "Amount",
        "T8": "Account", "U8": "Total",
        "W8": "Date", "X8": "Description", "Y8": "Amount",
    }.items():
        styles._set_cell(ws, coord, label, bold=True, size=11, color="FFFFFFFF", fill=styles.HEADER_FILL)

    debt_total_row = carry_forward._write_label_table(ws, 9, "A", "B", "C", "D", debt_labels)
    family_total_row = carry_forward._write_label_table(ws, 9, "F", "G", "H", "I", family_labels)

    budgets = config.get("budgets", {})
    purchase_totals_by_account: Dict[str, float] = {label: 0.0 for label in accounts.ACCOUNT_ORDER}
    purchase_transactions = [
        t
        for t in transactions
        if float(t.get("amount", 0.0) or 0.0) > 0 and accounts._account_label(str(t.get("card_name", ""))) != "Savings"
    ]
    savings_transactions = [t for t in transactions if accounts._account_label(str(t.get("card_name", ""))) == "Savings"]
    for transaction in purchase_transactions:
        label = accounts._account_label(str(transaction.get("card_name", "")))
        purchase_totals_by_account[label] = purchase_totals_by_account.get(label, 0.0) + float(transaction.get("amount", 0.0))

    row = 9
    for label in accounts.ACCOUNT_ORDER:
        styles._set_cell(ws, f"K{row}", label, fill=styles.DATA_FILL)
        styles._set_cell(ws, f"L{row}", round(account_summary.get(label, 0.0), 2), fill=styles.DATA_FILL, number_format=styles.CURRENCY_FORMAT)
        styles._set_cell(ws, f"M{row}", budgets.get(label, 0), fill=styles.DATA_FILL, number_format=styles.CURRENCY_FORMAT)
        styles._set_cell(ws, f"N{row}", f"=M{row}-L{row}", fill=styles.DATA_FILL, number_format=styles.CURRENCY_FORMAT)
        row += 1
    spending_total_row = row
    styles._set_cell(ws, f"K{spending_total_row}", "Total", bold=True, fill=styles.TOTAL_FILL)
    styles._set_cell(ws, f"L{spending_total_row}", f"=SUM(L9:L{spending_total_row - 1})", bold=True, fill=styles.TOTAL_FILL, number_format=styles.CURRENCY_FORMAT)
    styles._set_cell(ws, f"M{spending_total_row}", f"=SUM(M9:M{spending_total_row - 1})", bold=True, fill=styles.TOTAL_FILL, number_format=styles.CURRENCY_FORMAT)
    styles._set_cell(ws, f"N{spending_total_row}", f"=SUM(N9:N{spending_total_row - 1})", bold=True, fill=styles.TOTAL_FILL, number_format=styles.CURRENCY_FORMAT)

    row = 9
    for transaction in purchase_transactions:
        label = accounts._account_label(str(transaction.get("card_name", "")))
        styles._set_cell(ws, f"P{row}", label, fill=styles.DATA_FILL)
        styles._set_cell(ws, f"Q{row}", transaction.get("description", ""), fill=styles.DATA_FILL)
        styles._set_cell(ws, f"R{row}", round(float(transaction.get("amount", 0.0)), 2), fill=styles.DATA_FILL, number_format=styles.CURRENCY_FORMAT)
        row += 1
    detail_total_row = row
    styles._set_cell(ws, f"Q{detail_total_row}", "Total", bold=True, fill=styles.TOTAL_FILL)
    styles._set_cell(
        ws,
        f"R{detail_total_row}",
        f"=SUM(R9:R{detail_total_row - 1})" if purchase_transactions else 0,
        bold=True,
        fill=styles.TOTAL_FILL,
        number_format=styles.CURRENCY_FORMAT,
    )

    accounts_present = [label for label in accounts.ACCOUNT_ORDER if purchase_totals_by_account.get(label, 0.0) > 0]
    row = 9
    for label in accounts_present:
        styles._set_cell(ws, f"T{row}", label, fill=styles.DATA_FILL)
        styles._set_cell(
            ws,
            f"U{row}",
            f"=SUMIF($P$9:$P${detail_total_row - 1},T{row},$R$9:$R${detail_total_row - 1})",
            fill=styles.DATA_FILL,
            number_format=styles.CURRENCY_FORMAT,
        )
        row += 1
    by_account_total_row = row
    styles._set_cell(ws, f"T{by_account_total_row}", "Total", bold=True, fill=styles.TOTAL_FILL)
    styles._set_cell(
        ws,
        f"U{by_account_total_row}",
        f"=SUM(U9:U{by_account_total_row - 1})" if accounts_present else 0,
        bold=True,
        fill=styles.TOTAL_FILL,
        number_format=styles.CURRENCY_FORMAT,
    )

    row = 9
    for transaction in savings_transactions:
        styles._set_cell(ws, f"W{row}", transaction.get("date", ""), fill=styles.DATA_FILL)
        styles._set_cell(ws, f"X{row}", transaction.get("description", ""), fill=styles.DATA_FILL)
        styles._set_cell(ws, f"Y{row}", round(float(transaction.get("amount", 0.0)), 2), fill=styles.DATA_FILL, number_format=styles.CURRENCY_FORMAT)
        row += 1
    savings_txn_total_row = row
    styles._set_cell(ws, f"X{savings_txn_total_row}", "Total", bold=True, fill=styles.TOTAL_FILL)
    styles._set_cell(
        ws,
        f"Y{savings_txn_total_row}",
        f"=SUM(Y9:Y{savings_txn_total_row - 1})" if savings_transactions else 0,
        bold=True,
        fill=styles.TOTAL_FILL,
        number_format=styles.CURRENCY_FORMAT,
    )

    styles._set_cell(ws, "A5", f"=C{debt_total_row}" if debt_total_row else 0, size=9)
    styles._set_cell(ws, "F5", f"=H{family_total_row}" if family_total_row else 0, size=9)
    styles._set_cell(ws, "K5", f"=L{spending_total_row}", size=9)
    styles._set_cell(ws, "M5", f"=M{spending_total_row}", size=9)
    styles._set_cell(ws, "P5", f"=R{detail_total_row}" if purchase_transactions else 0, size=9)

    widths = {
        "A": 33, "B": 15, "C": 12, "D": 14,
        "F": 30, "G": 13, "H": 12, "I": 14,
        "K": 22, "L": 12, "M": 12, "N": 12,
        "P": 22, "Q": 22, "R": 12,
        "T": 14, "U": 12,
        "W": 12, "X": 40, "Y": 12,
    }
    for col, width in widths.items():
        ws.column_dimensions[col].width = width
