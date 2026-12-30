# Architecture

TurboClean follows a layered, strategy‑based architecture.

## Layers

1. **IO Layer** (`io_adapter`) – Lazy scans and memory‑mapped reads, returning `polars.LazyFrame`.
2. **Profiling Layer** (`profiling`) – Single‑pass statistical profiling with distribution drift detection.
3. **Cleansing Layer** (`cleaners`) – A collection of `CleanseRule` objects, each implementing `apply`.
4. **Reporting Layer** (`reporting`) – Generates Markdown/JSON reports.
5. **Expectations Layer** (`expectations`) – YAML/JSON contracts validated via CLI `validate` or `clean --expectations`.
6. **Security Layer** (`security`) – Input size limits and output path checks for untrusted files.
7. **Semi-structured** (`unstructured`, `contrib`) – Text lines, PII redaction, JSON-in-cell, gallery rules.

Lazy plans are preferred; `write(streaming=True)` sinks without eager `collect()` where Polars supports it. See [memory_model.md](memory_model.md).

## Zero‑Copy Data Exchange

Because Polars and PyArrow share the same Arrow memory layout, converting between formats (e.g., Parquet → CSV) happens without copying data buffers – we simply pass Arrow tables or batches directly.
