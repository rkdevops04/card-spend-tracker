from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Tuple

from openpyxl import Workbook, load_workbook

from . import accounts, config, paths
from .dashboard import flat_writer, writer
from .parsers import common, csv_parser, pdf_parser
from .parsers import savings_transactions as savings_txn_parser
from .storage import account_summary, transactions_log


def discover_statements(cfg: Dict[str, Any]) -> List[Tuple[Path, str]]:
    if not paths.STATEMENTS_DIR.exists():
        return []

    statement_files: List[Tuple[Path, str]] = []
    for card in cfg.get("cards", []):
        name = card["name"]
        patterns = card.get("patterns", [])
        file_types = card.get("file_types", ["csv", "pdf"])
        for path in sorted(paths.STATEMENTS_DIR.iterdir()):
            if not path.is_file():
                continue
            if path.suffix.lower().lstrip(".") not in file_types:
                continue
            lowered = path.name.lower()
            if any(pattern.lower() in lowered for pattern in patterns):
                statement_files.append((path, name))
    return statement_files


def _split_new_and_duplicates(
    parsed: List[Dict[str, Any]], existing_transactions: List[Dict[str, Any]]
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    existing_keys = {common._transaction_key(item) for item in existing_transactions}
    added: List[Dict[str, Any]] = []
    duplicates: List[Dict[str, Any]] = []
    for transaction in parsed:
        key = common._transaction_key(transaction)
        if key in existing_keys:
            duplicates.append(transaction)
            continue
        added.append(transaction)
        existing_keys.add(key)
    return added, duplicates


def import_statement_file(path: Path, card_name: str, sheet_name: str = "Transactions") -> Dict[str, Any]:
    if path.suffix.lower() == ".csv":
        parsed = csv_parser.parse_csv_transactions(path, card_name)
        new_balance_total = None
        closing_sheet_name = None
    else:
        if accounts._account_label(card_name) == "Savings":
            parsed = savings_txn_parser.parse_pdf_savings_transactions(path, card_name)
        else:
            parsed = pdf_parser.parse_pdf_transactions(path, card_name)
        new_balance_total = pdf_parser.parse_pdf_new_balance_total(path)
        closing_sheet_name = pdf_parser.parse_pdf_statement_closing_sheet_name(path)

    if accounts._is_month_sheet_name(sheet_name):
        groups = accounts._group_transactions_by_sheet(parsed, sheet_name)
        balance_target_sheet = closing_sheet_name if closing_sheet_name in groups else max(groups, key=accounts._sheet_sort_key)

        workbook = load_workbook(paths.OUTPUT_FILE) if paths.OUTPUT_FILE.exists() else Workbook()
        cfg = config.load_config()

        added_by_sheet: Dict[str, List[Dict[str, Any]]] = {}
        duplicates_by_sheet: Dict[str, List[Dict[str, Any]]] = {}

        for group_sheet_name, group_transactions in groups.items():
            existing_transactions = transactions_log._load_sheet_transactions(workbook, group_sheet_name)
            added, duplicates = _split_new_and_duplicates(group_transactions, existing_transactions)
            transactions_log._append_sheet_transactions(workbook, group_sheet_name, added)
            if new_balance_total is not None and group_sheet_name == balance_target_sheet:
                account_summary._set_account_summary(workbook, group_sheet_name, accounts._account_label(card_name), new_balance_total)
            all_transactions = existing_transactions + added
            summary = account_summary._load_account_summary(workbook, group_sheet_name)
            writer._write_dashboard_sheet(workbook, group_sheet_name, all_transactions, cfg, summary)
            added_by_sheet[group_sheet_name] = added
            duplicates_by_sheet[group_sheet_name] = duplicates

        if "Sheet" in workbook.sheetnames and len(workbook.sheetnames) > 1:
            default_sheet = workbook["Sheet"]
            if default_sheet.max_row == 1 and default_sheet.max_column == 1 and default_sheet["A1"].value is None:
                del workbook["Sheet"]

        workbook.save(paths.OUTPUT_FILE)

        added_transactions = [t for rows in added_by_sheet.values() for t in rows]
        duplicates = [t for rows in duplicates_by_sheet.values() for t in rows]
        sheets_breakdown = {
            name: {"added_transactions": len(added_by_sheet[name]), "duplicates_skipped": len(duplicates_by_sheet[name])}
            for name in groups
        }
    else:
        existing_transactions = flat_writer._load_existing_transactions(paths.OUTPUT_FILE, sheet_name)
        added_transactions, duplicates = _split_new_and_duplicates(parsed, existing_transactions)
        all_transactions = existing_transactions + added_transactions
        flat_writer._write_workbook(all_transactions, paths.OUTPUT_FILE, sheet_name)
        sheets_breakdown = None

    log_message = {
        "processed_files": [path.name],
        "added_transactions": len(added_transactions),
        "duplicates_skipped": len(duplicates),
        "transactions": added_transactions,
        "duplicates": duplicates,
    }
    if sheets_breakdown is not None:
        log_message["sheets"] = sheets_breakdown
    with paths.LOG_FILE.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(log_message) + "\n")

    return log_message


def process_statements() -> Dict[str, Any]:
    cfg = config.load_config()
    statement_files = discover_statements(cfg)
    processed_files: List[str] = []
    added_transactions: List[Dict[str, Any]] = []
    duplicates: List[Dict[str, Any]] = []

    for path, card_name in statement_files:
        processed_files.append(path.name)
        result = import_statement_file(path, card_name)
        added_transactions.extend(result["transactions"])
        duplicates.extend(result["duplicates"])

    return {
        "processed_files": processed_files,
        "added_transactions": len(added_transactions),
        "duplicates_skipped": len(duplicates),
        "transactions": added_transactions,
        "duplicates": duplicates,
    }
