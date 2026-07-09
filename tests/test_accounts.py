from card_spend_tracker import accounts


def test_account_label_mapping():
    assert accounts._account_label("BofA Credit") == "CC"
    assert accounts._account_label("Apple") == "Apple Card"
    assert accounts._account_label("Some Other Card") == "Some Other Card"


def test_previous_month_sheet_name_wraparound():
    assert accounts._previous_month_sheet_name("SEP-26") == "AUG-26"
    assert accounts._previous_month_sheet_name("JAN-26") == "DEC-25"


def test_sheet_name_for_date():
    assert accounts._sheet_name_for_date("2026-06-17") == "JUN-26"
    assert accounts._sheet_name_for_date("2026-05-06") == "MAY-26"
    assert accounts._sheet_name_for_date("not-a-date") is None
