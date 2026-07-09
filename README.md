# Card Spend Tracker

This project watches a folder of card statement exports and appends new transactions into an Excel workbook named expenses.xlsx. It supports CSV and PDF files, skips duplicates by matching date + description + amount, and keeps a Summary sheet with total expenses per card.

## What it does

- Scans the statements folder for new CSV/PDF files
- Parses transactions from each file
- Matches transactions against existing rows in the workbook to avoid double-counting
- Appends new transactions to the Transactions sheet
- Rebuilds the Summary sheet with totals per card
- Writes a processing log so each run is auditable

## Folder layout

- statements/: drop your statement exports here
- expenses.xlsx: generated workbook with Transactions and Summary sheets
- config.json: card mapping and per-account budget configuration
- processing.log: run history (one JSON line per import)
- card_spend_tracker/: processing package (see file-by-file breakdown below)
- tests/: pytest suite, mirrors the package layout one-for-one

## Files - what each one does

Top-level, entry points and shared settings:

- `cli.py` - argument parsing (`--watch`, `--card`, `--file`) and prompt
  wiring; this is what `python -m card_spend_tracker` runs
- `__main__.py` - lets the package run as `python -m card_spend_tracker`
- `importer.py` - the orchestrator: parses one statement file, splits its
  transactions across the right month sheet(s) by date, de-duplicates
  against the hidden log, and calls the dashboard writer to update the
  workbook
- `paths.py` - every file location the project reads/writes (statements
  folder, output workbook, config.json, processing.log)
- `config.py` - default card list and per-account budgets; loads/creates
  config.json
- `accounts.py` - month-name and account-name helpers: mapping a card name
  (e.g. "BofA Credit") to its dashboard label ("CC"), figuring out which
  `MON-YY` sheet a transaction's date belongs to, stepping between months

`parsers/` - turns a statement file into a list of transactions:

- `common.py` - shared building blocks used by every format: date/amount
  parsing, description cleanup, noise-token filtering (state codes, phone
  numbers, reference codes)
- `csv_parser.py` - reads CSV exports (with or without a header row)
- `pdf_parser.py` - reads PDF statements; this is where every issuer's quirks
  live (BofA's two-date columns vs. Discover/Citi/Amex's single date, Apple's
  full-year dates, each issuer's own section headers and "new balance"
  wording) plus extracting the statement's closing balance and closing date

`dashboard/` - writes the Excel sheets:

- `styles.py` - cell colors/fonts/currency format shared by every table
- `carry_forward.py` - copies the Debt & Recurring / Family & Recurring payee
  names forward from the previous month's sheet (amounts reset blank each
  month, filled in manually)
- `writer.py` - builds the full "Personal Finance Dashboard" sheet for one
  month: all 5 tables (Debt, Family, Spending vs. Budget, Transaction Detail,
  By Account) plus the summary row at the top
- `flat_writer.py` - the older flat Transactions/Summary sheet format, still
  used by `--watch` mode

`storage/` - hidden sheets the workbook uses to remember state between runs:

- `transactions_log.py` - every transaction ever imported, tagged by month
  sheet; this is what duplicate-detection checks against
- `account_summary.py` - each account's latest statement closing balance per
  month sheet, feeding the Spending vs. Budget table's "Spent" column

`prompts/` - the interactive questions asked when you run the script:

- `card.py` - "which card is this statement for?"
- `statement_path.py` - "where's the statement file?"
- `sheet_name.py` - "which month?" (normalizes input like "june 2026" to
  "JUN-26")

## Configure cards

Edit config.json to add cards. Each card entry needs:

- name: the visible card name in the workbook
- patterns: substrings that appear in the statement filenames
- file_types: csv, pdf, or both

Example:

```json
{
  "cards": [
    {
      "name": "Chase Sapphire",
      "patterns": ["chase", "sapphire"],
      "file_types": ["csv", "pdf"]
    },
    {
      "name": "Amex Gold",
      "patterns": ["amex", "gold"],
      "file_types": ["csv"]
    }
  ]
}
```

## Drop statements

Place exported statement files in the statements folder. The script will look for files whose names contain one of the configured patterns and whose extension matches the configured file type.

Examples:

- statements/chase-sapphire-2024-06.csv
- statements/amex-gold.pdf

## Run manually

Install dependencies:

```bash
python3 -m pip install -r requirements.txt
```

Run once:

```bash
python3 -m card_spend_tracker
```

## Run continuously

Watch mode scans the folder repeatedly:

```bash
python3 -m card_spend_tracker --watch --interval 10
```

## Schedule it

On macOS, you can use launchd or a simple cron entry.

Example cron entry that runs every 10 minutes:

```cron
*/10 * * * * cd /path/to/card-spend-tracker && python3 -m card_spend_tracker >> /tmp/card-spend-tracker.log 2>&1
```

## Notes

- The script is safe to run multiple times on the same file.
- Duplicate transactions are skipped based on date, description, and amount.
- PDF parsing is best-effort and works best when the statement export contains clear date/amount patterns.
