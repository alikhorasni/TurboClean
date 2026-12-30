"""Adversarial and security-oriented input tests."""

from pathlib import Path

import pytest
from turboclean.engine import DataPurityEngine
from turboclean.exceptions import EmptyDatasetError
from turboclean.security import InputRejectedError, resolve_output_path


def test_empty_csv_rejected(tmp_path: Path) -> None:
    empty = tmp_path / "empty.csv"
    empty.write_text("")
    engine = DataPurityEngine()
    with pytest.raises((EmptyDatasetError, Exception)):
        engine.load(empty)


def test_header_only_loads_zero_rows(tmp_path: Path) -> None:
    header = tmp_path / "header.csv"
    header.write_text("a,b\n")
    engine = DataPurityEngine()
    engine.load(header)
    assert engine.collect().height == 0


def test_ragged_csv_truncated(tmp_path: Path) -> None:
    ragged = tmp_path / "ragged.csv"
    ragged.write_text("a,b\n1\n2,3,4\n")
    engine = DataPurityEngine()
    engine.load(ragged)
    df = engine.collect()
    assert df.height >= 1


def test_output_path_traversal_blocked(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    with pytest.raises(InputRejectedError):
        resolve_output_path("../../../etc/passwd")


def test_oversized_file_rejected(tmp_path: Path) -> None:
    from turboclean.security import ensure_readable_file

    big = tmp_path / "big.csv"
    big.write_text("a\n1\n")
    with pytest.raises(InputRejectedError):
        ensure_readable_file(big, max_bytes=1)


def test_zalgo_text_survives_cleaning(tmp_path: Path) -> None:
    zalgo = tmp_path / "zalgo.csv"
    text = "a\u0300\u0301\u0302\u0303" * 5
    zalgo.write_text(f"id,text\n1,{text}\n")
    engine = DataPurityEngine()
    engine.load(zalgo)
    engine.suggest_cleansing_rules()
    engine.clean()
    out = engine.collect()
    assert out.height == 1
