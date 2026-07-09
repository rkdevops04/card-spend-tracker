import json

from openpyxl import Workbook, load_workbook

from card_spend_tracker.importer import import_statement_file
from card_spend_tracker.parsers import pdf_parser
from card_spend_tracker.parsers import savings_transactions as savings_txn_parser


def _seed_dashboard_sheet(workbook, sheet_name, debt_labels, family_labels):
    ws = workbook.create_sheet(sheet_name)
    ws["A7"] = "Debt & Recurring Payments"
    ws["A8"] = "Status"
    ws["B8"] = "Payment"
    ws["C8"] = "Amount"
    row = 9
    for label in debt_labels:
        ws[f"B{row}"] = label
        row += 1
    ws[f"B{row}"] = "Total"

    ws["F7"] = "Family & Recurring Payments"
    ws["F8"] = "Status"
    ws["G8"] = "Name"
    ws["H8"] = "Amount"
    row = 9
    for label in family_labels:
        ws[f"G{row}"] = label
        row += 1
    ws[f"G{row}"] = "Total"


def test_dashboard_sheet_carries_forward_labels_and_computes_totals(isolated_paths):
    workbook = Workbook()
    del workbook["Sheet"]
    _seed_dashboard_sheet(workbook, "AUG-26", ["Rent", "Loan"], ["Mom"])
    workbook.save(isolated_paths.OUTPUT_FILE)

    isolated_paths.CONFIG_FILE.write_text(json.dumps({"cards": [], "budgets": {"CC": 1000}}), encoding="utf-8")

    statement_path = isolated_paths.ROOT / "statement.csv"
    statement_path.write_text("Date,Description,Amount\n2026-09-15,Coffee,15.00\n", encoding="utf-8")

    result = import_statement_file(statement_path, "BofA Credit", "SEP-26")
    assert result["added_transactions"] == 1

    saved = load_workbook(isolated_paths.OUTPUT_FILE)
    ws = saved["SEP-26"]

    assert ws["B9"].value == "Rent"
    assert ws["B10"].value == "Loan"
    assert ws["B11"].value == "Total"
    assert ws["C9"].value is None

    assert ws["G9"].value == "Mom"
    assert ws["G10"].value == "Total"
    assert ws["H9"].value is None

    assert ws["K9"].value == "CC"
    # CSV statements carry no "New Balance Total" -- Spent stays 0 until a PDF import sets it.
    assert ws["L9"].value == 0.0
    assert ws["M9"].value == 1000

    assert ws["P9"].value == "CC"
    assert ws["Q9"].value == "Coffee"
    assert ws["R9"].value == 15.0

    assert ws["T9"].value == "CC"
    assert str(ws["U9"].value).startswith("=SUMIF")

    assert "_transactions_log" in saved.sheetnames
    assert saved["_transactions_log"].sheet_state == "hidden"

    second_result = import_statement_file(statement_path, "BofA Credit", "SEP-26")
    assert second_result["added_transactions"] == 0
    assert second_result["duplicates_skipped"] == 1

    reloaded = load_workbook(isolated_paths.OUTPUT_FILE)
    ws_again = reloaded["SEP-26"]
    assert ws_again["Q10"].value == "Total"
    assert ws_again["R9"].value == 15.0


def test_dashboard_spent_uses_statement_new_balance_total(isolated_paths, monkeypatch):
    isolated_paths.CONFIG_FILE.write_text(json.dumps({"cards": [], "budgets": {"CC": 11000}}), encoding="utf-8")

    pdf_path = isolated_paths.ROOT / "statement.pdf"
    pdf_path.write_bytes(b"not a real pdf")

    monkeypatch.setattr(
        pdf_parser,
        "parse_pdf_transactions",
        lambda path, card_name: [{"date": "2026-09-15", "description": "Coffee", "amount": 15.0, "card_name": card_name}],
    )
    monkeypatch.setattr(pdf_parser, "parse_pdf_new_balance_total", lambda path: 9560.43)

    import_statement_file(pdf_path, "BofA Credit", "SEP-26")

    ws = load_workbook(isolated_paths.OUTPUT_FILE)["SEP-26"]
    assert ws["K9"].value == "CC"
    assert ws["L9"].value == 9560.43
    assert ws["M9"].value == 11000
    # Transaction Detail / By Account still reflect itemized purchases, unaffected by the statement balance.
    assert ws["P9"].value == "CC"
    assert ws["R9"].value == 15.0


def test_import_splits_transactions_across_month_sheets(isolated_paths, monkeypatch):
    isolated_paths.CONFIG_FILE.write_text(json.dumps({"cards": [], "budgets": {"Travel": 4200}}), encoding="utf-8")

    pdf_path = isolated_paths.ROOT / "statement.pdf"
    pdf_path.write_bytes(b"not a real pdf")

    monkeypatch.setattr(
        pdf_parser,
        "parse_pdf_transactions",
        lambda path, card_name: [
            {"date": "2026-05-06", "description": "May Purchase", "amount": 10.0, "card_name": card_name},
            {"date": "2026-06-17", "description": "June Purchase", "amount": 25.0, "card_name": card_name},
        ],
    )
    monkeypatch.setattr(pdf_parser, "parse_pdf_new_balance_total", lambda path: 3451.04)
    monkeypatch.setattr(pdf_parser, "parse_pdf_statement_closing_sheet_name", lambda path: "JUN-26")

    result = import_statement_file(pdf_path, "BofA Travel", "JUN-26")

    assert result["sheets"]["MAY-26"]["added_transactions"] == 1
    assert result["sheets"]["JUN-26"]["added_transactions"] == 1

    workbook = load_workbook(isolated_paths.OUTPUT_FILE)
    may_ws = workbook["MAY-26"]
    jun_ws = workbook["JUN-26"]

    assert may_ws["P9"].value == "Travel"
    assert may_ws["Q9"].value == "May Purchase"
    assert may_ws["R9"].value == 10.0
    # No statement balance attributed to May -- the statement closes in June.
    assert may_ws["L10"].value == 0.0

    assert jun_ws["P9"].value == "Travel"
    assert jun_ws["Q9"].value == "June Purchase"
    assert jun_ws["R9"].value == 25.0
    # New Balance Total is attributed to the closing month's sheet (June).
    assert jun_ws["L10"].value == 3451.04


def test_savings_transactions_table_renders_and_is_removed_from_spending_vs_budget(isolated_paths, monkeypatch):
    isolated_paths.CONFIG_FILE.write_text(json.dumps({"cards": [], "budgets": {}}), encoding="utf-8")

    pdf_path = isolated_paths.ROOT / "statement.pdf"
    pdf_path.write_bytes(b"not a real pdf")

    monkeypatch.setattr(pdf_parser, "parse_pdf_transactions", lambda path, card_name: [])
    monkeypatch.setattr(pdf_parser, "parse_pdf_new_balance_total", lambda path: None)
    monkeypatch.setattr(
        savings_txn_parser,
        "parse_pdf_savings_transactions",
        lambda path, card_name: [
            {"date": "2026-09-05", "description": "Zelle payment from FRIEND", "amount": 100.0, "card_name": card_name},
            {"date": "2026-09-10", "description": "Mobile Banking payment to CRD", "amount": -50.0, "card_name": card_name},
        ],
    )

    import_statement_file(pdf_path, "BofA Savings", "SEP-26")

    ws = load_workbook(isolated_paths.OUTPUT_FILE)["SEP-26"]

    # Savings no longer appears as a row in Spending vs. Budget's fixed account list.
    k_column_values = [ws[f"K{r}"].value for r in range(9, 16)]
    assert "Savings" not in k_column_values

    # Itemized Savings Transactions table -- the only Savings table now.
    assert ws["W7"].value == "Savings Transactions"
    assert ws["W9"].value == "2026-09-05"
    assert ws["X9"].value == "Zelle payment from FRIEND"
    assert ws["Y9"].value == 100.0
    assert ws["W10"].value == "2026-09-10"
    assert ws["Y10"].value == -50.0
    assert ws["X11"].value == "Total"
    assert ws["Y11"].value == "=SUM(Y9:Y10)"

    # Savings deposits/withdrawals must not leak into the card-only Transaction Detail table.
    q_column_values = [ws[f"Q{r}"].value for r in range(9, 20) if ws[f"Q{r}"].value]
    assert "Zelle payment from FRIEND" not in q_column_values
    assert "Mobile Banking payment to CRD" not in q_column_values
