"""Declarative data-quality expectations (schema + constraints)."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import polars as pl
import yaml

from .exceptions import SchemaValidationError


@dataclass
class ExpectationViolation:
    column: str | None
    rule: str
    message: str
    observed: Any = None
    expected: Any = None


@dataclass
class ColumnExpectation:
    column: str
    dtype: str | None = None
    max_null_ratio: float | None = None
    min_value: float | None = None
    max_value: float | None = None
    unique: bool | None = None


@dataclass
class ExpectationSuite:
    expectations: list[ColumnExpectation] = field(default_factory=list)

    @classmethod
    def from_mapping(cls, data: dict[str, Any]) -> ExpectationSuite:
        raw = data.get("expectations") or data.get("columns") or []
        expectations: list[ColumnExpectation] = []
        for entry in raw:
            if "column" not in entry:
                raise SchemaValidationError("Each expectation must include 'column'")
            expectations.append(
                ColumnExpectation(
                    column=entry["column"],
                    dtype=entry.get("dtype"),
                    max_null_ratio=entry.get("max_null_ratio"),
                    min_value=entry.get("min"),
                    max_value=entry.get("max"),
                    unique=entry.get("unique"),
                )
            )
        return cls(expectations=expectations)

    @classmethod
    def from_file(cls, path: str | Path) -> ExpectationSuite:
        p = Path(path)
        text = p.read_text(encoding="utf-8")
        if p.suffix.lower() in {".yaml", ".yml"}:
            data = yaml.safe_load(text)
        else:
            import json

            data = json.loads(text)
        if not isinstance(data, dict):
            raise SchemaValidationError("Expectation file must be a mapping at top level")
        return cls.from_mapping(data)


def validate_expectations(
    lf: pl.LazyFrame,
    suite: ExpectationSuite,
    *,
    sample_rows: int | None = None,
) -> list[ExpectationViolation]:
    """Check expectations against data; returns violations (empty if all pass)."""
    lf_work = lf.limit(sample_rows) if sample_rows else lf
    schema = lf_work.collect_schema()
    names = set(schema.names())
    violations: list[ExpectationViolation] = []

    for exp in suite.expectations:
        if exp.column not in names:
            violations.append(
                ExpectationViolation(
                    column=exp.column,
                    rule="column_exists",
                    message=f"Column '{exp.column}' not found",
                    observed=list(names),
                )
            )
            continue

        col = pl.col(exp.column)
        n_rows = lf_work.select(pl.len()).collect().item() or 0
        if n_rows == 0:
            continue

        if exp.dtype is not None:
            actual = str(schema[exp.column])
            if exp.dtype not in actual and actual not in exp.dtype:
                violations.append(
                    ExpectationViolation(
                        column=exp.column,
                        rule="dtype",
                        message=f"Expected dtype matching '{exp.dtype}', got '{actual}'",
                        observed=actual,
                        expected=exp.dtype,
                    )
                )

        if exp.max_null_ratio is not None:
            nulls = lf_work.select(col.null_count()).collect().item()
            ratio = nulls / n_rows
            if ratio > exp.max_null_ratio:
                violations.append(
                    ExpectationViolation(
                        column=exp.column,
                        rule="max_null_ratio",
                        message=f"Null ratio {ratio:.3%} exceeds max {exp.max_null_ratio:.3%}",
                        observed=ratio,
                        expected=exp.max_null_ratio,
                    )
                )

        if exp.min_value is not None:
            vmin = lf_work.select(col.min()).collect().item()
            if vmin is not None and vmin < exp.min_value:
                violations.append(
                    ExpectationViolation(
                        column=exp.column,
                        rule="min",
                        message=f"Min value {vmin} < {exp.min_value}",
                        observed=vmin,
                        expected=exp.min_value,
                    )
                )

        if exp.max_value is not None:
            vmax = lf_work.select(col.max()).collect().item()
            if vmax is not None and vmax > exp.max_value:
                violations.append(
                    ExpectationViolation(
                        column=exp.column,
                        rule="max",
                        message=f"Max value {vmax} > {exp.max_value}",
                        observed=vmax,
                        expected=exp.max_value,
                    )
                )

        if exp.unique:
            n_unique = lf_work.select(col.n_unique()).collect().item()
            if n_unique != n_rows:
                violations.append(
                    ExpectationViolation(
                        column=exp.column,
                        rule="unique",
                        message=f"Column is not unique ({n_unique} distinct / {n_rows} rows)",
                        observed=n_unique,
                        expected=n_rows,
                    )
                )

    return violations


def assert_expectations(lf: pl.LazyFrame, suite: ExpectationSuite, **kwargs: Any) -> None:
    violations = validate_expectations(lf, suite, **kwargs)
    if violations:
        msgs = "; ".join(v.message for v in violations)
        raise SchemaValidationError(f"Expectation failures: {msgs}")
