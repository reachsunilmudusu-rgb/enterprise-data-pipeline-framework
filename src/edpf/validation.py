from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd

from .config import ColumnSchema, ValidationConfig
from .exceptions import ValidationError


@dataclass
class ColumnValidationResult:
    column: str
    present: bool
    dtype_match: bool | None = None
    null_rate: float = 0.0
    invalid_values: list[str] = field(default_factory=list)
    range_errors: list[str] = field(default_factory=list)


@dataclass
class ValidationReport:
    is_valid: bool
    total_columns_expected: int
    total_columns_found: int
    missing_columns: list[str]
    extra_columns: list[str]
    column_results: list[ColumnValidationResult]
    row_count: int
    null_rate_violations: list[str]
    schema_score: float
    warnings: list[str] = field(default_factory=list)


def validate(df: pd.DataFrame, config: ValidationConfig) -> ValidationReport:
    if df.empty:
        raise ValidationError("Cannot validate an empty DataFrame")

    missing_cols = [c for c in config.required_columns if c not in df.columns]
    extra_cols = (
        [c for c in df.columns if c not in config.required_columns]
        if config.required_columns
        else []
    )

    schema_map: dict[str, ColumnSchema] = {s.name: s for s in config.column_schemas}
    column_results: list[ColumnValidationResult] = []
    null_violations: list[str] = []
    warnings: list[str] = []

    for col_name, schema in schema_map.items():
        if col_name not in df.columns:
            column_results.append(
                ColumnValidationResult(column=col_name, present=False)
            )
            continue

        series = df[col_name]
        null_rate = float(series.isna().mean())
        dtype_match = _dtype_matches(series, schema.dtype)

        if null_rate > config.max_null_rate:
            null_violations.append(col_name)

        invalid_values: list[str] = []
        if schema.allowed_values:
            non_null = series.dropna()
            bad = non_null[~non_null.isin(schema.allowed_values)].unique().tolist()
            invalid_values = [str(v) for v in bad[:10]]

        range_errors: list[str] = []
        if pd.api.types.is_numeric_dtype(series):
            non_null_num = pd.to_numeric(series.dropna(), errors="coerce").dropna()
            if schema.min_value is not None:
                n_under = int((non_null_num < schema.min_value).sum())
                if n_under:
                    range_errors.append(
                        f"{n_under} value(s) below min={schema.min_value}"
                    )
            if schema.max_value is not None:
                n_over = int((non_null_num > schema.max_value).sum())
                if n_over:
                    range_errors.append(
                        f"{n_over} value(s) above max={schema.max_value}"
                    )

        column_results.append(
            ColumnValidationResult(
                column=col_name,
                present=True,
                dtype_match=dtype_match,
                null_rate=round(null_rate, 4),
                invalid_values=invalid_values,
                range_errors=range_errors,
            )
        )

    schema_cols = len(schema_map) if schema_map else len(df.columns)
    valid_cols = sum(
        1 for r in column_results if r.present and r.dtype_match is not False
    )
    base_score = (valid_cols / schema_cols * 100) if schema_cols > 0 else 100.0
    schema_score = max(0.0, base_score - len(null_violations) * 5.0)

    is_valid = len(missing_cols) == 0 and len(null_violations) == 0

    if extra_cols:
        warnings.append(f"Extra columns not in schema: {', '.join(extra_cols)}")

    return ValidationReport(
        is_valid=is_valid,
        total_columns_expected=len(config.required_columns),
        total_columns_found=len(df.columns),
        missing_columns=missing_cols,
        extra_columns=extra_cols,
        column_results=column_results,
        row_count=len(df),
        null_rate_violations=null_violations,
        schema_score=round(schema_score, 2),
        warnings=warnings,
    )


def _dtype_matches(series: pd.Series, expected: str) -> bool:
    e = expected.lower()
    if e == "string":
        return pd.api.types.is_object_dtype(series) or pd.api.types.is_string_dtype(series)
    if e in ("integer", "int"):
        return (
            pd.api.types.is_integer_dtype(series)
            or pd.api.types.is_float_dtype(series)
            or str(series.dtype) == "Int64"
        )
    if e == "float":
        return pd.api.types.is_float_dtype(series) or pd.api.types.is_integer_dtype(series)
    if e == "date":
        return (
            pd.api.types.is_datetime64_any_dtype(series)
            or pd.api.types.is_object_dtype(series)
        )
    if e == "boolean":
        return pd.api.types.is_bool_dtype(series)
    return True
