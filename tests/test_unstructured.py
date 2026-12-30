from pathlib import Path

import polars as pl
from turboclean.io_adapter import IOAdapter
from turboclean.unstructured import PiiRedactor


def test_text_file_scan(tmp_path: Path) -> None:
    txt = tmp_path / "lines.txt"
    txt.write_text("hello\nworld\n", encoding="utf-8")
    lf = IOAdapter.read_lazyframe(txt)
    df = lf.collect()
    assert df.height == 2
    assert "line" in df.columns


def test_pii_redactor() -> None:
    lf = pl.LazyFrame({"email": ["contact@test.com"]})
    rule = PiiRedactor("email")
    out = rule.apply(lf).collect()
    assert "[REDACTED_EMAIL]" in out["email"][0]
