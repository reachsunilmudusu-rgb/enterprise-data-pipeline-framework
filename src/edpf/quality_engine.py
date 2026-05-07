from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import pandas as pd

from .config import QualityConfig
from .exceptions import QualityCheckError


@dataclass
class ColumnQualityMetrics:
    column: str
    null_count: int
    null_rate: float
    unique_count: int
    unique_rate: float
    min_value: Any
    max_value: Any
    sample_values: list[Any]


@dataclass
class QualityReport:
    total_rows: int
    total_columns: int
    completeness_score: float
    uniqueness_score: float
    validity_score: float
    overall_quality_score: float
    duplicate_row_count: int
    duplicate_row_rate: float
    column_metrics: list[ColumnQualityMetrics]
    issues: list[str] = field(default_factory=list)
    passes_thresholds: bool = True


def assess_quality(df: pd.DataFrame, config: QualityConfig) -> QualityReport:
    if df.empty:
        raise QualityCheckError("Cannot assess quality of an empty DataFrame")

    total_rows = len(df)
    total_cells = total_rows * len(df.columns)

    total_nulls = int(df.isna().sum().sum())
    overall_null_rate = total_nulls / total_cells if total_cells > 0 else 0.0
    completeness_score = max(0.0, 100.0 - overall_null_rate * 200.0)

    dup_count = int(df.duplicated().sum())
    dup_rate = dup_count / total_rows if total_rows > 0 else 0.0

    existing_keys = [c for c in config.key_columns if c in df.columns]
    if existing_keys:
        key_dup_count = int(df.duplicated(subset=existing_keys).sum())
        key_dup_rate = key_dup_count / total_rows if total_rows > 0 else 0.0
    else:
        key_dup_count = dup_count
        key_dup_rate = dup_rate

    uniqueness_score = max(0.0, 100.0 - key_dup_rate * 500.0)

    validity_score = _validity_score(df)

    overall = (
        completeness_score * 0.4
        + uniqueness_score * 0.3
        + validity_score * 0.3
    )
    overall = round(min(100.0, max(0.0, overall)), 2)

    column_metrics = _column_metrics(df, total_rows)

    issues: list[str] = []
    if completeness_score < config.min_completeness_score:
        issues.append(
            f"Completeness {completeness_score:.1f} < threshold {config.min_completeness_score}"
        )
    if uniqueness_score < config.min_uniqueness_score:
        issues.append(
            f"Uniqueness {uniqueness_score:.1f} < threshold {config.min_uniqueness_score}"
        )
    if overall < config.min_overall_score:
        issues.append(
            f"Overall quality {overall:.1f} < threshold {config.min_overall_score}"
        )

    return QualityReport(
        total_rows=total_rows,
        total_columns=len(df.columns),
        completeness_score=round(completeness_score, 2),
        uniqueness_score=round(uniqueness_score, 2),
        validity_score=round(validity_score, 2),
        overall_quality_score=overall,
        duplicate_row_count=dup_count,
        duplicate_row_rate=round(dup_rate, 4),
        column_metrics=column_metrics,
        issues=issues,
        passes_thresholds=len(issues) == 0,
    )


def _validity_score(df: pd.DataFrame) -> float:
    if df.columns.empty:
        return 100.0
    consistent = 0
    for col in df.columns:
        s = df[col].dropna()
        if len(s) == 0 or not pd.api.types.is_object_dtype(s):
            consistent += 1
        elif s.apply(lambda x: isinstance(x, str)).all():
            consistent += 1
    return consistent / len(df.columns) * 100.0


def _column_metrics(df: pd.DataFrame, total_rows: int) -> list[ColumnQualityMetrics]:
    metrics: list[ColumnQualityMetrics] = []
    for col in df.columns:
        s = df[col]
        nc = int(s.isna().sum())
        uc = int(s.nunique(dropna=True))
        non_null = s.dropna()
        try:
            mn: Any = non_null.min() if len(non_null) > 0 else None
            mx: Any = non_null.max() if len(non_null) > 0 else None
            sample: list[Any] = non_null.head(3).tolist()
        except TypeError:
            mn, mx, sample = None, None, []
        metrics.append(
            ColumnQualityMetrics(
                column=col,
                null_count=nc,
                null_rate=round(nc / total_rows, 4) if total_rows else 0.0,
                unique_count=uc,
                unique_rate=round(uc / total_rows, 4) if total_rows else 0.0,
                min_value=mn,
                max_value=mx,
                sample_values=sample,
            )
        )
    return metrics
