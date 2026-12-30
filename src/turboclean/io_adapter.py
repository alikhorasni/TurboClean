from __future__ import annotations

import mmap
from pathlib import Path
from typing import Any

import polars as pl
import pyarrow.parquet as pq

from .contracts import Connector, FileFormat
from .security import ensure_column_count, ensure_estimated_rows, gzip_ratio_warn


class IOAdapter:
    """Optimised I/O adapter with lazy scanning and row count estimation."""

    @staticmethod
    def read_lazyframe(
        source: str | Path | Connector,
        fmt: FileFormat | None = None,
        **kwargs: Any,
    ) -> pl.LazyFrame:
        if isinstance(source, Connector):
            return IOAdapter._read_sql(source, **kwargs)
        path = Path(source)
        gzip_ratio_warn(path)
        if path.suffix.lower() == ".txt":
            from .unstructured import scan_text_lines

            return IOAdapter._apply_scan_limits(path, fmt or FileFormat.CSV, scan_text_lines([path]))

        fmt = fmt or IOAdapter._detect_format(path)

        if fmt == FileFormat.PARQUET:
            lf = pl.scan_parquet(path, **kwargs)
        elif fmt == FileFormat.CSV:
            lf = pl.scan_csv(path, **kwargs)
        elif fmt == FileFormat.JSON:
            lf = pl.scan_ndjson(path, **kwargs)
        else:
            lf = IOAdapter._read_eager(path, fmt).lazy()

        return IOAdapter._apply_scan_limits(path, fmt, lf)

    @staticmethod
    def _apply_scan_limits(path: Path, fmt: FileFormat, lf: pl.LazyFrame) -> pl.LazyFrame:
        ensure_column_count(lf.collect_schema().names())
        est = IOAdapter.estimate_row_count(path, fmt)
        if est > 0:
            ensure_estimated_rows(est)
        return lf

    @staticmethod
    def estimate_row_count(
        source: str | Path | Connector, fmt: FileFormat | None = None
    ) -> int:
        """Estimate row count without full scan (best effort)."""
        if isinstance(source, Connector):
            return 0
        path = Path(source)
        fmt = fmt or IOAdapter._detect_format(path)
        if fmt == FileFormat.PARQUET:
            with path.open("rb") as f:
                return int(pq.ParquetFile(f).metadata.num_rows)
        elif fmt == FileFormat.CSV:
            with path.open("rb") as f:
                mm = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
                try:
                    return mm[:].count(b"\n")
                finally:
                    mm.close()
        return 0

    @staticmethod
    def _detect_format(path: Path) -> FileFormat:
        ext = path.suffix.lower()
        return {
            ".csv": FileFormat.CSV,
            ".tsv": FileFormat.CSV,
            ".json": FileFormat.JSON,
            ".parquet": FileFormat.PARQUET,
            ".avro": FileFormat.AVRO,
            ".xlsx": FileFormat.EXCEL,
            ".xml": FileFormat.XML,
        }.get(ext, FileFormat.CSV)

    @staticmethod
    def _read_eager(path: Path, fmt: FileFormat) -> pl.DataFrame:
        if fmt == FileFormat.EXCEL:
            import pandas as pd
            return pl.from_pandas(pd.read_excel(path))
        raise NotImplementedError(f"Eager reader for {fmt} not yet implemented")

    @staticmethod
    def _read_sql(connector: Connector, **kwargs: Any) -> pl.LazyFrame:
        import pandas as pd
        query = kwargs.get("query", "SELECT * FROM table")
        engine = connector
        pdf = pd.read_sql(query, engine)
        return pl.from_pandas(pdf).lazy()
