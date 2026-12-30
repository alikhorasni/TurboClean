"""Rules and I/O helpers for semi-structured and text-heavy data."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import polars as pl

from .contracts import CleanseRule

_EMAIL_RE = re.compile(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+")
_PHONE_RE = re.compile(r"\+?\d[\d\s().-]{7,}\d")


class PiiRedactor(CleanseRule):
    """Redact common PII patterns in a text column (regex-based, offline)."""

    name = "pii_redactor"

    def __init__(self, column: str, redact_email: bool = True, redact_phone: bool = True) -> None:
        self.column = column
        self.redact_email = redact_email
        self.redact_phone = redact_phone
        self.parameters = {
            "column": column,
            "redact_email": redact_email,
            "redact_phone": redact_phone,
        }

    def apply(self, lf: pl.LazyFrame) -> pl.LazyFrame:
        expr = pl.col(self.column).cast(pl.Utf8)
        if self.redact_email:
            expr = expr.str.replace_all(_EMAIL_RE.pattern, "[REDACTED_EMAIL]", literal=False)
        if self.redact_phone:
            expr = expr.str.replace_all(_PHONE_RE.pattern, "[REDACTED_PHONE]", literal=False)
        return lf.with_columns(expr.alias(self.column))


class JsonFieldExtractor(CleanseRule):
    """Parse JSON strings in a column and extract top-level keys into new columns."""

    name = "json_field_extractor"

    def __init__(self, column: str, keys: list[str]) -> None:
        self.column = column
        self.keys = keys
        self.parameters = {"column": column, "keys": keys}

    def apply(self, lf: pl.LazyFrame) -> pl.LazyFrame:
        df = lf.collect()
        parsed: list[dict[str, Any]] = []
        for raw in df[self.column].to_list():
            if raw is None or raw == "":
                parsed.append({k: None for k in self.keys})
                continue
            try:
                obj = json.loads(raw) if isinstance(raw, str) else raw
            except json.JSONDecodeError:
                obj = {}
            if not isinstance(obj, dict):
                obj = {}
            parsed.append({k: obj.get(k) for k in self.keys})
        for k in self.keys:
            df = df.with_columns(pl.Series(f"{self.column}__{k}", [row[k] for row in parsed]))
        return df.lazy()


def scan_text_lines(
    paths: list[str | Path],
    *,
    column: str = "line",
    source_column: str = "source_file",
) -> pl.LazyFrame:
    """Load UTF-8 text files as a single-column LazyFrame (eager concat, lazy return)."""
    frames: list[pl.DataFrame] = []
    for p in paths:
        path = Path(p)
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        frames.append(
            pl.DataFrame({column: lines, source_column: [str(path)] * len(lines)})
        )
    if not frames:
        return pl.DataFrame({column: [], source_column: []}).lazy()
    return pl.concat(frames).lazy()
