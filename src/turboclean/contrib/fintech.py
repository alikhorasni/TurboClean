"""FinTech-oriented gallery rules."""

from __future__ import annotations

import polars as pl

from ..contracts import CleanseRule


class AmountBoundsCleaner(CleanseRule):
    """Clip transaction amounts to a sane numeric window."""

    name = "amount_bounds"

    def __init__(self, column: str, min_amount: float = 0.0, max_amount: float = 1_000_000.0) -> None:
        self.column = column
        self.min_amount = min_amount
        self.max_amount = max_amount
        self.parameters = {
            "column": column,
            "min_amount": min_amount,
            "max_amount": max_amount,
        }

    def apply(self, lf: pl.LazyFrame) -> pl.LazyFrame:
        c = pl.col(self.column)
        return lf.with_columns(c.clip(self.min_amount, self.max_amount).alias(self.column))


class IsoDateCleaner(CleanseRule):
    """Normalize string dates toward ISO 8601 date strings."""

    name = "iso_date"

    def __init__(self, column: str) -> None:
        self.column = column
        self.parameters = {"column": column}

    def apply(self, lf: pl.LazyFrame) -> pl.LazyFrame:
        c = pl.col(self.column)
        return lf.with_columns(
            c.str.strptime(pl.Date, strict=False).dt.strftime("%Y-%m-%d").alias(self.column)
        )
