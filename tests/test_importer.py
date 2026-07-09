from openpyxl import load_workbook

from card_spend_tracker.importer import process_statements


def test_process_statements_skips_duplicates_and_updates_summary(isolated_paths):
    csv_path = isolated_paths.STATEMENTS_DIR / "example-card-statement.csv"
    csv_path.write_text(
        "Date,Description,Amount\n"
        "2024-01-02,Coffee,3.50\n"
        "2024-01-03,Groceries,20.00\n",
        encoding="utf-8",
    )

    isolated_paths.CONFIG_FILE.write_text(
        '{"cards": [{"name": "Example Card", "patterns": ["example-card"], "file_types": ["csv"]}]}'
    )

    first_run = process_statements()
    second_run = process_statements()

    assert first_run["added_transactions"] == 2
    assert second_run["added_transactions"] == 0
    assert second_run["duplicates_skipped"] == 2

    workbook = load_workbook(isolated_paths.OUTPUT_FILE)
    transactions_sheet = workbook["Transactions"]
    summary_sheet = workbook["Summary"]

    assert transactions_sheet.max_row == 3
    assert summary_sheet["A2"].value == "Example Card"
    assert summary_sheet["B2"].value == 23.5
