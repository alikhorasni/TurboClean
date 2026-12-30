#!/usr/bin/env python3
"""Reproducible micro-benchmark: TurboClean auto-magic vs Pandas (same machine).

CI runs with TURBOCLEAN_BENCH_ROWS (default 200_000). Local runs may set 1_000_000+.
"""

from __future__ import annotations

import os
import sys
import tempfile
import time
from pathlib import Path

import polars as pl

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

ROWS = int(os.environ.get("TURBOCLEAN_BENCH_ROWS", "200_000"))


def _make_dirty_csv(path: Path, n: int) -> None:
    import numpy as np

    rng = np.arange(n, dtype=np.float64) * 1.5
    rng[np.arange(n) % 17 == 0] = np.nan
    rng[np.arange(n) % 91 == 0] = 10_000.0
    df = pl.DataFrame(
        {
            "id": np.arange(n) % 1000,
            "value": rng,
            "category": np.full(n, "  category  ", dtype=object),
        }
    )
    df.write_csv(path)


def _bench_turboclean_auto_magic(csv: Path, out: Path) -> float:
    from turboclean import DataPurityEngine

    t0 = time.perf_counter()
    engine = DataPurityEngine()
    engine.load(csv)
    engine.suggest_cleansing_rules()
    engine.clean()
    engine.write(out)
    return time.perf_counter() - t0


def _bench_turboclean_minimal(csv: Path, out: Path) -> float:
    from turboclean import DataPurityEngine
    from turboclean.cleaners import MissingCleaner, OutlierCleaner

    t0 = time.perf_counter()
    engine = DataPurityEngine()
    engine.load(csv)
    engine.clean(
        [
            MissingCleaner("value", strategy="drop"),
            OutlierCleaner("value", method="iqr"),
        ]
    )
    engine.write(out)
    return time.perf_counter() - t0


def _bench_pandas(csv: Path) -> float:
    import pandas as pd

    t0 = time.perf_counter()
    pdf = pd.read_csv(csv)
    pdf = pdf.dropna(subset=["value"])
    q1, q3 = pdf["value"].quantile([0.25, 0.75])
    iqr = q3 - q1
    low, high = q1 - 1.5 * iqr, q3 + 1.5 * iqr
    pdf["value"] = pdf["value"].clip(lower=low, upper=high)
    _ = pdf.shape
    return time.perf_counter() - t0


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        csv = tmp_path / "dirty.csv"
        out = tmp_path / "clean.parquet"
        _make_dirty_csv(csv, ROWS)

        out_magic = tmp_path / "clean_magic.parquet"
        magic_s = _bench_turboclean_auto_magic(csv, out_magic)
        minimal_s = _bench_turboclean_minimal(csv, out)
        pd_s = _bench_pandas(csv)
        minimal_ratio = pd_s / minimal_s if minimal_s > 0 else 0.0

        print(f"Rows: {ROWS:,}")
        print(f"TurboClean (auto-magic): {magic_s:.3f}s")
        print(f"TurboClean (minimal):    {minimal_s:.3f}s")
        print(f"Pandas (manual):         {pd_s:.3f}s")
        print(f"Minimal speedup:         {minimal_ratio:.2f}x (pandas / turboclean)")

        min_ratio = float(os.environ.get("TURBOCLEAN_BENCH_MIN_SPEEDUP", "0.8"))
        if min_ratio > 0 and minimal_ratio < min_ratio:
            print(
                f"FAIL: expected minimal speedup >= {min_ratio}x, got {minimal_ratio:.2f}x",
                file=sys.stderr,
            )
            return 1
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
