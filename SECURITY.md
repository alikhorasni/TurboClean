# Security Policy

## Supported versions

| Version | Supported |
|---------|-----------|
| 0.4.x   | Yes       |
| < 0.4   | No        |

## Reporting a vulnerability

Please report security issues privately:

- Open a **GitHub Security Advisory** on [alikhorasni/TurboClean](https://github.com/alikhorasni/TurboClean/security/advisories/new), or
- Email the maintainer via the contact on the PyPI package page.

Do not open public issues for exploitable vulnerabilities.

## Threat model

TurboClean is designed to process **untrusted tabular files** locally (CSV, JSON lines, Parquet, plain-text lines). The library:

- Rejects path traversal in default output paths (writes must stay under the process working directory unless explicitly relaxed).
- Enforces configurable file-size and column-count limits.
- Applies a gzip expansion-ratio heuristic for `.gz` inputs.

TurboClean is **not** a sandbox. Running `--auto-magic` on hostile data still consumes CPU and disk; use quotas and containers in multi-tenant environments.

## Hardening recommendations

- Run cleansing in CI with `--expectations` contracts before promoting datasets.
- Set conservative `max_file_bytes` when wrapping `DataPurityEngine.load()`.
- Keep Polars/PyArrow updated for parser security fixes.