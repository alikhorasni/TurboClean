# Invention disclosure — TurboClean syndetic cleansing (draft for patent counsel)

**Confidential — for attorney review. This is not legal advice.**

## Title

*Systems and Methods for Syndetic Data Fingerprinting, Compiled Cleansing Plans, and Merkle-Linked Transformation Proofs for Tabular and Semi-Structured Datasets*

## Technical field

Data quality, ETL, regulatory audit, machine-learning data preparation.

## Background

Existing tools either (a) profile entire datasets into heavyweight reports, (b) validate row-level expectations, or (c) apply sequential transformations without cryptographic linkage between steps. None combine: lightweight lineage fingerprints, fused lazy execution planning, explainable cross-column imputation graphs, and hash-chained audit proofs in one offline library.

## Summary of invention

### Claim family A — Syndetic fingerprint

A computer-implemented method comprising:

1. Scanning a lazy tabular dataset to obtain per-column statistics including null entropy, cardinality band, statistical moments, early/late segment drift metric, and semantic hash of column identifier.
2. For string columns, sampling cells to detect embedded JSON/XML structure density and encoding a structure token.
3. Producing a dataset digest as a cryptographic hash over canonical serialization of said statistics.
4. Computing a compatibility score between digests of two datasets without comparing raw rows.

### Claim family B — TC-Plan compiler

Partitioning cleansing rules into a fused subset expressible as nested deferred aggregate expressions on a lazy execution engine and a deferred subset requiring materialization; applying fused rules prior to deferred rules to minimize full-dataset collects.

### Claim family C — Proof ledger

After each cleansing rule application, recording row-count delta and column-level distinct/null statistics together with rule parameters; chaining entries by including the previous entry hash in the preimage of the next entry hash, thereby forming a Merkle-style tamper-evident log.

### Claim family D — Syndetic imputation graph

On a sample of numeric columns, constructing correlation edges above a threshold; for each target column with missing values, imputing using a donor column multiplied by a ratio of target mean to donor mean derived from the sample.

## Enabling disclosure (code references)

| Component | Implementation |
|-----------|----------------|
| Fingerprint | `src/turboclean/fingerprint.py` |
| Plan compiler | `src/turboclean/plan_compiler.py` |
| Proof ledger | `src/turboclean/proof_ledger.py` |
| Syndetic imputer | `src/turboclean/syndetic_impute.py` |

## Prior art search keywords

Data fingerprinting, probabilistic sketches, data lineage, Merkle audit log ETL, lazy query plan fusion, multivariate imputation correlation.

## Inventor / applicant

To be completed by maintainer before filing.

## Note on patentability

Granting and geographic scope depend on jurisdiction and prior art. TurboClean publishes this stack as open source (MIT) while documenting novelty for counsel to assess provisional filing strategy.