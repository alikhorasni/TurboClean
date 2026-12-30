"""Cross-column syndetic imputation without ML models — correlation graph from sample."""

from __future__ import annotations

from dataclasses import dataclass

import polars as pl

from .contracts import CleanseRule


@dataclass
class _ImputeEdge:
    target: str
    donor: str
    scale: float


class SyndeticImputer(CleanseRule):
    """Fill null numerics using the strongest correlated donor column (sample-derived graph)."""

    name = "syndetic_imputer"

    def __init__(
        self,
        columns: list[str] | None = None,
        sample_size: int = 20_000,
        min_correlation: float = 0.35,
    ) -> None:
        self.column = "__all__"
        self.columns = columns
        self.sample_size = sample_size
        self.min_correlation = min_correlation
        self.parameters = {
            "columns": columns,
            "sample_size": sample_size,
            "min_correlation": min_correlation,
        }

    def apply(self, lf: pl.LazyFrame) -> pl.LazyFrame:
        sample = lf.limit(self.sample_size).collect()
        numeric = [
            c
            for c, dt in zip(sample.columns, sample.dtypes)
            if dt in (pl.Float64, pl.Float32, pl.Int64, pl.Int32)
            and (self.columns is None or c in self.columns)
        ]
        if len(numeric) < 2:
            return lf

        edges = _build_imputation_graph(sample, numeric, self.min_correlation)
        exprs: list[pl.Expr] = []
        for col in numeric:
            if sample[col].null_count() == 0:
                continue
            edge = edges.get(col)
            if edge is None:
                exprs.append(pl.col(col).fill_null(pl.col(col).mean()).alias(col))
            else:
                donor = pl.col(edge.donor)
                exprs.append(pl.col(col).fill_null(donor * edge.scale).alias(col))
        if not exprs:
            return lf
        return lf.with_columns(exprs)


def _build_imputation_graph(
    df: pl.DataFrame, columns: list[str], min_corr: float
) -> dict[str, _ImputeEdge]:
    import numpy as np

    mat = df.select(columns).to_numpy()
    if mat.shape[0] < 2:
        return {}
    cm = np.corrcoef(mat.T)
    idx = {c: i for i, c in enumerate(columns)}
    edges: dict[str, _ImputeEdge] = {}
    for target in columns:
        best_donor: str | None = None
        best_r = 0.0
        for donor in columns:
            if donor == target:
                continue
            r = abs(float(cm[idx[target], idx[donor]]))
            if r > best_r and r >= min_corr:
                best_r = r
                best_donor = donor
        if best_donor is None:
            continue
        t_mean = df[target].mean()
        d_mean = df[best_donor].mean()
        if d_mean is None or d_mean == 0 or t_mean is None:
            scale = 1.0
        else:
            scale = float(t_mean) / float(d_mean)
        edges[target] = _ImputeEdge(target=target, donor=best_donor, scale=scale)
    return edges
