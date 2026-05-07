from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

from .audit_logger import AuditLogger
from .config import PipelineConfig
from .exceptions import EDPFError
from .ingestion import IngestionResult, ingest
from .lineage_tracker import LineageTracker
from .metadata_store import MetadataStore
from .quality_engine import QualityReport, assess_quality
from .transformation import TransformationResult, transform
from .validation import ValidationReport, validate


@dataclass
class PipelineRunResult:
    run_id: str
    pipeline_name: str
    source_path: str
    status: str  # success | warning | failure
    started_at: datetime
    completed_at: datetime
    ingestion: IngestionResult
    validation: ValidationReport
    transformation: TransformationResult
    quality: QualityReport
    health_score: float
    audit_event_count: int
    lineage_id: str
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)


def run_pipeline(source_path: str, config: PipelineConfig) -> PipelineRunResult:
    store = MetadataStore(config.storage.metadata_db_path)
    tracker = LineageTracker(config.storage.lineage_db_path)
    logger = AuditLogger(config.storage.audit_db_path)

    started_at = datetime.utcnow()
    warnings: list[str] = []
    errors: list[str] = []

    # Stage 1 — Ingestion
    ingestion_result, df = ingest(source_path, config.ingestion)
    run_id = ingestion_result.run_id
    logger.log(
        run_id, "ingestion", "load_source",
        detail=f"{ingestion_result.row_count} rows, {ingestion_result.column_count} cols",
    )
    store.save_ingestion(run_id, ingestion_result)
    warnings.extend(ingestion_result.warnings)

    # Stage 2 — Validation
    validation_result = validate(df, config.validation)
    v_status = "success" if validation_result.is_valid else "warning"
    logger.log(
        run_id, "validation", "validate_schema",
        status=v_status,
        detail=f"schema_score={validation_result.schema_score}, valid={validation_result.is_valid}",
    )
    store.save_validation(run_id, validation_result)
    if not validation_result.is_valid:
        msg = (
            f"Validation: {len(validation_result.missing_columns)} missing column(s), "
            f"{len(validation_result.null_rate_violations)} null-rate violation(s)"
        )
        warnings.append(msg)

    # Stage 3 — Transformation
    transform_result, df = transform(df, config.transformation)
    logger.log(
        run_id, "transformation", "apply_rules",
        detail=(
            f"{len(transform_result.rules_applied)} rules applied, "
            f"{transform_result.rows_dropped} row(s) dropped"
        ),
    )
    store.save_transformation(run_id, transform_result)
    warnings.extend(transform_result.warnings)

    # Stage 4 — Quality Assessment
    quality_result = assess_quality(df, config.quality)
    q_status = "success" if quality_result.passes_thresholds else "warning"
    logger.log(
        run_id, "quality", "assess_quality",
        status=q_status,
        detail=f"overall_score={quality_result.overall_quality_score}",
    )
    store.save_quality(run_id, quality_result)
    if not quality_result.passes_thresholds:
        warnings.extend(quality_result.issues)

    # Stage 5 — Lineage
    lineage_record = tracker.create_record(
        pipeline_name=config.pipeline_name,
        run_id=run_id,
        source_path=source_path,
        source_checksum=ingestion_result.checksum,
        source_row_count=ingestion_result.row_count,
        source_columns=ingestion_result.columns,
        output_row_count=transform_result.rows_after,
        output_columns=transform_result.columns_after,
        transformations_applied=transform_result.rules_applied,
    )
    logger.log(
        run_id, "lineage", "record_lineage",
        detail=f"lineage_id={lineage_record.lineage_id}",
    )

    # Final health score and run record
    completed_at = datetime.utcnow()
    health_score = _health_score(validation_result, quality_result)
    status = "success" if not (warnings or errors) else ("failure" if errors else "warning")

    audit_count = logger.event_count(run_id)
    logger.log(
        run_id, "pipeline", "run_complete",
        detail=f"health_score={health_score}, status={status}",
    )
    store.save_run(
        run_id=run_id,
        pipeline_name=config.pipeline_name,
        source_path=source_path,
        source_name=ingestion_result.source_name,
        status=status,
        started_at=started_at,
        completed_at=completed_at,
        row_count_in=ingestion_result.row_count,
        row_count_out=transform_result.rows_after,
        health_score=health_score,
        summary={"warnings": warnings, "errors": errors},
    )

    return PipelineRunResult(
        run_id=run_id,
        pipeline_name=config.pipeline_name,
        source_path=source_path,
        status=status,
        started_at=started_at,
        completed_at=completed_at,
        ingestion=ingestion_result,
        validation=validation_result,
        transformation=transform_result,
        quality=quality_result,
        health_score=health_score,
        audit_event_count=audit_count + 1,
        lineage_id=lineage_record.lineage_id,
        warnings=warnings,
        errors=errors,
    )


def _health_score(val: ValidationReport, qual: QualityReport) -> float:
    score = 100.0
    expected = max(1, val.total_columns_expected)
    score -= (len(val.missing_columns) / expected) * 25.0
    score -= (len(val.null_rate_violations) / expected) * 10.0
    completeness_gap = max(0.0, 80.0 - qual.completeness_score)
    score -= (completeness_gap / 80.0) * 20.0
    uniqueness_gap = max(0.0, 80.0 - qual.uniqueness_score)
    score -= (uniqueness_gap / 80.0) * 15.0
    return round(max(0.0, min(100.0, score)), 2)
