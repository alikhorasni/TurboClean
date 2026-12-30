# Contributing

We welcome contributions! Here is how you can help.

## Development Setup

1. Clone the repo
2. `pip install -e ".[dev,all]"`
3. `pre-commit install`

## Running Tests
```bash
make test
```

## Benchmarks

```bash
TURBOCLEAN_BENCH_ROWS=200000 python3 benchmarks/vs_pandas.py
```

## Gallery rules

Add focused `CleanseRule` implementations under `src/turboclean/contrib/` with tests and a snippet in [rule-gallery.md](rule-gallery.md).

Enable **GitHub Discussions** on the repository for Q&A (see [launch-checklist.md](launch-checklist.md)).
