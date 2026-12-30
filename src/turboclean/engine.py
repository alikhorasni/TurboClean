from __future__ import annotations

from pathlib import Path
from typing import Any, cast

import polars as pl
import pyarrow as pa

from .contracts import CleanseRule, Connector, DataProfile, FileFormat
from .exceptions import EmptyDatasetError
from .io_adapter import IOAdapter
from .fingerprint import SyndeticFingerprint
from .proof_ledger import ProofLedger
from .security import ensure_readable_file, resolve_output_path
from .utils import benchmark


class DataPurityEngine:
    """Core engine for intelligent data screening, cleaning, and quality improvement."""

    def __init__(self) -> None:
        self._lf: pl.LazyFrame | None = None
        self._schema: pa.Schema | None = None
        self._profile: DataProfile | None = None
        self._rules: list[CleanseRule] = []

    @benchmark
    def load(
        self,
        source: str | Path | Connector,
        format: FileFormat | None = None,
        lazy: bool = True,
        **kwargs: Any,
    ) -> DataPurityEngine:
        if not lazy:
            raise ValueError("TurboClean core only supports lazy=True")

        if isinstance(source, str | Path):
            ensure_readable_file(
                source,
                max_bytes=kwargs.pop("max_file_bytes", None) or 50 * 1024**3,
            )

        if format == FileFormat.CSV or (format is None and str(source).endswith(".csv")):
            kwargs.setdefault("truncate_ragged_lines", True)

        self._lf = IOAdapter.read_lazyframe(source, format, **kwargs)
        if not self._lf.collect_schema().names():
            raise EmptyDatasetError("The dataset has no columns.")

        schema = self._lf.collect_schema()
        for col_name, dtype in zip(schema.names(), schema.dtypes()):
            if dtype in (pl.String, pl.Utf8):
                self._lf = self._lf.with_columns(
                    pl.when(pl.col(col_name) == "")
                    .then(None)
                    .otherwise(pl.col(col_name))
                    .alias(col_name)
                )
        return self

    @benchmark
    def infer_schema(self, sample_size: int = 10_000) -> pa.Schema:
        if self._lf is None:
            raise RuntimeError("No data loaded. Call load() first.")
        sample = self._lf.limit(sample_size).collect()
        self._schema = sample.to_arrow().schema
        return self._schema

    @benchmark
    def suggest_cleansing_rules(self) -> DataPurityEngine:
        if self._lf is None:
            raise RuntimeError("No data loaded. Call load() first.")
        from .profiling import DynamicProfiler

        profiler = DynamicProfiler(self._lf)
        self._profile = profiler.generate_profile()
        rules: list[CleanseRule] = []
        for cprof in self._profile.column_profiles.values():
            rules.extend(cprof.suggested_rules)
        self._rules = rules
        return self

    @benchmark
    def apply_profile(self, profile: DataProfile, in_place: bool = False) -> DataPurityEngine:
        self._profile = profile
        return self

    @benchmark
    def clean(
        self,
        rules: list[CleanseRule] | None = None,
        *,
        compiled: bool = False,
        ledger: ProofLedger | None = None,
    ) -> DataPurityEngine:
        if self._lf is None:
            raise RuntimeError("No data loaded. Call load() first.")
        apply_rules = rules or self._rules
        if compiled:
            from .plan_compiler import compile_cleansing_plan

            plan = compile_cleansing_plan(apply_rules)
            ordered = plan.fused_rules + plan.deferred_rules
        else:
            ordered = apply_rules

        for rule in ordered:
            before = self._lf
            self._lf = rule.apply(self._lf)
            if ledger is not None and before is not None and self._lf is not None:
                ledger.record_apply(before, self._lf, rule)
        return self

    def fingerprint(self) -> SyndeticFingerprint:
        if self._lf is None:
            raise RuntimeError("No data loaded. Call load() first.")
        from .fingerprint import SyndeticFingerprinter

        return cast(SyndeticFingerprint, SyndeticFingerprinter(self._lf).compute())

    def pipe(self, rule: CleanseRule) -> DataPurityEngine:
        """Apply a single cleansing rule and return self for method chaining."""
        if self._lf is None:
            raise RuntimeError("No data loaded. Call load() first.")
        self._lf = rule.apply(self._lf)
        return self

    def collect(self) -> pl.DataFrame:
        if self._lf is None:
            raise RuntimeError("No data loaded. Call load() first.")
        return self._lf.collect()

    def write(
        self,
        destination: str | Path,
        format: FileFormat | None = None,
        *,
        restrict_to_cwd: bool = False,
        streaming: bool = True,
    ) -> None:
        if self._lf is None:
            pl.DataFrame().write_csv(resolve_output_path(destination))
            return

        dest = resolve_output_path(destination, restrict_to_cwd=restrict_to_cwd)
        dest.parent.mkdir(parents=True, exist_ok=True)

        if format is None:
            ext = dest.suffix.lower()
            format = {
                ".csv": FileFormat.CSV,
                ".tsv": FileFormat.CSV,
                ".json": FileFormat.JSON,
                ".ndjson": FileFormat.JSON,
                ".parquet": FileFormat.PARQUET,
            }.get(ext)
            if format is None:
                raise ValueError(
                    f"Cannot infer output format from extension '{ext}'. "
                    f"Please specify `format` explicitly."
                )

        lf = self._lf
        if streaming:
            if format == FileFormat.PARQUET:
                lf.sink_parquet(dest)
                return
            if format == FileFormat.CSV:
                lf.sink_csv(dest)
                return
            if format == FileFormat.JSON:
                lf.sink_ndjson(dest)
                return

        df = lf.collect()
        if format == FileFormat.PARQUET:
            df.write_parquet(dest)
        elif format == FileFormat.CSV:
            df.write_csv(dest)
        elif format == FileFormat.JSON:
            df.write_ndjson(dest)
        else:
            raise ValueError(f"Unsupported output format: {format}")
