# Architecture

## Overview

The Enterprise Data Pipeline Framework (EDPF) is a local-execution reference
implementation of the three-layer pipeline architecture described in
*PyHadoopLake: A Python-Native Framework for Building Scalable Lakehouse
Architectures on Hadoop* (IJRPETM, 2022).

The framework replaces the Hadoop/PySpark/Delta Lake stack with portable Python
(Pandas + SQLite) so that the architecture can be studied, tested, and extended
without distributed infrastructure.

---

## Layered architecture

```
Data Sources (CSV / JSON / JSONL)
          |
          v
  [ INGESTION LAYER ]
    - Column validation and schema inference
    - SHA-256 checksum for source integrity
    - UUID run ID assignment
          |
          v
  [ VALIDATION LAYER ]
    - Required-column presence check
    - Per-column dtype, null-rate, range, and allowed-value checks
    - Schema score (0-100) and is_valid flag
          |
          v
  [ TRANSFORMATION LAYER ]
    - Declarative rule engine: rename / cast / filter / derive / drop /
      fill_null / uppercase
    - Composable, testable functions — each rule is independent
    - Rows-before/after and columns-before/after tracked
          |
          v
  [ QUALITY ENGINE ]
    - Completeness score  (null rate across all cells)
    - Uniqueness score    (key-column duplicate rate)
    - Validity score      (dtype consistency per column)
    - Weighted overall quality score (0-100)
          |
          v
  [ SERVING LAYER (Metadata Catalog + Lineage) ]
    - MetadataStore  — SQLite-backed catalog of all run results
    - LineageTracker — input/output schema and transformations per run
    - AuditLogger    — immutable stage-by-stage event trail
          |
          v
  PipelineRunResult
    - run_id, health_score, status, all stage results
```

---

## Module responsibilities

| Module | Layer | Responsibility |
|---|---|---|
| `ingestion.py` | Ingestion | Read CSV/JSON/JSONL, infer schema, emit checksum |
| `validation.py` | Ingestion | Enforce schema constraints, compute schema score |
| `transformation.py` | Transformation | Apply declarative rules, track row/col changes |
| `quality_engine.py` | Transformation | Completeness, uniqueness, validity scoring |
| `lineage_tracker.py` | Serving | Record source→output lineage per run |
| `audit_logger.py` | Serving | Stage-by-stage audit event log |
| `metadata_store.py` | Serving | Persist all run results to SQLite catalog |
| `pipeline_runner.py` | Orchestration | Coordinate all stages end-to-end |
| `config.py` | Cross-cutting | Pydantic models for YAML-driven configuration |
| `exceptions.py` | Cross-cutting | Typed exception hierarchy |

---

## Data flow

```
load_config(pipeline_config.yaml)
      |
      v
run_pipeline(source_path, config)
      |
      +---> ingest()           --> IngestionResult + DataFrame
      +---> validate()         --> ValidationReport
      +---> transform()        --> TransformationResult + DataFrame
      +---> assess_quality()   --> QualityReport
      +---> tracker.create()   --> LineageRecord
      +---> logger.log()       --> AuditEvent (×6)
      +---> store.save_*()     --> SQLite
      |
      v
PipelineRunResult
  .run_id           -- UUID identifying this execution
  .health_score     -- 0-100 composite indicator
  .status           -- success | warning | failure
  .audit_event_count
  .lineage_id
```

---

## Health score formula

```
score = 100
score -= (missing_columns  / expected_columns) * 25    # validation penalty
score -= (null_violations   / expected_columns) * 10   # null rate penalty
score -= max(0, (80 - completeness_score) / 80) * 20   # quality penalty
score -= max(0, (80 - uniqueness_score)   / 80) * 15   # uniqueness penalty
score  = clamp(score, 0, 100)
```

Thresholds:

| Score | Status |
|---|---|
| >= 90 | Healthy — no action required |
| 75 – 89 | Acceptable — review advisory flags |
| 60 – 74 | Degraded — address validation or quality issues |
| < 60 | Critical — immediate remediation required |

---

## Configuration

All pipeline behaviour is controlled by a single YAML file loaded via
`load_config()`. Key sections:

- **ingestion** — file format, delimiter, encoding
- **validation** — required columns, per-column schemas, null-rate threshold
- **transformation** — ordered list of declarative rules
- **quality** — score thresholds and key columns for uniqueness
- **storage** — SQLite paths for metadata, lineage, and audit databases

See `examples/pipeline_config.yaml` for a fully annotated example.
