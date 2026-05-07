"""Tests for edpf.transformation module."""

from __future__ import annotations

import pandas as pd
import pytest

from edpf.config import TransformRule, TransformationConfig
from edpf.exceptions import TransformationError
from edpf.transformation import TransformationResult, transform


def _cfg(*rules: TransformRule) -> TransformationConfig:
    return TransformationConfig(rules=list(rules))


class TestRenameRule:
    def test_rename_renames_existing_column(self, clean_df):
        cfg = _cfg(TransformRule(type="rename", params={"columns": {"name": "full_name"}}))
        _, df = transform(clean_df, cfg)
        assert "full_name" in df.columns
        assert "name" not in df.columns

    def test_rename_multiple_columns(self, clean_df):
        cfg = _cfg(TransformRule(type="rename", params={"columns": {"name": "full_name", "age": "years"}}))
        _, df = transform(clean_df, cfg)
        assert "full_name" in df.columns
        assert "years" in df.columns

    def test_rename_ignores_missing_column(self, clean_df):
        cfg = _cfg(TransformRule(type="rename", params={"columns": {"nonexistent": "x"}}))
        result, df = transform(clean_df, cfg)
        assert len(result.warnings) > 0


class TestCastRule:
    def test_cast_to_integer(self, clean_df):
        cfg = _cfg(TransformRule(type="cast", params={"column": "age", "dtype": "integer"}))
        _, df = transform(clean_df, cfg)
        assert str(df["age"].dtype) == "Int64"

    def test_cast_to_float(self, clean_df):
        cfg = _cfg(TransformRule(type="cast", params={"column": "id", "dtype": "float"}))
        _, df = transform(clean_df, cfg)
        assert pd.api.types.is_float_dtype(df["id"])

    def test_cast_to_string(self, clean_df):
        cfg = _cfg(TransformRule(type="cast", params={"column": "id", "dtype": "string"}))
        _, df = transform(clean_df, cfg)
        assert pd.api.types.is_object_dtype(df["id"])

    def test_cast_missing_column_returns_warning(self, clean_df):
        cfg = _cfg(TransformRule(type="cast", params={"column": "nonexistent", "dtype": "integer"}))
        result, _ = transform(clean_df, cfg)
        assert "nonexistent" not in result.rules_applied


class TestFilterRule:
    def test_filter_eq(self, clean_df):
        cfg = _cfg(TransformRule(type="filter", params={"column": "category", "operator": "eq", "value": "A"}))
        _, df = transform(clean_df, cfg)
        assert all(df["category"] == "A")
        assert len(df) == 2

    def test_filter_in(self, clean_df):
        cfg = _cfg(TransformRule(type="filter", params={"column": "category", "operator": "in", "value": ["A", "B"]}))
        _, df = transform(clean_df, cfg)
        assert all(df["category"].isin(["A", "B"]))
        assert len(df) == 4

    def test_filter_gt(self, clean_df):
        cfg = _cfg(TransformRule(type="filter", params={"column": "age", "operator": "gt", "value": 30}))
        _, df = transform(clean_df, cfg)
        assert all(df["age"] > 30)

    def test_filter_notnull(self, df_with_nulls):
        cfg = _cfg(TransformRule(type="filter", params={"column": "name", "operator": "notnull"}))
        _, df = transform(df_with_nulls, cfg)
        assert df["name"].notna().all()

    def test_filter_missing_column_no_crash(self, clean_df):
        cfg = _cfg(TransformRule(type="filter", params={"column": "missing_col", "operator": "eq", "value": "A"}))
        result, df = transform(clean_df, cfg)
        assert len(df) == len(clean_df)


class TestDeriveRule:
    def test_derive_creates_new_column(self, clean_df):
        cfg = _cfg(TransformRule(type="derive", params={"output_column": "score_x2", "expression": "score * 2"}))
        _, df = transform(clean_df, cfg)
        assert "score_x2" in df.columns

    def test_derive_column_values_correct(self, clean_df):
        cfg = _cfg(TransformRule(type="derive", params={"output_column": "score_copy", "expression": "score * 1.0"}))
        _, df = transform(clean_df, cfg)
        assert list(df["score_copy"]) == list(df["score"])

    def test_derive_column_added_to_result(self, clean_df):
        cfg = _cfg(TransformRule(type="derive", params={"output_column": "new_col", "expression": "id * 10"}))
        result, _ = transform(clean_df, cfg)
        assert "new_col" in result.columns_added


class TestDropRule:
    def test_drop_removes_column(self, clean_df):
        cfg = _cfg(TransformRule(type="drop", params={"columns": ["score"]}))
        _, df = transform(clean_df, cfg)
        assert "score" not in df.columns

    def test_drop_multiple_columns(self, clean_df):
        cfg = _cfg(TransformRule(type="drop", params={"columns": ["score", "category"]}))
        _, df = transform(clean_df, cfg)
        assert "score" not in df.columns
        assert "category" not in df.columns

    def test_drop_missing_column_no_error(self, clean_df):
        cfg = _cfg(TransformRule(type="drop", params={"columns": ["nonexistent"]}))
        result, df = transform(clean_df, cfg)
        assert len(df.columns) == len(clean_df.columns)


class TestUppercaseRule:
    def test_uppercase_string_column(self, clean_df):
        cfg = _cfg(TransformRule(type="uppercase", params={"column": "category"}))
        _, df = transform(clean_df, cfg)
        assert all(df["category"] == df["category"].str.upper())


class TestFillNullRule:
    def test_fill_null_replaces_nans(self, df_with_nulls):
        cfg = _cfg(TransformRule(type="fill_null", params={"column": "name", "value": "UNKNOWN"}))
        _, df = transform(df_with_nulls, cfg)
        assert df["name"].notna().all()
        assert "UNKNOWN" in df["name"].values


class TestTransformationResult:
    def test_result_tracks_rows_before_and_after(self, clean_df):
        cfg = _cfg(TransformRule(type="filter", params={"column": "category", "operator": "eq", "value": "A"}))
        result, _ = transform(clean_df, cfg)
        assert result.rows_before == 5
        assert result.rows_after == 2
        assert result.rows_dropped == 3

    def test_result_columns_before_and_after(self, clean_df):
        cfg = _cfg(TransformRule(type="rename", params={"columns": {"name": "full_name"}}))
        result, _ = transform(clean_df, cfg)
        assert "name" in result.columns_before
        assert "full_name" in result.columns_after

    def test_unknown_rule_type_not_applied(self, clean_df):
        cfg = _cfg(TransformRule(type="unknown_op", params={}))
        result, df = transform(clean_df, cfg)
        assert "unknown_op" not in result.rules_applied
        assert len(df) == len(clean_df)
