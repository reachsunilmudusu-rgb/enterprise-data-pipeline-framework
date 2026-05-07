# Enterprise Data Pipeline Framework

A production-style reference implementation of the three-layer data pipeline
architecture described in the published article *PyHadoopLake: A Python-Native
Framework for Building Scalable Lakehouse Architectures on Hadoop*, demonstrating
declarative ETL, schema-aware validation, quality scoring, lineage tracking,
and audit logging.

> This framework was originally conceptualized on 2022-11-11 and later
> formalized as a GitHub reference implementation based on the published
> article.

**Published article reference:**
*PyHadoopLake: A Python-Native Framework for Building Scalable Lakehouse
Architectures on Hadoop.*
Sunil Kumar Mudusu. IJRPETM, Vol. 5 Issue 5, Sep-Oct 2022.
DOI: https://doi.org/10.15662/IJRPETM.2022.0505007
https://www.ijrpetm.com/index.php/IJRPETM/article/view/473

---

## What this demonstrates

- CSV/JSON ingestion with SHA-256 checksum and UUID run ID
- Declarative YAML-driven transformation rules (rename, cast, filter, derive, drop)
- Schema validation with per-column dtype, null-rate, range, and allowed-value checks
- Three-dimensional data quality scoring: completeness, uniqueness, validity
- Composite pipeline health score (0-100) with threshold-based status
- SQLite-backed metadata catalog with full run history
- Lineage tracking: source schema -> transformations applied -> output schema
- Immutable audit event trail (one event per pipeline stage)
- 128 pytest tests covering all eight modules

---

## Architecture overview

```
Data Source (CSV / JSON)
        |
        v
  Ingestion        -- schema inference, SHA-256 checksum, UUID run ID
        |
        v
  Validation       -- column presence, dtype, null rate, range, allowed values
        |
        v
  Transformation   -- rename / cast / filter / derive / drop / uppercase
        |
        v
  Quality Engine   -- completeness, uniqueness, validity scores
        |
        v
  Lineage Tracker  -- source and output schema, transformations applied
        |
        v
  Audit Logger  +  Metadata Store   -- SQLite-backed persistence
        |
        v
  PipelineRunResult
    health_score / status / run_id
```

See `docs/architecture.md` and `docs/article_mapping.md` for full details.

---

## Installation

**Requirements:** Python 3.11+

```bash
git clone https://github.com/reachsunilmudusu-rgb/enterprise-data-pipeline-framework.git
cd enterprise-data-pipeline-framework

python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

pip install -e ".[dev]"
```

---

## Quick start

```bash
python examples/sample_pipeline.py
```

The pipeline processes `examples/sample_input.csv` (20 customer transactions)
against `examples/pipeline_config.yaml` and prints a full execution summary.

---

## Example output

```
================================================================
  Enterprise Data Pipeline Framework - Pipeline Execution
================================================================

[1] Data Ingestion
    run_id        : 58b9616e-be11-4224-93ba-5408cf717987
    source        : sample_input
    rows loaded   : 20
    columns       : 10
    checksum      : 4fd5a89678e6433c...
    ADVISORY      : Null values detected in: age

[2] Schema Validation
    schema score  : 100.0
    required cols : 5
    missing cols  : 0
    null violations: 0
    status        : VALID

[3] Data Transformation
    rules applied : 5
    rows before   : 20
    rows after    : 18
    rows dropped  : 2
    columns added : amount_usd
    renamed       : customer_name -> full_name

[4] Quality Assessment
    completeness  : 99.0%
    uniqueness    : 100.0%
    validity      : 100.0%
    overall score : 99.6/100
    duplicate rows: 0
    status        : PASSES ALL THRESHOLDS

[5] Lineage Recorded
    lineage_id    : 889dd6ae-cec9-4e13-949f-ccc3c0598623

================================================================
  PIPELINE SUMMARY
================================================================
  Run ID          : 58b9616e-be11-4224-93ba-5408cf717987
  Pipeline        : customer_transactions
  Source          : sample_input (20 rows)
  Processed       : 18 rows
  Schema score    : 100.0/100
  Quality score   : 99.6/100
  Health score    : 100.0/100
  Audit events    : 6
  Warnings        : 1
  Status          : WARNING
================================================================
```

Full output in `docs/test_results.md`.

---

## Tests

```bash
pytest -q
```

**128 tests - 0 failures** across all eight modules:

| Test file | Tests |
|---|---|
| test_audit_logger.py | 16 |
| test_ingestion.py | 17 |
| test_lineage_tracker.py | 13 |
| test_metadata_store.py | 12 |
| test_pipeline_runner.py | 12 |
| test_quality_engine.py | 16 |
| test_transformation.py | 21 |
| test_validation.py | 21 |

---

## Pipeline configuration

Edit `examples/pipeline_config.yaml` to configure:

- Source format and encoding
- Required columns and per-column schema constraints
- Ordered transformation rules
- Quality score thresholds and key columns
- SQLite database paths for metadata, lineage, and audit

See `docs/implementation_design.md` for the full config schema.

---

## Verification checklist

A pipeline run is healthy when:

- [ ] `ValidationReport.is_valid == True`
- [ ] `ValidationReport.schema_score >= 80`
- [ ] `QualityReport.completeness_score >= 80`
- [ ] `QualityReport.uniqueness_score >= 80`
- [ ] `QualityReport.passes_thresholds == True`
- [ ] `PipelineRunResult.health_score >= 80`
- [ ] `PipelineRunResult.audit_event_count >= 6`
- [ ] Lineage record present for the run

Full checklist in `docs/verification_checklist.md`.

---

## Repository structure

```
enterprise-data-pipeline-framework/
  src/edpf/
    ingestion.py       -- CSV/JSON loading, schema inference, checksum
    validation.py      -- column constraints, null rates, schema score
    transformation.py  -- declarative rule engine
    quality_engine.py  -- completeness, uniqueness, validity scoring
    lineage_tracker.py -- source-to-output lineage recording
    audit_logger.py    -- immutable event trail
    metadata_store.py  -- SQLite run catalog
    pipeline_runner.py -- end-to-end orchestration, health score
    config.py          -- Pydantic configuration models
    exceptions.py      -- typed exception hierarchy
  examples/
    sample_pipeline.py       -- end-to-end pipeline demo
    sample_input.csv         -- 20-row customer transaction dataset
    pipeline_config.yaml     -- fully annotated pipeline configuration
  tests/                     -- 128 pytest tests
  docs/                      -- architecture, article mapping, design, results
```

---

## License

MIT License - see `LICENSE`.

---

## Citation

*PyHadoopLake: A Python-Native Framework for Building Scalable Lakehouse
Architectures on Hadoop.*
Sunil Kumar Mudusu. International Journal of Research Publications in
Engineering, Technology and Management (IJRPETM), Vol. 5 Issue 5, Sep-Oct 2022.
DOI: https://doi.org/10.15662/IJRPETM.2022.0505007
https://www.ijrpetm.com/index.php/IJRPETM/article/view/473
