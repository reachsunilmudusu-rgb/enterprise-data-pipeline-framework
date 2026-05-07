# Article Mapping

Maps the published paper's concepts to implementation modules.

> This framework was originally conceptualized on 2022-11-11 and later
> formalized as a GitHub reference implementation based on the published
> article.

**Reference:**
*PyHadoopLake: A Python-Native Framework for Building Scalable Lakehouse
Architectures on Hadoop.*
Sunil Kumar Mudusu. IJRPETM, Vol. 5 Issue 5, Sep–Oct 2022.
DOI: https://doi.org/10.15662/IJRPETM.2022.0505007
https://www.ijrpetm.com/index.php/IJRPETM/article/view/473

---

## Paper concept → implementation

| Paper concept | Module | Notes |
|---|---|---|
| **Ingestion Layer** — connector abstraction, schema inference, landing zone | `ingestion.py` | Reads CSV/JSON/JSONL via Pandas; infers dtypes; generates SHA-256 checksum; assigns UUID run ID |
| **Transformation Layer** — declarative ETL, composable functions | `transformation.py` | YAML-driven rule engine: rename, cast, filter, derive, drop, fill_null, uppercase |
| **Serving Layer** — metadata catalog, schema evolution | `metadata_store.py` | SQLite-backed catalog storing ingestion, validation, transformation, and quality results per run |
| **Lineage module** — input/output schema tracking, auditability | `lineage_tracker.py` | Records source path, checksum, row counts, column lists, and applied transformations |
| **Monitoring module** — pipeline execution metrics | `audit_logger.py` | Stage-by-stage audit event trail with timestamps and status |
| **Validation** — schema enforcement | `validation.py` | Required-column checks, per-column dtype/null-rate/range/allowed-value enforcement |
| **Quality profiling** (future work in paper) | `quality_engine.py` | Completeness, uniqueness, and validity scores; weighted composite quality score (0-100) |
| **Declarative configuration** | `config.py` + YAML | Pydantic models; all thresholds and rules in `pipeline_config.yaml` |
| **Pipeline orchestration** | `pipeline_runner.py` | Coordinates all six stages; computes health score; persists to all stores |

---

## Three-layer mapping

The paper defines a three-layer architecture on Hadoop:

```
Paper Layer        EDPF Module(s)          Notes
─────────────────────────────────────────────────────────────────────
Ingestion Layer    ingestion.py            Pandas DataFrameReader
                   validation.py           Schema enforcement
Transformation     transformation.py       Declarative rule engine
Layer              quality_engine.py       Quality profiling
Serving Layer      metadata_store.py       Catalog persistence
                   lineage_tracker.py      Lineage records
                   audit_logger.py         Audit trail
```

---

## Design decisions aligned with the paper

**Why Pandas instead of PySpark?**
The paper's methodology requires PySpark for distributed processing at scale.
This reference implementation replaces PySpark with Pandas to eliminate the
Hadoop cluster dependency, making the architectural concepts runnable locally.
The pipeline interfaces (ingest → validate → transform → quality → serve) are
identical to those described in the paper.

**Why SQLite instead of HDFS + Delta Lake?**
Delta Lake on HDFS provides ACID transaction guarantees in the paper's serving
layer. SQLite provides equivalent transactional guarantees (ACID) in a
self-contained file, making the metadata catalog semantics identical without
requiring HDFS.

**Why a declarative rule engine?**
The paper introduces a *declarative transformation specification language*
written in Python. The `TransformationConfig.rules` list in this implementation
realises that concept: each rule is a named type with parameters, composable
in YAML, and independently testable.

**Why a schema score separate from a quality score?**
The paper separates the ingestion/validation stage from the transformation/quality
stage. `ValidationReport.schema_score` covers structural conformance (column
presence, dtype, null rate). `QualityReport.overall_quality_score` covers data
content quality (completeness, uniqueness, validity). These map to the paper's
schema inference and quality profiling capabilities respectively.

**Why lineage is a separate module?**
The paper explicitly identifies the lineage module as a cross-cutting concern
that records input schema, output schema, and transformation parameters
independently of the business logic. `lineage_tracker.py` realises this as a
separate class with its own SQLite backend, so lineage records are queryable
independently of run results.
