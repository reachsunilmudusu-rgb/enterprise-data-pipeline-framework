from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd

from .config import TransformRule, TransformationConfig
from .exceptions import TransformationError


@dataclass
class TransformationResult:
    rules_applied: list[str]
    rows_before: int
    rows_after: int
    columns_before: list[str]
    columns_after: list[str]
    rows_dropped: int
    columns_added: list[str]
    columns_renamed: dict[str, str]
    warnings: list[str] = field(default_factory=list)


def transform(
    df: pd.DataFrame,
    config: TransformationConfig,
) -> tuple[TransformationResult, pd.DataFrame]:
    rows_before = len(df)
    cols_before = list(df.columns)
    df = df.copy()

    applied: list[str] = []
    all_warnings: list[str] = []
    renamed: dict[str, str] = {}
    added: list[str] = []

    for rule in config.rules:
        df, ok, rule_warnings = _apply_rule(df, rule)
        all_warnings.extend(rule_warnings)
        if ok:
            applied.append(f"{rule.type}")
        if rule.type == "rename":
            renamed.update(rule.params.get("columns", {}))
        elif rule.type == "derive":
            col = rule.params.get("output_column", "")
            if col and col not in cols_before:
                added.append(col)

    result = TransformationResult(
        rules_applied=applied,
        rows_before=rows_before,
        rows_after=len(df),
        columns_before=cols_before,
        columns_after=list(df.columns),
        rows_dropped=rows_before - len(df),
        columns_added=added,
        columns_renamed={k: v for k, v in renamed.items() if k in cols_before},
        warnings=all_warnings,
    )
    return result, df


def _apply_rule(
    df: pd.DataFrame,
    rule: TransformRule,
) -> tuple[pd.DataFrame, bool, list[str]]:
    warnings: list[str] = []
    try:
        if rule.type == "rename":
            mapping = rule.params.get("columns", {})
            valid = {k: v for k, v in mapping.items() if k in df.columns}
            skipped = [k for k in mapping if k not in df.columns]
            if skipped:
                warnings.append(f"rename: columns not found: {skipped}")
            return df.rename(columns=valid), True, warnings

        if rule.type == "cast":
            col = rule.params.get("column", "")
            dtype = rule.params.get("dtype", "")
            if col not in df.columns:
                return df, False, [f"cast: column '{col}' not found"]
            df = df.copy()
            df[col] = _cast_series(df[col], dtype)
            return df, True, warnings

        if rule.type == "filter":
            col = rule.params.get("column", "")
            op = rule.params.get("operator", "")
            val = rule.params.get("value")
            if col not in df.columns:
                return df, False, [f"filter: column '{col}' not found"]
            return _filter_df(df, col, op, val), True, warnings

        if rule.type == "derive":
            out_col = rule.params.get("output_column", "")
            expr = rule.params.get("expression", "")
            if not out_col:
                return df, False, ["derive: 'output_column' is required"]
            df = df.copy()
            try:
                df[out_col] = df.eval(expr)
            except Exception as exc:
                warnings.append(f"derive '{out_col}': eval failed ({exc}), column set to None")
                df[out_col] = None
            return df, True, warnings

        if rule.type == "drop":
            cols = rule.params.get("columns", [])
            existing = [c for c in cols if c in df.columns]
            return df.drop(columns=existing), True, warnings

        if rule.type == "fill_null":
            col = rule.params.get("column", "")
            fill_val = rule.params.get("value")
            if col not in df.columns:
                return df, False, [f"fill_null: column '{col}' not found"]
            df = df.copy()
            df[col] = df[col].fillna(fill_val)
            return df, True, warnings

        if rule.type == "uppercase":
            col = rule.params.get("column", "")
            if col not in df.columns:
                return df, False, [f"uppercase: column '{col}' not found"]
            df = df.copy()
            if pd.api.types.is_object_dtype(df[col]):
                df[col] = df[col].str.upper()
            return df, True, warnings

        return df, False, [f"Unknown rule type: {rule.type!r}"]

    except Exception as exc:
        raise TransformationError(f"Rule '{rule.type}' raised an error: {exc}") from exc


def _cast_series(series: pd.Series, dtype: str) -> pd.Series:
    d = dtype.lower()
    if d in ("integer", "int"):
        return pd.to_numeric(series, errors="coerce").astype("Int64")
    if d == "float":
        return pd.to_numeric(series, errors="coerce").astype(float)
    if d == "string":
        return series.astype(object)
    if d == "date":
        return pd.to_datetime(series, errors="coerce")
    if d == "boolean":
        return series.astype(bool)
    return series


def _filter_df(df: pd.DataFrame, col: str, op: str, val) -> pd.DataFrame:
    s = df[col]
    if op == "eq":
        return df[s == val]
    if op == "ne":
        return df[s != val]
    if op == "gt":
        return df[s > val]
    if op == "gte":
        return df[s >= val]
    if op == "lt":
        return df[s < val]
    if op == "lte":
        return df[s <= val]
    if op == "in":
        return df[s.isin(val if isinstance(val, list) else [val])]
    if op == "notin":
        return df[~s.isin(val if isinstance(val, list) else [val])]
    if op == "notnull":
        return df[s.notna()]
    if op == "isnull":
        return df[s.isna()]
    return df
