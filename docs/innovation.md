# TurboClean innovation stack (v0.5+)

TurboClean adds three patent-candidate subsystems aimed at problems no mainstream cleaner solves in one product:

## 1. Syndetic fingerprinting (`fingerprint.py`)

**Problem:** Proving that two datasets share lineage or detecting silent schema/distribution drift without shipping full data or re-scanning terabytes.

**Method:** Per-column vectors combining null entropy, cardinality band, moment vector, segmented drift quantile, semantic name hash, and optional embedded-structure token (JSON/XML density in strings). A SHA-256 digest over canonical JSON yields a **dataset fingerprint**; `compatibility()` scores lineage match in `[0, 1]`.

**Differentiator vs industry:** Great Expectations / Soda validate rules row-by-row; ydata-profiling produces heavy HTML reports. TurboClean fingerprints are **small, deterministic sidecars** suitable for CI and cross-border metadata exchange.

CLI: `turboclean fingerprint data.parquet -o meta.tc.json --baseline golden.tc.json`

## 2. TC-Plan compiler + proof ledger

**TC-Plan (`plan_compiler.py`):** Partitions rules into lazy-fusable vs materializing passes — reducing redundant full scans.

**Proof ledger (`proof_ledger.py`):** Merkle-chained entries after each rule: row counts, per-column null/nunique stats, rule parameters. Regulators and ML ops teams get a **tamper-evident audit trail** without external services.

CLI: `turboclean clean dirty.csv clean.parquet --auto-magic --compile --proof audit.json`

## 3. Syndetic cross-column imputation (`syndetic_impute.py`)

**Problem:** Column-wise mean imputation destroys correlation structure used in risk/fraud models.

**Method:** On a bounded sample, build an imputation graph: each numeric column with nulls selects the highest correlated donor column and applies a scale factor derived from sample means — **no neural network**, fully explainable.

Auto-magic activates when ≥2 numeric columns have missing values.

---

See [patent-disclosure.md](patent-disclosure.md) for a formal invention summary (for counsel; not legal advice).