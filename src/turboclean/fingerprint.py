"""Syndetic data fingerprinting — probabilistic lineage & compatibility without full scans."""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass, field

import polars as pl

from .utils import benchmark


def _semantic_name_hash(name: str) -> str:
    tokens = "".join(ch.lower() if ch.isalnum() else " " for ch in name).split()
    canonical = "|".join(tokens)
    return hashlib.sha256(canonical.encode()).hexdigest()[:16]


def _null_entropy(null_ratio: float) -> float:
    if null_ratio <= 0.0 or null_ratio >= 1.0:
        return 0.0
    p, q = null_ratio, 1.0 - null_ratio
    return -(p * math.log2(p) + q * math.log2(q))


def _cardinality_band(n_unique: int, n_rows: int) -> int:
    if n_rows == 0:
        return 0
    ratio = n_unique / n_rows
    if ratio > 0.95:
        return 5  # near-unique
    if ratio > 0.5:
        return 4
    if ratio > 0.1:
        return 3
    if n_unique > 50:
        return 2
    if n_unique > 1:
        return 1
    return 0


@dataclass
class ColumnFingerprint:
    name: str
    dtype: str
    null_entropy: float
    cardinality_band: int
    moment_vector: list[float | None]
    drift_quantile: float | None
    name_semantic_hash: str
    structure_token: str | None = None

    def to_vector(self) -> list[float]:
        moments = [m if m is not None else 0.0 for m in self.moment_vector]
        while len(moments) < 4:
            moments.append(0.0)
        return [
            self.null_entropy,
            float(self.cardinality_band),
            moments[0],
            moments[1],
            moments[2],
            moments[3],
            self.drift_quantile or 0.0,
        ]


@dataclass
class SyndeticFingerprint:
    """Dataset-level fingerprint for lineage matching and tamper-evident metadata."""

    row_band: str
    column_order: list[str]
    columns: dict[str, ColumnFingerprint] = field(default_factory=dict)
    digest: str = ""

    @benchmark
    def finalize(self) -> SyndeticFingerprint:
        payload = {
            "row_band": self.row_band,
            "columns": {
                name: {
                    "dtype": fp.dtype,
                    "null_entropy": fp.null_entropy,
                    "cardinality_band": fp.cardinality_band,
                    "moments": fp.moment_vector,
                    "drift": fp.drift_quantile,
                    "semantic": fp.name_semantic_hash,
                    "structure": fp.structure_token,
                }
                for name, fp in sorted(self.columns.items())
            },
        }
        canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
        self.digest = hashlib.sha256(canonical.encode()).hexdigest()
        return self

    def compatibility(self, other: SyndeticFingerprint) -> float:
        """Similarity in [0, 1] — same schema lineage, comparable distributions."""
        if set(self.columns) != set(other.columns):
            overlap = set(self.columns) & set(other.columns)
            if not overlap:
                return 0.0
            schema_factor = len(overlap) / max(len(self.columns), len(other.columns))
        else:
            schema_factor = 1.0
            overlap = set(self.columns)

        sims: list[float] = []
        for name in overlap:
            va = self.columns[name].to_vector()
            vb = other.columns[name].to_vector()
            denom = math.sqrt(sum(a * a for a in va)) * math.sqrt(sum(b * b for b in vb))
            if denom == 0:
                continue
            sims.append(sum(a * b for a, b in zip(va, vb)) / denom)

        if not sims:
            return 0.0
        return schema_factor * (sum(sims) / len(sims))


class SyndeticFingerprinter:
    """One-pass lazy fingerprinting with optional embedded-structure tokens on strings."""

    def __init__(self, lf: pl.LazyFrame, *, structure_sample: int = 500) -> None:
        self._lf = lf
        self._structure_sample = structure_sample

    @benchmark
    def compute(self) -> SyndeticFingerprint:
        n_rows = self._lf.select(pl.len()).collect().item() or 0
        row_band = _row_count_band(n_rows)
        schema = self._lf.collect_schema()
        names = schema.names()

        aggs: list[pl.Expr] = []
        for col in names:
            aggs.append(pl.col(col).null_count().alias(f"__nnull_{col}"))
            aggs.append(pl.col(col).n_unique().alias(f"__nuniq_{col}"))
            dt = schema[col]
            if dt in (pl.Int64, pl.Int32, pl.Float64, pl.Float32):
                aggs.extend([
                    pl.col(col).mean().alias(f"__mean_{col}"),
                    pl.col(col).std().alias(f"__std_{col}"),
                    pl.col(col).skew().alias(f"__skew_{col}"),
                    pl.col(col).kurtosis().alias(f"__kurt_{col}"),
                ])

        stats = self._lf.select(aggs).collect().to_dicts()[0]
        drift = _segment_drift(self._lf, names, schema, n_rows)

        fp = SyndeticFingerprint(row_band=row_band, column_order=names)
        for col in names:
            nulls = stats.get(f"__nnull_{col}", 0)
            null_ratio = nulls / n_rows if n_rows else 0.0
            n_uniq = stats.get(f"__nuniq_{col}", 0)
            dtype = str(schema[col])
            moments: list[float | None] = [
                stats.get(f"__mean_{col}"),
                stats.get(f"__std_{col}"),
                stats.get(f"__skew_{col}"),
                stats.get(f"__kurt_{col}"),
            ]
            if stats.get(f"__mean_{col}") is None:
                moments = [None, None, None, None]

            structure_token = None
            if schema[col] in (pl.Utf8, pl.String):
                structure_token = _embedded_structure_token(self._lf, col, self._structure_sample)

            fp.columns[col] = ColumnFingerprint(
                name=col,
                dtype=dtype,
                null_entropy=_null_entropy(null_ratio),
                cardinality_band=_cardinality_band(n_uniq, n_rows),
                moment_vector=moments,
                drift_quantile=drift.get(col),
                name_semantic_hash=_semantic_name_hash(col),
                structure_token=structure_token,
            )
        fp.finalize()
        return fp


def _row_count_band(n: int) -> str:
    if n < 1_000:
        return "lt1k"
    if n < 1_000_000:
        return "lt1m"
    if n < 1_000_000_000:
        return "lt1b"
    return "gte1b"


def _segment_drift(
    lf: pl.LazyFrame, columns: list[str], schema: pl.Schema, n_rows: int
) -> dict[str, float | None]:
    if n_rows < 100:
        return {c: None for c in columns}
    half = n_rows // 2
    numeric = [
        c
        for c in columns
        if schema[c] in (pl.Int64, pl.Int32, pl.Float64, pl.Float32)
    ]
    out: dict[str, float | None] = {c: None for c in columns}
    early = lf.slice(0, half)
    late = lf.slice(half, n_rows - half)
    for col in numeric:
        em = early.select(pl.col(col).mean()).collect().item()
        lm = late.select(pl.col(col).mean()).collect().item()
        if em is None or lm is None:
            continue
        denom = abs(em) + abs(lm) + 1e-9
        out[col] = round(min(1.0, abs(em - lm) / denom), 3)
    return out


def _embedded_structure_token(lf: pl.LazyFrame, col: str, sample: int) -> str | None:
    """Detect JSON/XML-like payloads in string cells without parsing full file."""
    vals = (
        lf.select(pl.col(col).drop_nulls().limit(sample))
        .collect()
        .to_series()
        .to_list()
    )
    json_hits = 0
    xml_hits = 0
    for v in vals:
        if not isinstance(v, str) or len(v) < 2:
            continue
        s = v.strip()
        if s.startswith("{") and "}" in s:
            json_hits += 1
        if s.startswith("<") and ">" in s:
            xml_hits += 1
    if json_hits == 0 and xml_hits == 0:
        return None
    dominant = "json" if json_hits >= xml_hits else "xml"
    density = (json_hits + xml_hits) / max(len(vals), 1)
    return f"{dominant}:{density:.2f}"


def save_fingerprint(fp: SyndeticFingerprint, path: str) -> None:
    data = {
        "digest": fp.digest,
        "row_band": fp.row_band,
        "column_order": fp.column_order,
        "columns": {k: v.__dict__ for k, v in fp.columns.items()},
    }
    from pathlib import Path

    Path(path).write_text(json.dumps(data, indent=2), encoding="utf-8")


def load_fingerprint(path: str) -> SyndeticFingerprint:
    from pathlib import Path

    data = json.loads(Path(path).read_text(encoding="utf-8"))
    fp = SyndeticFingerprint(
        row_band=data["row_band"],
        column_order=data["column_order"],
    )
    for name, raw in data["columns"].items():
        fp.columns[name] = ColumnFingerprint(**raw)
    fp.digest = data["digest"]
    return fp
