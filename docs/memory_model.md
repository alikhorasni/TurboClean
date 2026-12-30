# Memory model

TurboClean targets **bounded memory** for large **scanned** inputs by keeping data in a `polars.LazyFrame` until execution.

## What stays lazy

- **Read path:** `scan_csv`, `scan_parquet`, and `scan_ndjson` do not load the full file into RAM.
- **Many cleaners:** Missing-value and outlier rules use Polars expressions (single fused plan where the optimizer allows).
- **Write path:** `DataPurityEngine.write(..., streaming=True)` (default) uses `sink_parquet`, `sink_csv`, or `sink_ndjson` without an eager `collect()` first.

## What materializes

- **`collect()`** — full dataset in memory.
- **`suggest_cleansing_rules()`** — runs aggregations (and bounded duplicate sampling) over the lazy frame.
- **Category cleaning / JSON field extractors** — may `collect()` for value frequencies or JSON parsing.
- **Excel / SQL connectors** — eager reads via pandas today.

## Practical guidance

| Scenario | Recommendation |
|----------|----------------|
| 100+ GB Parquet | Prefer Parquet input + `sink_parquet` output; avoid repeated `collect()`. |
| Untrusted CSV | Rely on `security` limits; profile with `--limit` in exploration. |
| ML custom rules | Collect only the columns you need inside `CleanseRule.apply()`. |

## Duplicate detection

`DynamicProfiler` estimates duplicates on the **first 50,000 rows** by default to avoid a full-table scan during auto-magic.