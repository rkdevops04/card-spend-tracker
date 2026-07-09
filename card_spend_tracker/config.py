from __future__ import annotations

import json
from typing import Any, Dict

from . import paths

DEFAULT_CONFIG = {
    "cards": [
        {"name": "Amex", "patterns": ["amex"], "file_types": ["csv", "pdf"]},
        {"name": "Discover", "patterns": ["discover"], "file_types": ["csv", "pdf"]},
        {"name": "BofA Travel", "patterns": ["bofa", "travel"], "file_types": ["csv", "pdf"]},
        {"name": "BofA Credit", "patterns": ["bofa", "credit"], "file_types": ["csv", "pdf"]},
        {"name": "BofA Savings", "patterns": ["bofa", "savings"], "file_types": ["csv", "pdf"]},
        {"name": "Citi", "patterns": ["citi"], "file_types": ["csv", "pdf"]},
        {"name": "Apple", "patterns": ["apple"], "file_types": ["csv", "pdf"]},
    ],
    "budgets": {
        "CC": 11000,
        "Travel": 4200,
        "Discover": 7000,
        "Amex": 30600,
        "Apple Card": 4200,
        "Citi Bank": 7400,
        "Savings": 0,
    },
}


def load_config() -> Dict[str, Any]:
    if not paths.CONFIG_FILE.exists():
        paths.CONFIG_FILE.write_text(json.dumps(DEFAULT_CONFIG, indent=2))
        return DEFAULT_CONFIG

    with paths.CONFIG_FILE.open("r", encoding="utf-8") as handle:
        return json.load(handle)
