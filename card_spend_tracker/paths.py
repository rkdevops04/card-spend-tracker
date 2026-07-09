from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATEMENTS_DIR = ROOT / "statements"
OUTPUT_FILE = ROOT / "Payments.xlsx"
CONFIG_FILE = ROOT / "config.json"
LOG_FILE = ROOT / "processing.log"
