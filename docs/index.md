# TurboClean Documentation

**Lazy data cleansing, profiling, and validation on Polars + Arrow.**

TurboClean profiles messy tables, applies extensible cleaning rules, validates YAML expectations, and streams results to Parquet/CSV/NDJSON when possible.

## Key features

- **Auto-magic cleaning** — heuristic rules from one pass of profiling
- **Distribution drift hints** — early vs late segment comparison on numeric columns
- **Lazy I/O** — scan CSV/Parquet/NDJSON; [memory model](memory_model.md)
- **Expectations** — `turboclean validate … -e expectations.yaml`
- **Gallery rules** — FinTech, GPS, PII, JSON ([rule gallery](rule-gallery.md))
- **Rich CLI** — `clean`, `profile`, `validate`

## More docs

- [Architecture](architecture.md)
- [Memory model](memory_model.md)
- [Rule gallery](rule-gallery.md)
- [Contributing](contributing.md)
- [Terminal demo](demo.md)
- [OSS launch checklist](launch-checklist.md)
- [Security policy](../SECURITY.md)