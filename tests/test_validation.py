"""Tests for edpf.validation module."""

from __future__ import annotations

import pandas as pd
import pytest

from edpf.config import ColumnSchema, ValidationConfig
from edpf.exceptions import ValidationError
from edpf.validation import ValidationReport, validate


@pytest.fixture
def strict_config() -> ValidationConfig:
    return ValidationConfig(
        required_columns=["id", "name", "score"],
        column_schemas=[
            ColumnSchema(name="id", dtype="integer", nullable=False),
            ColumnSchema(name="name", dtype="string", nullable=False),
            ColumnSchema(name="score", dtype="float", nullable=False),
        ],
        max_null_rate=0.10,
    )


class TestValidatePresence:
    def test_all_required_columns_present_is_valid(self, clean_df, basic_validation_config):
        report = validate(clean_df, basic_validation_config)
        assert report.missing_columns == []

    def test_missing_required_column_marks_invalid(self, clean_df):
        config = ValidationConfig(required_columns=["id", "nonexistent"])
        report = validate(clean_df, config)
        assert "nonexistent" in report.missing_columns
        assert not report.is_valid

    def test_missing_multiple_columns_all_reported(self, clean_df):
        config = ValidationConfig(required_columns=["id", "foo", "bar"])
        report = validate(clean_df, config)
        assert "foo" in report.missing_columns
        assert "bar" in report.missing_columns

    def test_all_required_present_with_extras_is_valid(self, clean_df):
        config = ValidationConfig(required_columns=["id", "name"])
        report = validate(clean_df, config)
        assert report.is_valid

    def test_extra_columns_reported_in_extra_list(self, clean_df):
        config = ValidationConfig(required_columns=["id", "name"])
        report = validate(clean_df, config)
        assert "age" in report.extra_columns or "score" in report.extra_columns


class TestValidateNullRates:
    def test_null_rate_within_threshold_is_valid(self, df_with_nulls):
        config = ValidationConfig(
            column_schemas=[
                ColumnSchema(name="name", dtype="string", nullable=True),
            ],
            max_null_rate=0.50,
        )
        report = validate(df_with_nulls, config)
        assert "name" not in report.null_rate_violations

    def test_null_rate_exceeds_threshold_violations(self, df_with_nulls):
        config = ValidationConfig(
            column_schemas=[
                ColumnSchema(name="name", dtype="string", nullable=True),
                ColumnSchema(name="age", dtype="integer", nullable=True),
            ],
            max_null_rate=0.10,
        )
        report = validate(df_with_nulls, config)
        assert len(report.null_rate_violations) > 0

    def test_null_violation_reduces_schema_score(self, df_with_nulls):
        config_strict = ValidationConfig(
            column_schemas=[
                ColumnSchema(name="name", dtype="string", nullable=True),
            ],
            max_null_rate=0.10,
        )
        config_loose = ValidationConfig(
            column_schemas=[
                ColumnSchema(name="name", dtype="string", nullable=True),
            ],
            max_null_rate=0.50,
        )
        r_strict = validate(df_with_nulls, config_strict)
        r_loose = validate(df_with_nulls, config_loose)
        assert r_strict.schema_score <= r_loose.schema_score


class TestValidateDtypes:
    def test_integer_column_dtype_match(self, clean_df):
        config = ValidationConfig(
            column_schemas=[ColumnSchema(name="age", dtype="integer")],
        )
        report = validate(clean_df, config)
        age_result = next(r for r in report.column_results if r.column == "age")
        assert age_result.dtype_match is True

    def test_string_column_dtype_match(self, clean_df):
        config = ValidationConfig(
            column_schemas=[ColumnSchema(name="name", dtype="string")],
        )
        report = validate(clean_df, config)
        name_result = next(r for r in report.column_results if r.column == "name")
        assert name_result.dtype_match is True


class TestValidateAllowedValues:
    def test_allowed_values_violation_reported(self, clean_df):
        config = ValidationConfig(
            column_schemas=[
                ColumnSchema(
                    name="category",
                    dtype="string",
                    allowed_values=["A", "B"],
                )
            ],
        )
        report = validate(clean_df, config)
        cat_result = next(r for r in report.column_results if r.column == "category")
        assert "C" in cat_result.invalid_values

    def test_no_invalid_values_when_all_allowed(self, clean_df):
        config = ValidationConfig(
            column_schemas=[
                ColumnSchema(
                    name="category",
                    dtype="string",
                    allowed_values=["A", "B", "C"],
                )
            ],
        )
        report = validate(clean_df, config)
        cat_result = next(r for r in report.column_results if r.column == "category")
        assert cat_result.invalid_values == []


class TestValidateRangeChecks:
    def test_min_value_violation_reported(self, clean_df):
        config = ValidationConfig(
            column_schemas=[
                ColumnSchema(name="score", dtype="float", min_value=80.0)
            ],
        )
        report = validate(clean_df, config)
        score_result = next(r for r in report.column_results if r.column == "score")
        assert len(score_result.range_errors) > 0

    def test_max_value_violation_reported(self, clean_df):
        config = ValidationConfig(
            column_schemas=[
                ColumnSchema(name="age", dtype="integer", max_value=28)
            ],
        )
        report = validate(clean_df, config)
        age_result = next(r for r in report.column_results if r.column == "age")
        assert len(age_result.range_errors) > 0


class TestValidateReport:
    def test_empty_df_raises_validation_error(self):
        df = pd.DataFrame()
        config = ValidationConfig()
        with pytest.raises(ValidationError):
            validate(df, config)

    def test_schema_score_between_0_and_100(self, clean_df, basic_validation_config):
        report = validate(clean_df, basic_validation_config)
        assert 0.0 <= report.schema_score <= 100.0

    def test_row_count_in_report(self, clean_df, basic_validation_config):
        report = validate(clean_df, basic_validation_config)
        assert report.row_count == len(clean_df)

    def test_column_results_for_each_schema_col(self, clean_df, basic_validation_config):
        report = validate(clean_df, basic_validation_config)
        result_cols = {r.column for r in report.column_results}
        for schema in basic_validation_config.column_schemas:
            assert schema.name in result_cols
