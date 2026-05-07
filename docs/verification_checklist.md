# Verification Checklist

A pipeline run is considered successfully executed when all items below pass.

## Ingestion

- [ ] Source file exists and is non-empty
- [ ] `IngestionResult.run_id` is a valid UUID
- [ ] `IngestionResult.row_count > 0`
- [ ] `IngestionResult.checksum` is a 64-character hex string
- [ ] `IngestionResult.ingested_at` is populated
- [ ] `IngestionResult.columns` matches actual DataFrame columns

## Validation

- [ ] `ValidationReport.missing_columns == []`
- [ ] `ValidationReport.null_rate_violations == []` (or violations documented)
- [ ] `ValidationReport.schema_score >= 80`
- [ ] Per-column `dtype_match` is True for all schema-specified columns
- [ ] `ValidationReport.is_valid == True` for healthy pipeline

## Transformation

- [ ] `TransformationResult.rules_applied` count matches configured rules
- [ ] `TransformationResult.rows_after <= rows_before`
- [ ] All expected column renames present in `columns_after`
- [ ] All expected derived columns present in `columns_after`
- [ ] No warnings for valid transformation inputs

## Quality Assessment

- [ ] `QualityReport.completeness_score >= 80` for healthy pipeline
- [ ] `QualityReport.uniqueness_score >= 80` for healthy pipeline
- [ ] `QualityReport.overall_quality_score >= 75` for healthy pipeline
- [ ] `QualityReport.passes_thresholds == True`
- [ ] `column_metrics` populated for every column

## Lineage

- [ ] `LineageRecord.lineage_id` is a valid UUID
- [ ] `LineageRecord.source_checksum` matches `IngestionResult.checksum`
- [ ] `LineageRecord.source_columns` matches ingested columns
- [ ] `LineageRecord.output_columns` matches transformed DataFrame columns
- [ ] `LineageRecord.transformations_applied` lists applied rules

## Audit Trail

- [ ] At least 6 events logged for a full run
- [ ] One event per stage: ingestion, validation, transformation, quality, lineage, pipeline
- [ ] All events have populated `stage`, `action`, `status`, `detail`
- [ ] No `failure` status events

## Metadata Persistence

- [ ] `pipeline_runs` table populated
- [ ] `ingestion_results` table populated
- [ ] `validation_results` table populated
- [ ] `transformation_results` table populated
- [ ] `quality_results` table populated
- [ ] `store.list_runs()` returns at least one entry

## Pipeline Health Score Thresholds

| Score | Status | Recommended Action |
|---|---|---|
| >= 90 | Healthy | No action required |
| 75 - 89 | Acceptable | Review advisory warnings |
| 60 - 74 | Degraded | Address validation or quality failures |
| < 60 | Critical | Halt pipeline; investigate root cause |
