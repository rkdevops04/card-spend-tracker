import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from card_spend_tracker import paths


@pytest.fixture
def isolated_paths(tmp_path, monkeypatch):
    """Point every card_spend_tracker.paths constant at a scratch tmp_path.

    Tests must patch `paths` directly (not a copy imported elsewhere) since
    the rest of the package accesses these via qualified `paths.X` lookups
    specifically so this kind of monkeypatch works across module boundaries.
    """
    statements_dir = tmp_path / "statements"
    statements_dir.mkdir()
    monkeypatch.setattr(paths, "ROOT", tmp_path)
    monkeypatch.setattr(paths, "STATEMENTS_DIR", statements_dir)
    monkeypatch.setattr(paths, "OUTPUT_FILE", tmp_path / "Payments.xlsx")
    monkeypatch.setattr(paths, "CONFIG_FILE", tmp_path / "config.json")
    monkeypatch.setattr(paths, "LOG_FILE", tmp_path / "processing.log")
    return paths
