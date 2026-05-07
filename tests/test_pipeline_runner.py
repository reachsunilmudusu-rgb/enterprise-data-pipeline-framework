"""Tests for edpf.pipeline_runner module."""

from __future__ import annotations

import textwrap
import uuid
from pathlib import Path

import pytest

from edpf.config import (
    PipelineConfig,
    QualityConfig,
    StorageConfig,
    TransformRule,
    TransformationConfig,
    ValidationConfig,
    ColumnSchema,
)
from edpf.exceptions import IngestionError
from edpf.pipeline_runner import PipelineRunResult, run_pipeline


@pytest.fixture
def full_pipeline_config(tmp_path: Path) -> PipelineConfig:
    return PipelineConfig(
        pipeline_name="test_run",
        validation=ValidationConfig(
            required_columns=["id", "name", "age", "score", "category"],
            column_schemas=[
                ColumnSchema(name="id", dtype="integer", nullable=False),
                ColumnSchema(name="name", dtype="string", nullable=False),
                ColumnSchema(name="age", dtype="integer", nullable=True),
                ColumnSchema(name="score", dtype="float", nullable=False),
                ColumnSchema(name="category", dtype="string", nullable=True),
            ],
        ),
        transformation=TransformationConfig(
            rules=[
                TransformRule(type="rename", params={"columns": {"name": "full_name"}}),
                TransformRule(type="cast", params={"column": "age", "dtype": "integer"}),
                TransformRule(
                    type="filter",
                    params={"column": "category", "operator": "in", "value": ["A", "B"]},
                ),
            ]
        ),
        quality=QualityConfig(
            min_completeness_score=50.0,
            min_uniqueness_score=50.0,
            min_overall_score=50.0,
            key_columns=["id"],
        ),
        storage=StorageConfig(
            metadata_db_path=str(tmp_path / "meta.db"),
            lineage_db_path=str(tmp_path / "lineage.db"),
            audit_db_path=str(tmp_path / "audit.db"),
        ),
    )


class TestRunPipeline:
    def test_run_pipeline_returns_result(self, tmp_csv, full_pipeline_config):
        result = run_pipeline(tmp_csv, full_pipeline_config)
        assert isinstance(result, PipelineRunResult)

    def test_run_id_is_valid_uuid(self, tmp_csv, full_pipeline_config):
        result = run_pipeline(tmp_csv, full_pipeline_config)
        parsed = uuid.UUID(result.run_id)
        assert str(parsed) == result.run_id

    def test_pipeline_name_matches_config(self, tmp_csv, full_pipeline_config):
        result = run_pipeline(tmp_csv, full_pipeline_config)
        assert result.pipeline_name == "test_run"

    def test_ingestion_result_populated(self, tmp_csv, full_pipeline_config):
        result = run_pipeline(tmp_csv, full_pipeline_config)
        assert result.ingestion.row_count == 5
        assert result.ingestion.column_count == 5

    def test_validation_result_populated(self, tmp_csv, full_pipeline_config):
        result = run_pipeline(tmp_csv, full_pipeline_config)
        assert result.validation is not None
        assert 0.0 <= result.validation.schema_score <= 100.0

    def test_transformation_result_populated(self, tmp_csv, full_pipeline_config):
        result = run_pipeline(tmp_csv, full_pipeline_config)
        assert result.transformation.rows_before == 5
        assert result.transformation.rows_after <= 5

    def test_quality_result_populated(self, tmp_csv, full_pipeline_config):
        result = run_pipeline(tmp_csv, full_pipeline_config)
        assert result.quality is not None
        assert 0.0 <= result.quality.overall_quality_score <= 100.0

    def test_health_score_in_valid_range(self, tmp_csv, full_pipeline_config):
        result = run_pipeline(tmp_csv, full_pipeline_config)
        assert 0.0 <= result.health_score <= 100.0

    def test_audit_events_logged(self, tmp_csv, full_pipeline_config):
        result = run_pipeline(tmp_csv, full_pipeline_config)
        assert result.audit_event_count >= 5

    def test_lineage_id_populated(self, tmp_csv, full_pipeline_config):
        result = run_pipeline(tmp_csv, full_pipeline_config)
        parsed = uuid.UUID(result.lineage_id)
        assert str(parsed) == result.lineage_id

    def test_status_is_valid_string(self, tmp_csv, full_pipeline_config):
        result = run_pipeline(tmp_csv, full_pipeline_config)
        assert result.status in {"success", "warning", "failure"}

    def test_missing_source_file_raises_error(self, full_pipeline_config):
        with pytest.raises(IngestionError):
            run_pipeline("/no/such/file.csv", full_pipeline_config)
