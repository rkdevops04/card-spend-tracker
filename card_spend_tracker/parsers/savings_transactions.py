from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, List

import pdfplumber

from . import common

# Each of these starts an itemized section; a line starting with "TOTAL "
# ends whichever section is currently active. Unlike the card-statement
# engine, there's no single final total -- these 4 sections each open and
# close independently, with unrelated boilerplate/marketing text in between
# that must not be swept in as a continuation line.
SECTION_TRIGGERS = {
    "DEPOSITS AND OTHER ADDITIONS",
    "ATM AND DEBIT CARD SUBTRACTIONS",
    "OTHER SUBTRACTIONS",
    "SERVICE FEES",
}

COLUMN_HEADERS = {
    "DATE DESCRIPTION AMOUNT",
    "DATE TRANSACTION DESCRIPTION AMOUNT",
}


def parse_savings_transactions_text(text: str, card_name: str, source_file: str) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    in_section = False
    continuation_target: Dict[str, Any] | None = None

    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        upper = stripped.upper()

        if upper in SECTION_TRIGGERS:
            in_section = True
            continuation_target = None
            continue

        if upper.startswith("TOTAL "):
            in_section = False
            continuation_target = None
            continue

        if not in_section:
            continue

        if upper in COLUMN_HEADERS:
            continue

        tokens = stripped.split()
        has_date = bool(tokens) and bool(re.fullmatch(common.DATE_TOKEN_PATTERN, tokens[0]))

        if not has_date:
            if continuation_target is not None:
                extra_tokens = [token for token in tokens if not common._is_noise_token(token)]
                extra_text = common._normalize_description(" ".join(extra_tokens))
                if extra_text:
                    continuation_target["description"] = common._normalize_description(
                        f"{continuation_target['description']} {extra_text}"
                    )
            continuation_target = None
            continue

        amount_idx = None
        for index in range(len(tokens) - 1, 0, -1):
            candidate = tokens[index].replace(",", "")
            if re.fullmatch(r"-?\d+(?:\.\d{1,2})?", candidate):
                amount_idx = index
                break
        if amount_idx is None:
            continuation_target = None
            continue

        description_tokens = [token for token in tokens[1:amount_idx] if not common._is_noise_token(token)]
        description = common._normalize_description(" ".join(description_tokens))
        if not description:
            continuation_target = None
            continue

        transaction = {
            "date": common._parse_date(tokens[0], common._extract_default_year(Path(source_file))),
            "description": description,
            "amount": common._parse_amount(tokens[amount_idx]),
            "card_name": card_name,
        }
        rows.append(transaction)
        continuation_target = transaction

    return rows


def parse_pdf_savings_transactions(path: Path, card_name: str) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    try:
        with pdfplumber.open(path) as pdf:
            for page in pdf.pages:
                text = page.extract_text() or ""
                rows.extend(parse_savings_transactions_text(text, card_name, path.name))
    except Exception:
        return []
    return rows
