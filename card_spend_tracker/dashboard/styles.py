from __future__ import annotations

from typing import Any

from openpyxl.styles import Font, PatternFill

TITLE_FILL = PatternFill("solid", fgColor="FF1F3864")
HEADER_FILL = PatternFill("solid", fgColor="FF1F3864")
SUMMARY_FILL = PatternFill("solid", fgColor="FFD9E2F3")
DATA_FILL = PatternFill("solid", fgColor="FFE2EFDA")
TOTAL_FILL = PatternFill("solid", fgColor="FFD9E2F3")
CURRENCY_FORMAT = '"$"#,##0_);[Red]\\("$"#,##0\\)'


def _set_cell(
    ws,
    coord: str,
    value: Any,
    *,
    bold: bool = False,
    size: float = 10,
    color: str | None = None,
    fill: PatternFill | None = None,
    number_format: str | None = None,
) -> None:
    cell = ws[coord]
    cell.value = value
    cell.font = Font(bold=bold, size=size, color=color)
    if fill is not None:
        cell.fill = fill
    if number_format is not None:
        cell.number_format = number_format
