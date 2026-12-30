"""Merkle-chained cleansing proof ledger for regulated audit trails."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import polars as pl

from .contracts import CleanseRule


def _canonical_json(data: dict[str, Any]) -> str:
    return json.dumps(data, sort_keys=True, separators=(",", ":"), default=str)


def _column_stats(lf: pl.LazyFrame, columns: list[str]) -> dict[str, dict[str, Any]]:
    if not columns:
        return {}
    aggs: list[pl.Expr] = []
    for col in columns:
        aggs.append(pl.col(col).null_count().alias(f"nnull_{col}"))
        aggs.append(pl.col(col).n_unique().alias(f"nuniq_{col}"))
    row = lf.select(aggs).collect().to_dicts()[0]
    out: dict[str, dict[str, Any]] = {}
    for col in columns:
        out[col] = {
            "null_count": row.get(f"nnull_{col}"),
            "n_unique": row.get(f"nuniq_{col}"),
        }
    return out


@dataclass
class ProofLedgerEntry:
    sequence: int
    rule_name: str
    column: str
    parameters: dict[str, Any]
    rows_before: int
    rows_after: int
    stats_before: dict[str, dict[str, Any]]
    stats_after: dict[str, dict[str, Any]]
    prev_hash: str
    entry_hash: str = ""

    def seal(self) -> None:
        body = {
            "sequence": self.sequence,
            "rule": self.rule_name,
            "column": self.column,
            "parameters": self.parameters,
            "rows_before": self.rows_before,
            "rows_after": self.rows_after,
            "stats_before": self.stats_before,
            "stats_after": self.stats_after,
            "prev_hash": self.prev_hash,
        }
        self.entry_hash = hashlib.sha256(_canonical_json(body).encode()).hexdigest()


@dataclass
class ProofLedger:
    entries: list[ProofLedgerEntry] = field(default_factory=list)
    _prev_hash: str = "0" * 64

    def record_apply(
        self,
        lf_before: pl.LazyFrame,
        lf_after: pl.LazyFrame,
        rule: CleanseRule,
        *,
        columns: list[str] | None = None,
    ) -> None:
        cols = columns or ([rule.column] if rule.column != "__all__" else lf_before.collect_schema().names())
        rows_b = lf_before.select(pl.len()).collect().item() or 0
        rows_a = lf_after.select(pl.len()).collect().item() or 0
        entry = ProofLedgerEntry(
            sequence=len(self.entries) + 1,
            rule_name=rule.name,
            column=rule.column,
            parameters=dict(rule.parameters),
            rows_before=rows_b,
            rows_after=rows_a,
            stats_before=_column_stats(lf_before, cols),
            stats_after=_column_stats(lf_after, cols),
            prev_hash=self._prev_hash,
        )
        entry.seal()
        self.entries.append(entry)
        self._prev_hash = entry.entry_hash

    @property
    def root_hash(self) -> str:
        return self._prev_hash if self.entries else "0" * 64

    def export(self, path: str | Path) -> None:
        payload = {
            "root_hash": self.root_hash,
            "entries": [e.__dict__ for e in self.entries],
        }
        Path(path).write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def verify(self) -> bool:
        prev = "0" * 64
        for entry in self.entries:
            if entry.prev_hash != prev:
                return False
            saved_hash = entry.entry_hash
            entry.entry_hash = ""
            entry.prev_hash = prev
            entry.seal()
            if entry.entry_hash != saved_hash:
                return False
            prev = saved_hash
        return True
