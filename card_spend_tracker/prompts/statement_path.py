from pathlib import Path


def prompt_for_statement_path() -> Path:
    while True:
        raw_value = input("Enter the statement file path (CSV or PDF): ").strip()
        if not raw_value:
            continue
        path = Path(raw_value).expanduser()
        if path.exists():
            return path
        print(f"File not found: {path}")
