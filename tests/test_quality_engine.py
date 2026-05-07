"""Tests for edpf.quality_engine module."""

from __future__ import annotations

import pandas as pd
import pytest

from edpf.config import QualityConfig
from edpf.exceptions import QualityCheckError
from edpf.quality_engine import QualityReport, assess_quality


@pytest.fixture
def perfect_df() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "id": [1, 2, 3, 4, 5],
            "name": ["Alice", "Bob", "Carol", "David", "Eve"],
            "score": [90.0, 85.0, 92.0, 78.0, 88.0],
        }
    )


@pytest.fixture
def high_null_df() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "id": [1, 2, 3, 4, 5],
            "name": [None, None, None, None, "Eve"],
            "score": [None, None, 92.0, None, 88.0],
        }
    )


class TestCompletenessScore:
    def test_no_nulls_gives_high_completeness(self, perfect_df, basic_quality_config):
        report = assess_quality(perfect_df, basic_quality_config)
        assert report.completeness_score >= 99.0

    def test_many_nulls_reduces_completeness(self, high_null_df, basic_quality_config):
        report = assess_quality(high_null_df, basic_quality_config)
        assert report.completeness_score < 80.0

    def test_completeness_score_between_0_and_100(self, perfect_df, basic_quality_config):
        report = assess_quality(perfect_df, basic_quality_config)
        assert 0.0 <= report.completeness_score <= 100.0


class TestUniquenessScore:
    def test_no_duplicates_gives_high_uniqueness(self, perfect_df, basic_quality_config):
        report = assess_quality(perfect_df, basic_quality_config)
        assert report.uniqueness_score >= 99.0

    def test_key_column_duplicates_reduce_uniqueness(self, df_with_duplicates):
        config = QualityConfig(key_columns=["id"], min_uniqueness_score=0.0)
        report = assess_quality(df_with_duplicates, config)
        assert report.uniqueness_score < 100.0

    def test_no_key_columns_uses_full_row_duplicates(self, df_with_duplicates):
        config = QualityConfig(key_columns=[], min_uniqueness_score=0.0)
        report = assess_quality(df_with_duplicates, config)
        assert report.duplicate_row_count == 2


class TestOverallScore:
    def test_overall_score_is_weighted_composite(self, perfect_df, basic_quality_config):
        report = assess_quality(perfect_df, basic_quality_config)
        expected = (
            report.completeness_score * 0.4
            + report.uniqueness_score * 0.3
            + report.validity_score * 0.3
        )
        assert abs(report.overall_quality_score - expected) < 0.1

    def test_overall_score_between_0_and_100(self, perfect_df, basic_quality_config):
        report = assess_quality(perfect_df, basic_quality_config)
        assert 0.0 <= report.overall_quality_score <= 100.0


class TestThresholds:
    def test_passes_thresholds_when_all_above(self, perfect_df):
        config = QualityConfig(
            min_completeness_score=50.0,
            min_uniqueness_score=50.0,
            min_overall_score=50.0,
        )
        report = assess_quality(perfect_df, config)
        assert report.passes_thresholds is True
        assert report.issues == []

    def test_fails_thresholds_when_completeness_below(self, high_null_df):
        config = QualityConfig(
            min_completeness_score=99.0,
            min_uniqueness_score=0.0,
            min_overall_score=0.0,
        )
        report = assess_quality(high_null_df, config)
        assert report.passes_thresholds is False
        assert len(report.issues) > 0

    def test_issues_list_populated_for_failures(self, high_null_df):
        config = QualityConfig(
            min_completeness_score=99.0,
            min_uniqueness_score=0.0,
            min_overall_score=0.0,
        )
        report = assess_quality(high_null_df, config)
        assert any("Completeness" in issue for issue in report.issues)


class TestColumnMetrics:
    def test_column_metrics_populated_for_all_columns(self, perfect_df, basic_quality_config):
        report = assess_quality(perfect_df, basic_quality_config)
        col_names = {m.column for m in report.column_metrics}
        assert col_names == set(perfect_df.columns)

    def test_column_null_count_correct(self, df_with_nulls, basic_quality_config):
        report = assess_quality(df_with_nulls, basic_quality_config)
        name_metric = next(m for m in report.column_metrics if m.column == "name")
        assert name_metric.null_count == 2

    def test_column_unique_count_correct(self, perfect_df, basic_quality_config):
        report = assess_quality(perfect_df, basic_quality_config)
        id_metric = next(m for m in report.column_metrics if m.column == "id")
        assert id_metric.unique_count == 5


class TestEdgeCases:
    def test_empty_df_raises_quality_error(self):
        df = pd.DataFrame()
        config = QualityConfig()
        with pytest.raises(QualityCheckError):
            assess_quality(df, config)

    def test_duplicate_row_count_correct(self, df_with_duplicates):
        config = QualityConfig(key_columns=[])
        report = assess_quality(df_with_duplicates, config)
        assert report.duplicate_row_count == 2

    def test_duplicate_row_rate_correct(self, df_with_duplicates):
        config = QualityConfig(key_columns=[])
        report = assess_quality(df_with_duplicates, config)
        assert abs(report.duplicate_row_rate - 2 / 5) < 0.01
