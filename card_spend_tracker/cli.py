from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from . import importer
from .prompts import normalize_card_name, prompt_for_card, prompt_for_sheet_name, prompt_for_statement_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Track card spending from statement exports")
    parser.add_argument("--watch", action="store_true", help="Continuously scan the statements folder")
    parser.add_argument("--interval", type=float, default=10.0, help="Seconds between scans when using --watch")
    parser.add_argument("--card", help="Card name for a one-off import")
    parser.add_argument("--file", dest="statement_file", help="Statement file path for a one-off import")
    args = parser.parse_args()

    if args.watch:
        while True:
            result = importer.process_statements()
            print(json.dumps(result, indent=2))
            time.sleep(args.interval)

    if args.card or args.statement_file:
        card_name = normalize_card_name(args.card or prompt_for_card())
        statement_path = Path(args.statement_file).expanduser() if args.statement_file else prompt_for_statement_path()
        sheet_name = prompt_for_sheet_name()
        result = importer.import_statement_file(statement_path, card_name, sheet_name)
        print(json.dumps(result, indent=2))
        return

    card_name = prompt_for_card()
    statement_path = prompt_for_statement_path()
    sheet_name = prompt_for_sheet_name()
    result = importer.import_statement_file(statement_path, card_name, sheet_name)
    print(json.dumps(result, indent=2))
