from pathlib import Path

import polars as pl
from turboclean.expectations import ExpectationSuite, validate_expectations


def test_expectations_pass(tmp_path: Path) -> None:
    csv = tmp_path / "data.csv"
    pl.DataFrame({"id": [1, 2, 3], "value": [1.0, 2.0, 3.0]}).write_csv(csv)
    suite = ExpectationSuite.from_mapping(
        {
            "expectations": [
                {"column": "id", "unique": True},
                {"column": "value", "min": 0, "max": 10},
            ]
        }
    )
    lf = pl.scan_csv(csv)
    assert validate_expectations(lf, suite) == []


def test_expectations_violation(tmp_path: Path) -> None:
    csv = tmp_path / "data.csv"
    pl.DataFrame({"id": [1, 1, 2]}).write_csv(csv)
    suite = ExpectationSuite.from_mapping(
        {"expectations": [{"column": "id", "unique": True}]}
    )
    violations = validate_expectations(pl.scan_csv(csv), suite)
    assert len(violations) == 1
    assert violations[0].rule == "unique"
