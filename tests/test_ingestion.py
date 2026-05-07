"""Tests for edpf.ingestion module."""

from __future__ import annotations

import uuid
from pathlib import Path

import pandas as pd
import pytest

from edpf.config import IngestionConfig
from edpf.exceptions import IngestionError
from edpf.ingestion import IngestionResult, ingest


class TestIngestValidCsv:
    def test_returns_result_and_dataframe(self, tmp_csv):
        result, df = ingest(tmp_csv)
        assert isinstance(result, IngestionResult)
        assert isinstance(df, pd.DataFrame)

    def test_row_count_matches_csv(self, tmp_csv):
        result, df = ingest(tmp_csv)
        assert result.row_count == 5
        assert len(df) == 5

    def test_column_count_matches_csv(self, tmp_csv):
        result, df = ingest(tmp_csv)
        assert result.column_count == 5
        assert len(df.columns) == 5

    def test_columns_list_populated(self, tmp_csv):
        result, _ = ingest(tmp_csv)
        assert "id" in result.columns
        assert "name" in result.columns
        assert len(result.columns) == 5

    def test_run_id_is_valid_uuid(self, tmp_csv):
        result, _ = ingest(tmp_csv)
        parsed = uuid.UUID(result.run_id)
        assert str(parsed) == result.run_id

    def test_checksum_is_64_char_hex(self, tmp_csv):
        result, _ = ingest(tmp_csv)
        assert len(result.checksum) == 64
        int(result.checksum, 16)  # raises ValueError if not hex

    def test_checksum_is_deterministic(self, tmp_csv):
        r1, _ = ingest(tmp_csv)
        r2, _ = ingest(tmp_csv)
        assert r1.checksum == r2.checksum

    def test_source_name_from_filename_stem(self, tmp_csv):
        result, _ = ingest(tmp_csv)
        assert result.source_name == "sample"

    def test_source_path_preserved(self, tmp_csv):
        result, _ = ingest(tmp_csv)
        assert result.source_path == tmp_csv

    def test_ingested_at_populated(self, tmp_csv):
        from datetime import datetime
        result, _ = ingest(tmp_csv)
        assert isinstance(result.ingested_at, datetime)

    def test_inferred_dtypes_populated(self, tmp_csv):
        result, _ = ingest(tmp_csv)
        assert isinstance(result.inferred_dtypes, dict)
        assert len(result.inferred_dtypes) == 5


class TestIngestEdgeCases:
    def test_missing_file_raises_ingestion_error(self):
        with pytest.raises(IngestionError, match="not found"):
            ingest("/nonexistent/path/data.csv")

    def test_empty_csv_raises_ingestion_error(self, tmp_empty_csv):
        with pytest.raises(IngestionError, match="empty"):
            ingest(tmp_empty_csv)

    def test_custom_delimiter(self, tmp_semicolon_csv):
        config = IngestionConfig(delimiter=";")
        result, df = ingest(tmp_semicolon_csv, config)
        assert result.column_count == 3
        assert "id" in result.columns

    def test_json_source_type(self, tmp_json):
        config = IngestionConfig(source_type="json")
        result, df = ingest(tmp_json, config)
        assert result.row_count == 2
        assert "id" in result.columns

    def test_unsupported_source_type_raises(self, tmp_csv):
        config = IngestionConfig(source_type="parquet")
        with pytest.raises(IngestionError, match="Unsupported"):
            ingest(tmp_csv, config)

    def test_warnings_populated_for_null_columns(self, tmp_path):
        content = "id,name,age\n1,Alice,\n2,Bob,25\n"
        p = tmp_path / "nulls.csv"
        p.write_text(content, encoding="utf-8")
        result, _ = ingest(str(p))
        assert len(result.warnings) > 0
