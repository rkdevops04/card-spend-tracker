from openpyxl import Workbook

from card_spend_tracker.dashboard.carry_forward import _read_carry_forward_labels


def test_read_carry_forward_labels_skips_blank_rows():
    workbook = Workbook()
    ws = workbook.active
    ws["G9"] = "Rent"
    # G10 intentionally left blank, matching a real gap row seen in JUN-26
    ws["G11"] = "Gas"
    ws["G12"] = "Total"

    assert _read_carry_forward_labels(ws, "G") == ["Rent", "Gas"]
