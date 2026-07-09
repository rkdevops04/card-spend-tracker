from card_spend_tracker.parsers.savings_transactions import parse_savings_transactions_text


def test_parse_savings_transactions_deposits_withdrawals_and_fees():
    text = """Account summary
Beginning balance on May 20, 2026 $100.00
Deposits and other additions 12.75
ATM and debit card subtractions -802.12
Other subtractions -50.00
Service fees -4.95
Ending balance on June 18, 2026 $75.00
Deposits and other additions
Date Description Amount
05/26/26 Zelle payment from SAI KAMAL RAKAM for "sim fedex"; Conf# 99cigop2l 12.75
Total deposits and other additions $12.75
Withdrawals and other subtractions
ATM and debit card subtractions
Date Description Amount
06/02/26 PMNT SENT 0602 RMTLY* MA543 SEATTLE WA -802.12
Total ATM and debit card subtractions -$802.12
continued on the next page
Take your security to the next level
Check your security meter level.
Withdrawals and other subtractions - continued
Other subtractions
Date Description Amount
06/01/26 APPLECARD GSBANK DES:PAYMENT ID:55979535 INDN:rakesh kuna CO ID:9999999999 -50.00
WEB
Total other subtractions -$50.00
Service fees
Date Transaction description Amount
05/20/26 Monthly Maintenance Fee -4.95
Total service fees -$4.95
Note your Ending Balance already reflects the subtraction of Service Fees.
"""

    transactions = parse_savings_transactions_text(text, "BofA Savings", "statement.pdf")

    assert len(transactions) == 4
    assert transactions[0]["description"].startswith("Zelle payment from SAI KAMAL RAKAM")
    assert transactions[0]["amount"] == 12.75
    assert transactions[1]["amount"] == -802.12
    # The continuation line "WEB" merges into the "Other subtractions" description.
    assert "WEB" in transactions[2]["description"]
    assert transactions[2]["amount"] == -50.00
    assert transactions[3]["description"] == "Monthly Maintenance Fee"
    assert transactions[3]["amount"] == -4.95

    # Boilerplate between the ATM-subtractions total and the next section's
    # header must not have been swept in as a continuation of that transaction.
    assert "security" not in transactions[1]["description"].lower()

    # The page-0 "Account summary" line variant (value on the same line) must
    # not have been picked up as a second deposit.
    deposit_amounts = [t["amount"] for t in transactions if t["amount"] > 0]
    assert deposit_amounts == [12.75]
