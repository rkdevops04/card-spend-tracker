from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, List

import pdfplumber

from .. import accounts
from . import common


def parse_pdf_text_transactions(text: str, card_name: str, source_file: str) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    in_transactions = False
    continuation_target: Dict[str, Any] | None = None

    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue

        upper_stripped = stripped.upper()
        # BofA/Discover title the section "Transactions"; Citi's column header instead
        # starts with "Trans." ("Trans. Post" / "date date Description Amount"); Apple
        # Card has a separate "Payments" section; Amex splits into "Payments and
        # Credits" / "New Charges". These are exact-heading matches, not startswith --
        # the same words show up mid-sentence in boilerplate legal text elsewhere.
        if (
            upper_stripped.startswith("TRANSACTIONS")
            or upper_stripped.startswith("TRANS.")
            or upper_stripped in ("PAYMENTS", "PAYMENTS AND CREDITS", "NEW CHARGES")
        ):
            in_transactions = True
            continuation_target = None
            continue

        if not in_transactions:
            continue

        upper_line = upper_stripped
        # "INTEREST CHARGE" (no trailing D) also matches BofA/Citi's "INTEREST CHARGED"
        # as a substring, so this one entry covers both phrasings (Amex: "Interest
        # Charge on Purchases"; others: "Interest Charged").
        if any(token in upper_line for token in ("PAYMENTS AND OTHER CREDITS", "PURCHASES AND ADJUSTMENTS", "PAYMENTS, CREDITS AND ADJUSTMENTS", "INTEREST CHARGE", "FEES CHARGED", "IMPORTANT INFORMATION", "YOUR REWARD SUMMARY", "PAGE", "ACCOUNT SUMMARY", "STATEMENT CLOSING DATE", "PAYMENT DUE DATE")):
            continuation_target = None
            if upper_line.startswith("TOTAL") and "INTEREST CHARGE" in upper_line:
                break
            continue

        tokens = stripped.split()
        # Amex marks the posting date with a trailing "*" (e.g. "06/02/26*"); strip it
        # before matching/parsing so it doesn't break date detection.
        date_token_0 = tokens[0].rstrip("*") if tokens else ""
        date_token_1 = tokens[1].rstrip("*") if len(tokens) > 1 else ""
        has_date_at_0 = bool(tokens) and bool(re.fullmatch(common.DATE_TOKEN_PATTERN, date_token_0))
        has_date_at_1 = len(tokens) > 1 and bool(re.fullmatch(common.DATE_TOKEN_PATTERN, date_token_1))
        # Two-date statements (e.g. BofA) print "transaction date, posting date"; others
        # (e.g. Discover) print a single date, so the description starts one column earlier.
        description_start = 2 if has_date_at_0 and has_date_at_1 else 1

        if not has_date_at_0 or len(tokens) < description_start + 2:
            # A "$" or "%" almost always means this line is unrelated summary/rewards text
            # that happened to land next to the transaction column, not a genuine continuation.
            if continuation_target is not None and "$" not in stripped and "%" not in stripped:
                extra_tokens = [token for token in tokens if not common._is_noise_token(token)]
                extra_text = common._normalize_description(" ".join(extra_tokens))
                if extra_text:
                    continuation_target["description"] = common._normalize_description(
                        f"{continuation_target['description']} {extra_text}"
                    )
            continuation_target = None
            continue

        amount_idx = None
        for index in range(len(tokens) - 1, description_start - 1, -1):
            candidate = tokens[index].replace(",", "").replace("$", "")
            if re.fullmatch(r"-?\d+(?:\.\d{1,2})?", candidate) or re.fullmatch(r"\(\$?\d+(?:,\d{3})*(?:\.\d{1,2})?\)", tokens[index]):
                amount_idx = index
                break
        if amount_idx is None:
            continuation_target = None
            continue

        description_tokens = [token for token in tokens[description_start:amount_idx] if not common._is_noise_token(token)]
        description = common._normalize_description(" ".join(description_tokens))
        if not description or description.upper() in {"TRANSACTION", "DATE", "DESCRIPTION", "AMOUNT", "TOTAL"}:
            continuation_target = None
            continue
        transaction = {
            "date": common._parse_date(date_token_0, common._extract_default_year(Path(source_file))),
            "description": description,
            "amount": common._parse_amount(tokens[amount_idx]),
            "card_name": card_name,
        }
        rows.append(transaction)
        continuation_target = transaction
    return rows


def parse_pdf_transactions(path: Path, card_name: str) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    try:
        with pdfplumber.open(path) as pdf:
            for page in pdf.pages:
                text = page.extract_text() or ""
                rows.extend(parse_pdf_text_transactions(text, card_name, path.name))
    except Exception:
        return []
    return rows


def _extract_new_balance_total(text: str) -> float | None:
    # BofA prints "New Balance Total $X"; Discover prints "NewBalance: $X" (no space,
    # with colon) and also splits the label from its value on a table row with no
    # amount at all; Citi prints "New balance as of MM/DD/YY: $X". The regex tolerates
    # a short run of other text between the label and the amount, but only matches
    # where a dollar amount actually follows on the same line.
    match = re.search(r"New\s*[Bb]alance\b.{0,40}?\$?([\d,]+\.\d{2})", text)
    if match:
        return common._parse_amount(match.group(1))

    # Apple Card has no "New Balance" label at all -- it prints "Your <Month> Balance"
    # as a label with the actual amount on a values-only row a couple of lines later
    # (a 3-column summary table split across lines). Find the label line (mentions
    # "Balance", no dollar sign of its own) and take the first dollar amount on one
    # of the next few lines.
    lines = text.splitlines()
    for index, line in enumerate(lines):
        if re.search(r"\bBalance\b", line) and "$" not in line:
            for lookahead in lines[index + 1 : index + 4]:
                value_match = re.match(r"\s*\$([\d,]+\.\d{2})", lookahead)
                if value_match:
                    return common._parse_amount(value_match.group(1))
    return None


def parse_pdf_new_balance_total(path: Path) -> float | None:
    try:
        with pdfplumber.open(path) as pdf:
            text = "\n".join(page.extract_text() or "" for page in pdf.pages)
    except Exception:
        return None
    return _extract_new_balance_total(text)


def _extract_statement_closing_date(text: str) -> str | None:
    match = re.search(r"Statement Closing Date\s*(\d{1,2}/\d{1,2}/\d{2,4})", text)
    if not match:
        return None
    return common._parse_date(match.group(1))


def parse_pdf_statement_closing_sheet_name(path: Path) -> str | None:
    try:
        with pdfplumber.open(path) as pdf:
            text = "\n".join(page.extract_text() or "" for page in pdf.pages)
    except Exception:
        return None
    closing_date = _extract_statement_closing_date(text)
    if closing_date is None:
        return None
    return accounts._sheet_name_for_date(closing_date)
