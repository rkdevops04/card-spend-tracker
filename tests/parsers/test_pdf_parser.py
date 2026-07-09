from card_spend_tracker.parsers.pdf_parser import (
    _extract_new_balance_total,
    parse_pdf_text_transactions,
    parse_pdf_transactions,
)


def test_parse_pdf_transactions(tmp_path):
    pdf_path = tmp_path / "statement.pdf"
    pdf_path.write_bytes(b"not a real pdf")
    transactions = parse_pdf_transactions(pdf_path, "Test Card")
    assert transactions == []


def test_parse_pdf_text_transactions_extracts_real_transactions():
    text = """Transactions
Transaction Posting Reference Account
Date Date Description Number Number Amount Total
Payments and Other Credits
05/06 06/02 AMAZON PAY INDIA PRIVATETBangalore 5950 1837 -3.87
05/17 06/03 FRAUD DISPUTE 7006 0105 -15.00
TOTAL PAYMENTS AND OTHER CREDITS FOR THIS PERIOD -$449.18
"""

    transactions = parse_pdf_text_transactions(text, "Test Card", "statement.pdf")

    assert len(transactions) == 2
    assert transactions[0]["description"].startswith("AMAZON PAY")
    assert transactions[1]["amount"] == -15.0


def test_parse_pdf_text_transactions_supports_single_date_format():
    text = """Transactions Cashback Bonus Rewards
TRANS. PREVIOUSBALANCE $22.30
DATE PAYMENTSANDCREDITS AMOUNT
05/07 AUTOMATIC STATEMENT CREDIT -$22.30
1% Cashback Bonus +$31.57
DATE PURCHASES MERCHANTCATEGORY AMOUNT
05/16 QT 741 DECATUR GA Gasoline $69.12
007410379BPWSKZ
"""

    transactions = parse_pdf_text_transactions(text, "Discover", "statement.pdf")

    assert len(transactions) == 2
    assert transactions[0]["description"] == "AUTOMATIC STATEMENT CREDIT"
    assert transactions[0]["amount"] == -22.30
    # The reference code continuation line merges in, but the unrelated "1% Cashback
    # Bonus" rewards blurb (contains "$"/"%") must not.
    assert "007410379BPWSKZ" in transactions[1]["description"]
    assert transactions[1]["amount"] == 69.12


def test_parse_pdf_text_transactions_handles_parenthesized_amounts():
    text = """Transactions
Transaction Posting Reference Account
Date Date Description Number Number Amount Total
05/06 06/02 Amazon.com 1234 5678 ($12.34)
"""

    transactions = parse_pdf_text_transactions(text, "Test Card", "statement.pdf")

    assert len(transactions) == 1
    assert transactions[0]["description"] == "Amazon.com"
    assert transactions[0]["amount"] == -12.34


def test_extract_new_balance_total():
    text = "Account Summary/Payment Information New Balance Total $9,560.43\nTotal Credit Line $11,000.00\n"
    assert _extract_new_balance_total(text) == 9560.43
    assert _extract_new_balance_total("no such field here") is None


def test_extract_new_balance_total_discover_format():
    # Discover has no space before "Balance", uses a colon, and also prints a table
    # row where the "NewBalance" label has no amount directly after it -- that row
    # must be skipped in favor of the real "NewBalance: $X" line elsewhere.
    text = (
        "PreviousBalance $3,527.32 NewBalance MinimumPayment PaymentDueDate\n"
        "$6,965.85 $140.00 07/03/2026\n"
        "NewBalance: $6,965.85\n"
    )
    assert _extract_new_balance_total(text) == 6965.85
