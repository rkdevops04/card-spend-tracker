from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Tuple

# Matches "MM/DD" (BofA, Discover, Citi) as well as "MM/DD/YYYY" (Apple Card).
DATE_TOKEN_PATTERN = r"\d{1,2}/\d{1,2}(?:/\d{2,4})?"

US_STATE_CODES = {
    "AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "FL", "GA", "HI", "ID", "IL", "IN", "IA",
    "KS", "KY", "LA", "ME", "MD", "MA", "MI", "MN", "MS", "MO", "MT", "NE", "NV", "NH", "NJ",
    "NM", "NY", "NC", "ND", "OH", "OK", "OR", "PA", "RI", "SC", "SD", "TN", "TX", "UT", "VT",
    "VA", "WA", "WV", "WI", "WY", "DC", "PR", "VI", "GU",
}


def _parse_date(raw: str, default_year: int | None = None) -> str:
    raw = str(raw).strip()
    if not raw:
        return ""

    for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%m/%d/%y", "%d/%m/%Y", "%d-%m-%Y", "%Y/%m/%d"):
        try:
            return datetime.strptime(raw, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue

    if re.fullmatch(r"\d{1,2}/\d{1,2}", raw):
        year = default_year or datetime.now().year
        try:
            return datetime.strptime(f"{raw}/{year}", "%m/%d/%Y").strftime("%Y-%m-%d")
        except ValueError:
            return raw

    return raw


def _parse_amount(raw: str) -> float:
    if raw is None:
        return 0.0
    text = str(raw).replace(",", "").replace("$", "").strip()
    if text.startswith("(") and text.endswith(")"):
        text = f"-{text[1:-1]}"
    try:
        return float(text)
    except ValueError:
        return 0.0


def _normalize_description(raw: str) -> str:
    description = " ".join(str(raw).strip().split())
    description = description.replace(" ", " ")
    description = re.sub(r"([A-Z]+)T([A-Z][a-z])", r"\1 \2", description)
    description = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", description)
    description = re.sub(r"(?<=[A-Za-z])(?=[0-9])", " ", description)
    description = re.sub(r"\s+", " ", description).strip()
    return description


def _is_noise_token(token: str) -> bool:
    token = str(token).strip()
    if not token:
        return True
    if token.upper().startswith("CONF#"):
        return True
    if re.fullmatch(r"\d{2}/\d{2}", token):
        return True
    if re.fullmatch(r"\d+", token):
        return True
    if re.fullmatch(r"\d{3,}(-\d+)*", token):
        return True
    if re.fullmatch(r"\d{3}-\d{3}-\d{4}", token):
        return True
    if token.upper() in US_STATE_CODES:
        return True
    return False


def _pick_value(row: Dict[str, Any], candidates: Tuple[str, ...]) -> str:
    for candidate in candidates:
        value = row.get(candidate)
        if value not in (None, ""):
            return str(value)
    return ""


def _transaction_key(transaction: Dict[str, Any]) -> Tuple[str, str, str]:
    return (
        str(transaction.get("date", "")),
        str(transaction.get("description", "")).strip().casefold(),
        f"{float(transaction.get('amount', 0.0)):.2f}",
    )


def _extract_default_year(path: Path) -> int | None:
    match = re.search(r"(20\d{2})", path.name)
    if match:
        return int(match.group(1))
    return None


def _looks_like_header(row: List[str]) -> bool:
    normalized = [str(cell).strip().lower() for cell in row]
    header_tokens = {"date", "description", "merchant", "narration", "details", "amount", "debit", "credit", "value"}
    return any(token in normalized for token in header_tokens)
