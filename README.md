# TurboClean — ffmpeg-style cleansing for messy data

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![CI](https://github.com/alikhorasni/TurboClean/actions/workflows/ci.yml/badge.svg)](https://github.com/alikhorasni/TurboClean/actions/workflows/ci.yml)

<p align="center">
  <img src="docs/logo.png" width="300" alt="TurboClean Logo"/>
</p>

**One CLI to profile, clean, and validate structured (and growing semi-structured) datasets — lazy Polars execution, extensible rules, offline-friendly.**

> **Hook:** *ffmpeg for messy data* — `turboclean clean dirty.csv clean.parquet --auto-magic`

---

## Why TurboClean?

Data teams still spend most of their time fixing bad CSVs, drifted columns, and schema surprises. TurboClean focuses on:

| Capability | What you get |
|------------|----------------|
| **Auto-magic** | Profiles columns and applies heuristics (nulls, outliers, text, dates, dedup sample) |
| **CLI + library** | Same engine in Python or your shell |
| **Expectations** | YAML/JSON contracts: `turboclean validate data.csv -e expectations.yaml` |
| **Gallery rules** | FinTech, GPS, PII redaction, JSON-in-cell — see [Rule gallery](docs/rule-gallery.md) |
| **Large files** | Lazy scans + streaming sinks (Parquet/CSV/NDJSON) — see [Memory model](docs/memory_model.md) |

TurboClean builds on **Polars** and **Apache Arrow**. It does not replace your warehouse — it makes files trustworthy before they land there.

---

## Quick start

```bash
pip install turboclean
```

```bash
turboclean clean dirty.csv clean.parquet --auto-magic
turboclean profile messy.csv --output report.md
turboclean validate data.csv --expectations example/expectations.yaml
```

```python
from turboclean import DataPurityEngine

(
    DataPurityEngine()
    .load("dirty.csv")
    .suggest_cleansing_rules()
    .clean()
    .write("clean.parquet")
)
```

---

## Benchmarks (reproducible)

On your machine:

```bash
pip install ".[dev,all]"
TURBOCLEAN_BENCH_ROWS=200000 python3 benchmarks/vs_pandas.py
```

CI runs the same script on pull requests. We publish **relative speedup vs pandas** on synthetic CSV, not unaudited 50 GB claims. For huge files, use Parquet + streaming `write()` as documented in [Memory model](docs/memory_model.md).

---

## Security & adversarial inputs

Untrusted files are common. TurboClean includes:

- Output path traversal protection (rejects `..` path segments)
- File size / column / row-estimate limits
- Gzip expansion-ratio heuristic
- Regression tests for ragged CSV, Zalgo text, and oversize policy

Details: [SECURITY.md](SECURITY.md)

---

## Patent-grade innovations (v0.5)

- **Syndetic fingerprint** — lineage compatibility without sharing raw data (`turboclean fingerprint …`)
- **TC-Plan compiler** — fuse lazy-safe rules (`--compile`)
- **Merkle proof ledger** — tamper-evident audit trail (`--proof audit.json`)
- **Syndetic imputation** — cross-column graph imputation (auto-magic, no ML)

Technical brief: [docs/innovation.md](docs/innovation.md) · Invention disclosure for counsel: [docs/patent-disclosure.md](docs/patent-disclosure.md)

---

## Semi-structured & text

- **`.txt` line files** → tabular `line` + `source_file` columns
- **`pii_redact` / `json_extract` rules** in YAML configs
- Plain-text normalization via existing `TextNormalizer`

Roadmap items (documents, optional LLM plugins) stay **opt-in** — see [Architecture](docs/architecture.md).

---

## Integrations

TurboClean is a **library** — wire it into Airflow/Prefect/Dagster with a `bash` or `PythonOperator` task calling `turboclean clean ...`. No separate orchestration plugin is required.

---

## Community

- **Issues & features:** [github.com/alikhorasni/TurboClean/issues](https://github.com/alikhorasni/TurboClean/issues)
- **Launch / topics / demo:** [Launch checklist](docs/launch-checklist.md) · [Terminal demo](docs/demo.md)
- **Telegram:** [@TheBraine](https://t.me/TheBraine)

---

## License

MIT — see [LICENSE](LICENSE).