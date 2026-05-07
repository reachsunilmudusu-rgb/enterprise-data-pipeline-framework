from __future__ import annotations

from typing import Any

import yaml
from pydantic import BaseModel, Field

from .exceptions import PipelineConfigError


class ColumnSchema(BaseModel):
    name: str
    dtype: str  # string | integer | float | date | boolean
    nullable: bool = True
    allowed_values: list[str] | None = None
    min_value: float | None = None
    max_value: float | None = None


class IngestionConfig(BaseModel):
    source_type: str = "csv"  # csv | json | jsonl
    delimiter: str = ","
    encoding: str = "utf-8"
    has_header: bool = True


class ValidationConfig(BaseModel):
    required_columns: list[str] = Field(default_factory=list)
    column_schemas: list[ColumnSchema] = Field(default_factory=list)
    max_null_rate: float = 0.20


class TransformRule(BaseModel):
    type: str  # rename | cast | filter | derive | drop | fill_null | uppercase
    params: dict[str, Any] = Field(default_factory=dict)


class TransformationConfig(BaseModel):
    rules: list[TransformRule] = Field(default_factory=list)


class QualityConfig(BaseModel):
    min_completeness_score: float = 80.0
    min_uniqueness_score: float = 80.0
    min_overall_score: float = 70.0
    key_columns: list[str] = Field(default_factory=list)


class StorageConfig(BaseModel):
    metadata_db_path: str = ":memory:"
    lineage_db_path: str = ":memory:"
    audit_db_path: str = ":memory:"


class PipelineConfig(BaseModel):
    pipeline_name: str = "default_pipeline"
    version: str = "1.0"
    ingestion: IngestionConfig = Field(default_factory=IngestionConfig)
    validation: ValidationConfig = Field(default_factory=ValidationConfig)
    transformation: TransformationConfig = Field(default_factory=TransformationConfig)
    quality: QualityConfig = Field(default_factory=QualityConfig)
    storage: StorageConfig = Field(default_factory=StorageConfig)


def load_config(path: str) -> PipelineConfig:
    try:
        with open(path, "r", encoding="utf-8") as fh:
            raw = yaml.safe_load(fh)
    except FileNotFoundError:
        raise PipelineConfigError(f"Config file not found: {path}")
    except yaml.YAMLError as exc:
        raise PipelineConfigError(f"Invalid YAML in {path}: {exc}") from exc
    try:
        return PipelineConfig.model_validate(raw or {})
    except Exception as exc:
        raise PipelineConfigError(f"Config validation failed: {exc}") from exc
