from __future__ import annotations

import csv
from pathlib import Path
from typing import Any, Dict, List

from . import common


def parse_csv_transactions(path: Path, card_name: str) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle)
        first_row = next(reader, None)
        if not first_row:
            return rows

        if common._looks_like_header(first_row):
            headers = [str(cell).strip() for cell in first_row]
            for row in reader:
                if not row:
                    continue
                row_map = {header: row[index] if index < len(row) else "" for index, header in enumerate(headers)}
                date_value = common._pick_value(row_map, ("Date", "date", "Transaction Date", "Posting Date", "Posted Date"))
                desc_value = common._pick_value(row_map, ("Description", "description", "Merchant", "Narration", "Details"))
                amount_value = common._pick_value(row_map, ("Amount", "amount", "Debit", "Credit", "Value"))
                if not date_value and not desc_value and not amount_value:
                    continue
                rows.append(
                    {
                        "date": common._parse_date(date_value, common._extract_default_year(path)),
                        "description": common._normalize_description(desc_value),
                        "amount": common._parse_amount(amount_value),
                        "card_name": card_name,
                    }
                )
            return rows

        row_values = first_row
        if len(row_values) >= 3:
            rows.append(
                {
                    "date": common._parse_date(row_values[0], common._extract_default_year(path)),
                    "description": common._normalize_description(row_values[1]),
                    "amount": common._parse_amount(row_values[2]),
                    "card_name": card_name,
                }
            )

        for row in reader:
            if len(row) < 3:
                continue
            rows.append(
                {
                    "date": common._parse_date(row[0], common._extract_default_year(path)),
                    "description": common._normalize_description(row[1]),
                    "amount": common._parse_amount(row[2]),
                    "card_name": card_name,
                }
            )

    return rows
