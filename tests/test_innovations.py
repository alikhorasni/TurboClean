from pathlib import Path

import polars as pl
from turboclean.cleaners import MissingCleaner, OutlierCleaner
from turboclean.fingerprint import SyndeticFingerprinter, load_fingerprint, save_fingerprint
from turboclean.plan_compiler import compile_cleansing_plan
from turboclean.proof_ledger import ProofLedger
from turboclean.syndetic_impute import SyndeticImputer


def test_syndetic_fingerprint_stable_digest(tmp_path: Path) -> None:
    csv = tmp_path / "d.csv"
    pl.DataFrame({"a": [1, 2, 3], "b": [1.0, None, 3.0]}).write_csv(csv)
    fp1 = SyndeticFingerprinter(pl.scan_csv(csv)).compute()
    fp2 = SyndeticFingerprinter(pl.scan_csv(csv)).compute()
    assert fp1.digest == fp2.digest
    assert len(fp1.digest) == 64


def test_fingerprint_compatibility() -> None:
    lf_a = pl.LazyFrame({"x": [1.0, 2.0, 3.0]})
    lf_b = pl.LazyFrame({"x": [1.0, 2.1, 3.0]})
    fa = SyndeticFingerprinter(lf_a).compute()
    fb = SyndeticFingerprinter(lf_b).compute()
    assert fa.compatibility(fb) > 0.9


def test_proof_ledger_chain() -> None:
    lf = pl.LazyFrame({"v": [1.0, None, 3.0]})
    ledger = ProofLedger()
    r1 = MissingCleaner("v", "mean")
    mid = r1.apply(lf)
    ledger.record_apply(lf, mid, r1)
    r2 = OutlierCleaner("v", "iqr")
    final = r2.apply(mid)
    ledger.record_apply(mid, final, r2)
    assert ledger.verify()
    assert ledger.root_hash != "0" * 64


def test_plan_compiler_partitions() -> None:
    rules = [MissingCleaner("v", "mean"), OutlierCleaner("v", "iqr")]
    plan = compile_cleansing_plan(rules)
    assert len(plan.fused_rules) == 2
    assert len(plan.deferred_rules) == 0


def test_syndetic_imputer_fills() -> None:
    lf = pl.LazyFrame(
        {
            "a": [1.0, None, 3.0, 4.0],
            "b": [10.0, 20.0, 30.0, 40.0],
        }
    )
    out = SyndeticImputer().apply(lf).collect()
    assert out["a"].null_count() == 0


def test_fingerprint_roundtrip(tmp_path: Path) -> None:
    path = tmp_path / "fp.json"
    lf = pl.LazyFrame({"c": [1, 2, 3]})
    fp = SyndeticFingerprinter(lf).compute()
    save_fingerprint(fp, path)
    loaded = load_fingerprint(path)
    assert loaded.digest == fp.digest
