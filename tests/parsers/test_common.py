from card_spend_tracker.parsers import common


def test_parse_date_and_amount():
    assert common._parse_date("01/02/2024") == "2024-01-02"
    assert common._parse_amount("($12.34)") == -12.34
