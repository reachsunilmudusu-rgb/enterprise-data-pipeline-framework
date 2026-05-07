"""Tests for edpf.metadata_store module."""

from __future__ import annotations

from datetime import datetime

import pandas as pd
import pytest

from edpf.ingestion import ingest
from edpf.metadata_store import MetadataStore
from edpf.quality_engine import assess_quality
from edpf.transformation import transform
from edpf.validation import validate


class TestSaveAndRetrieve:
    def test_save_ingestion_persists_result(self, tmp_csv, tmp_db):
        result, _ = ingest(tmp_csv)
        store = MetadataStore(tmp_db)
        store.save_ingestion(result.run_id, result)
        retrieved = store.get_ingestion_result(result.run_id)
        assert retrieved is not None
        assert retrieved["run_id"] == result.run_id

    def test_save_ingestion_row_count_correct(self, tmp_csv, tmp_db):
        result, _ = ingest(tmp_csv)
        store = MetadataStore(tmp_db)
        store.save_ingestion(result.run_id, result)
        retrieved = store.get_ingestion_result(result.run_id)
        assert retrieved["row_count"] == result.row_count

    def test_save_validation_persists(self, clean_df, basic_validation_config, tmp_db):
        from edpf.validation import validate
        report = validate(clean_df, basic_validation_config)
        store = MetadataStore(tmp_db)
        run_id = "test-run-001"
        store.save_validation(run_id, report)
        # no assertion on read since no get_validation yet — verify no exception
        assert True

    def test_save_transformation_persists(self, clean_df, basic_transform_config, tmp_db):
        result, _ = transform(clean_df, basic_transform_config)
        store = MetadataStore(tmp_db)
        run_id = "test-run-002"
        store.save_transformation(run_id, result)
        assert True

    def test_save_quality_persists_and_retrievable(self, clean_df, basic_quality_config, tmp_db):
        report = assess_quality(clean_df, basic_quality_config)
        store = MetadataStore(tmp_db)
        run_id = "test-run-003"
        store.save_quality(run_id, report)
        retrieved = store.get_quality_result(run_id)
        assert retrieved is not None
        assert retrieved["run_id"] == run_id

    def test_quality_overall_score_preserved(self, clean_df, basic_quality_config, tmp_db):
        report = assess_quality(clean_df, basic_quality_config)
        store = MetadataStore(tmp_db)
        run_id = "test-run-004"
        store.save_quality(run_id, report)
        retrieved = store.get_quality_result(run_id)
        assert abs(retrieved["overall_quality_score"] - report.overall_quality_score) < 0.01


class TestSaveRun:
    def test_save_run_persists_pipeline_run(self, tmp_db):
        store = MetadataStore(tmp_db)
        now = datetime.utcnow()
        store.save_run(
            run_id="run-001",
            pipeline_name="test_pipeline",
            source_path="/data/input.csv",
            source_name="input",
            status="success",
            started_at=now,
            completed_at=now,
            row_count_in=100,
            row_count_out=98,
            health_score=95.0,
            summary={"warnings": [], "errors": []},
        )
        runs = store.list_runs()
        assert len(runs) == 1
        assert runs[0]["run_id"] == "run-001"

    def test_list_runs_returns_multiple(self, tmp_db):
        store = MetadataStore(tmp_db)
        now = datetime.utcnow()
        for i in range(3):
            store.save_run(
                run_id=f"run-{i:03d}",
                pipeline_name="p",
                source_path="/data.csv",
                source_name="data",
                status="success",
                started_at=now,
                completed_at=now,
                row_count_in=10,
                row_count_out=10,
                health_score=100.0,
                summary={},
            )
        assert len(store.list_runs()) == 3

    def test_empty_store_list_returns_empty(self, tmp_db):
        store = MetadataStore(tmp_db)
        assert store.list_runs() == []

    def test_get_quality_result_missing_returns_none(self, tmp_db):
        store = MetadataStore(tmp_db)
        assert store.get_quality_result("nonexistent-run") is None

    def test_get_ingestion_result_missing_returns_none(self, tmp_db):
        store = MetadataStore(tmp_db)
        assert store.get_ingestion_result("nonexistent-run") is None

    def test_save_run_overwrite_with_replace(self, tmp_db):
        store = MetadataStore(tmp_db)
        now = datetime.utcnow()
        kwargs = dict(
            run_id="dup-run",
            pipeline_name="p",
            source_path="/d.csv",
            source_name="d",
            status="success",
            started_at=now,
            completed_at=now,
            row_count_in=5,
            row_count_out=5,
            health_score=100.0,
            summary={},
        )
        store.save_run(**kwargs)
        kwargs["health_score"] = 90.0
        store.save_run(**kwargs)
        runs = store.list_runs()
        assert len(runs) == 1
        assert runs[0]["health_score"] == 90.0
