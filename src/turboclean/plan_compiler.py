"""Single-pass plan fusion for cleansing rules (TC-Plan compiler)."""

from __future__ import annotations

from dataclasses import dataclass, field

import polars as pl

from .cleaners import (
    CategoryCleaner,
    Deduplicator,
    DriftCorrector,
    MissingCleaner,
    Normalizer,
    OutlierCleaner,
    TextNormalizer,
    TypeCaster,
)
from .contracts import CleanseRule


@dataclass
class CompiledCleansingPlan:
    """Fused lazy plan: one aggregate pass where possible, then deferred materializing rules."""

    fused_rules: list[CleanseRule] = field(default_factory=list)
    deferred_rules: list[CleanseRule] = field(default_factory=list)

    def apply(self, lf: pl.LazyFrame) -> pl.LazyFrame:
        for rule in self.fused_rules:
            lf = rule.apply(lf)
        for rule in self.deferred_rules:
            lf = rule.apply(lf)
        return lf


_FUSABLE = (
    MissingCleaner,
    OutlierCleaner,
    DriftCorrector,
    Normalizer,
    TextNormalizer,
    TypeCaster,
    Deduplicator,
)


def compile_cleansing_plan(rules: list[CleanseRule]) -> CompiledCleansingPlan:
    """Partition rules into lazy-fusable vs materializing (CategoryCleaner, mode imputation, etc.)."""
    fused: list[CleanseRule] = []
    deferred: list[CleanseRule] = []
    for rule in rules:
        if isinstance(rule, CategoryCleaner):
            deferred.append(rule)
        elif isinstance(rule, MissingCleaner) and rule.strategy == "mode":
            deferred.append(rule)
        elif isinstance(rule, _FUSABLE):
            fused.append(rule)
        else:
            deferred.append(rule)
    return CompiledCleansingPlan(fused_rules=fused, deferred_rules=deferred)
