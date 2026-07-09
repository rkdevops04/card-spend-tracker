import csv

from card_spend_tracker.parsers.csv_parser import parse_csv_transactions


def test_parse_csv_transactions(tmp_path):
    csv_path = tmp_path / "statement.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["Date", "Description", "Amount"])
        writer.writerow(["2024-01-02", "Coffee", "3.50"])
        writer.writerow(["2024-01-03", "Groceries", "-20.00"])

    transactions = parse_csv_transactions(csv_path, "Test Card")

    assert len(transactions) == 2
    assert transactions[0]["date"] == "2024-01-02"
    assert transactions[0]["description"] == "Coffee"
    assert transactions[0]["amount"] == 3.5


def test_parse_headerless_csv_transactions(tmp_path):
    csv_path = tmp_path / "statement.csv"
    csv_path.write_text("2024-01-02,Coffee,3.50\n2024-01-03,Groceries,-20.00\n", encoding="utf-8")

    transactions = parse_csv_transactions(csv_path, "Test Card")

    assert len(transactions) == 2
    assert transactions[0]["description"] == "Coffee"
    assert transactions[1]["amount"] == -20.0
