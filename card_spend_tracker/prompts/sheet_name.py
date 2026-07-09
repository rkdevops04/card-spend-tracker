import re

MONTH_MAP = {
    "JAN": "JAN",
    "JANUARY": "JAN",
    "FEB": "FEB",
    "FEBRUARY": "FEB",
    "MAR": "MAR",
    "MARCH": "MAR",
    "APR": "APR",
    "APRIL": "APR",
    "MAY": "MAY",
    "JUN": "JUN",
    "JUNE": "JUN",
    "JUL": "JUL",
    "JULY": "JUL",
    "AUG": "AUG",
    "AUGUST": "AUG",
    "SEP": "SEP",
    "SEPT": "SEP",
    "SEPTEMBER": "SEP",
    "OCT": "OCT",
    "OCTOBER": "OCT",
    "NOV": "NOV",
    "NOVEMBER": "NOV",
    "DEC": "DEC",
    "DECEMBER": "DEC",
}


def normalize_sheet_name(raw_value: str) -> str:
    text = str(raw_value).strip().upper()
    if not text:
        raise ValueError("Sheet name cannot be empty.")

    match = re.fullmatch(r"([A-Z]{3,4}|[A-Z]+)\s*[- ]\s*(\d{2}|\d{4})", text)
    if match:
        month_token = match.group(1)
        year_token = match.group(2)
        if month_token in MONTH_MAP:
            return f"{MONTH_MAP[month_token]}-{year_token[-2:]}"
        if len(month_token) in (3, 4):
            return f"{month_token[:3]}-{year_token[-2:]}"

    parts = re.split(r"[^A-Z]+", text)
    if len(parts) >= 2:
        month_token = parts[0]
        year_token = parts[-1]
        if month_token in MONTH_MAP and re.fullmatch(r"\d{2}|\d{4}", year_token):
            return f"{MONTH_MAP[month_token]}-{year_token[-2:]}"

    raise ValueError("Sheet name must use the format MONTH-YY, for example JUN-26.")


def prompt_for_sheet_name() -> str:
    while True:
        raw_value = input("Enter the sheet name (for example JUN-26): ").strip()
        try:
            return normalize_sheet_name(raw_value)
        except ValueError as exc:
            print(str(exc))
