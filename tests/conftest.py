"""Shared pytest fixtures for EDPF test suite."""

from __future__ import annotations

import textwrap
from pathlib import Path

import pandas as pd
import pytest

from edpf.config import (
    ColumnSchema,
    IngestionConfig,
    PipelineConfig,
    QualityConfig,
    StorageConfig,
    TransformRule,
    TransformationConfig,
    ValidationConfig,
)


# ── CSV helpers ───────────────────────────────────────────────────────────────

SAMPLE_CSV_CONTENT = textwrap.dedent("""\
    id,name,age,score,category
    1,Alice,30,88.5,A
    2,Bob,25,72.0,B
    3,Carol,40,91.0,A
    4,David,35,65.5,B
    5,Eve,28,79.0,C
""")


@pytest.fixture
def tmp_csv(tmp_path: Path) -> str:
    p = tmp_path / "sample.csv"
    p.write_text(SAMPLE_CSV_CONTENT, encoding="utf-8")
    return str(p)


@pytest.fixture
def tmp_empty_csv(tmp_path: Path) -> str:
    p = tmp_path / "empty.csv"
    p.write_text("id,name,age\n", encoding="utf-8")
    return str(p)


@pytest.fixture
def tmp_semicolon_csv(tmp_path: Path) -> str:
    content = "id;name;value\n1;Alpha;10\n2;Beta;20\n"
    p = tmp_path / "semi.csv"
    p.write_text(content, encoding="utf-8")
    return str(p)


@pytest.fixture
def tmp_json(tmp_path: Path) -> str:
    p = tmp_path / "data.json"
    p.write_text('[{"id":1,"name":"Alice"},{"id":2,"name":"Bob"}]', encoding="utf-8")
    return str(p)


# ── DataFrame helpers ─────────────────────────────────────────────────────────

@pytest.fixture
def clean_df() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "id": [1, 2, 3, 4, 5],
            "name": ["Alice", "Bob", "Carol", "David", "Eve"],
            "age": [30, 25, 40, 35, 28],
            "score": [88.5, 72.0, 91.0, 65.5, 79.0],
            "category": ["A", "B", "A", "B", "C"],
        }
    )


@pytest.fixture
def df_with_nulls() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "id": [1, 2, 3, 4, 5],
            "name": ["Alice", None, "Carol", None, "Eve"],
            "age": [30, 25, None, 35, 28],
            "score": [88.5, 72.0, 91.0, 65.5, None],
        }
    )


@pytest.fixture
def df_with_duplicates() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "id": [1, 2, 3, 1, 2],
            "name": ["Alice", "Bob", "Carol", "Alice", "Bob"],
            "value": [10, 20, 30, 10, 20],
        }
    )


# ── Config helpers ────────────────────────────────────────────────────────────

@pytest.fixture
def basic_ingestion_config() -> IngestionConfig:
    return IngestionConfig()


@pytest.fixture
def basic_validation_config() -> ValidationConfig:
    return ValidationConfig(
        required_columns=["id", "name", "age"],
        column_schemas=[
            ColumnSchema(name="id", dtype="integer", nullable=False),
            ColumnSchema(name="name", dtype="string", nullable=False),
            ColumnSchema(name="age", dtype="integer", nullable=True),
        ],
        max_null_rate=0.20,
    )


@pytest.fixture
def basic_transform_config() -> TransformationConfig:
    return TransformationConfig(
        rules=[
            TransformRule(type="rename", params={"columns": {"name": "full_name"}}),
            TransformRule(type="cast", params={"column": "age", "dtype": "integer"}),
        ]
    )


@pytest.fixture
def basic_quality_config() -> QualityConfig:
    return QualityConfig(
        min_completeness_score=70.0,
        min_uniqueness_score=70.0,
        min_overall_score=65.0,
        key_columns=["id"],
    )


@pytest.fixture
def tmp_db(tmp_path: Path) -> str:
    return str(tmp_path / "test.db")


@pytest.fixture
def test_pipeline_config(tmp_path: Path) -> PipelineConfig:
    return PipelineConfig(
        pipeline_name="test_pipeline",
        storage=StorageConfig(
            metadata_db_path=str(tmp_path / "meta.db"),
            lineage_db_path=str(tmp_path / "lineage.db"),
            audit_db_path=str(tmp_path / "audit.db"),
        ),
    )


@pytest.fixture
def sample_csv_for_pipeline(tmp_path: Path) -> str:
    content = textwrap.dedent("""\
        id,name,age,score,category
        1,Alice,30,88.5,A
        2,Bob,25,72.0,B
        3,Carol,40,91.0,A
        4,David,35,65.5,B
        5,Eve,28,79.0,C
    """)
    p = tmp_path / "pipeline_input.csv"
    p.write_text(content, encoding="utf-8")
    return str(p)
