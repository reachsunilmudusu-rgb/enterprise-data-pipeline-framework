# Implementation Design

## Guiding principles

1. **Declarative over imperative** — pipeline behaviour is controlled by YAML,
   not code changes. Adding a new transformation means adding a rule to the
   config, not editing source files.

2. **Composable stages** — each stage (`ingest`, `validate`, `transform`,
   `assess_quality`) is a pure function. Stages can be called individually in
   tests or combined in `run_pipeline`.

3. **Typed results** — every stage returns a dataclass with explicit fields.
   No dict returns, no untyped state. `PipelineRunResult` aggregates all stage
   outputs in one place.

4. **Separation of concerns** — business logic (transformation), observability
   (audit logging), and persistence (metadata catalog) are separate modules
   with no cross-dependencies between them.

5. **Minimal dependencies** — Pandas, Pydantic, PyYAML, and the Python standard
   library are sufficient. No Spark, no Hadoop, no external services.

---

## Configuration model (Pydantic v2)

`PipelineConfig` is the single source of truth for all pipeline behaviour:

```
PipelineConfig
  .pipeline_name
  .version
  .ingestion      : IngestionConfig
  .validation     : ValidationConfig   (required_columns, column_schemas, max_null_rate)
  .transformation : TransformationConfig  (ordered list of TransformRule)
  .quality        : QualityConfig      (min thresholds, key_columns)
  .storage        : StorageConfig      (db paths for metadata / lineage / audit)
```

`ColumnSchema` inside `ValidationConfig` allows per-column constraints:

```
ColumnSchema
  .name
  .dtype           -- string | integer | float | date | boolean
  .nullable
  .allowed_values  -- optional explicit value set
  .min_value       -- optional numeric lower bound
  .max_value       -- optional numeric upper bound
```

`TransformRule` is the unit of transformation:

```
TransformRule
  .type    -- rename | cast | filter | derive | drop | fill_null | uppercase
  .params  -- dict of type-specific parameters
```

---

## Transformation rule engine

Rules are applied sequentially in the order specified in the config. Each rule
is dispatched by type in `_apply_rule()`:

| Rule type | Key params | Effect |
|---|---|---|
| `rename` | `columns: {old: new, ...}` | Rename one or more columns |
| `cast` | `column`, `dtype` | Coerce column to target dtype |
| `filter` | `column`, `operator`, `value` | Retain rows matching predicate |
| `derive` | `output_column`, `expression` | Add computed column via `df.eval()` |
| `drop` | `columns: [...]` | Remove named columns |
| `fill_null` | `column`, `value` | Replace nulls with fill value |
| `uppercase` | `column` | Apply `.str.upper()` to string column |

Filter operators: `eq`, `ne`, `gt`, `gte`, `lt`, `lte`, `in`, `notin`,
`notnull`, `isnull`.

Unknown rule types are silently skipped and logged as a warning in the result.

---

## Quality scoring

```
total_cells         = rows × columns
null_rate           = null_cells / total_cells

completeness_score  = max(0, 100 - null_rate × 200)
uniqueness_score    = max(0, 100 - key_dup_rate × 500)
validity_score      = type_consistent_columns / total_columns × 100

overall_quality     = completeness × 0.4 + uniqueness × 0.3 + validity × 0.3
```

A column is *type-consistent* if its Pandas dtype is non-object, or if it is
an object dtype containing only `str` values.

---

## Persistence design

All three stores (MetadataStore, LineageTracker, AuditLogger) use a single
persistent SQLite connection per instance. This ensures correctness for both
file-based and in-memory (`:memory:`) databases.

Tables:

```
MetadataStore:     pipeline_runs, ingestion_results, validation_results,
                   transformation_results, quality_results
LineageTracker:    lineage_records
AuditLogger:       audit_events
```

All tables use `INSERT OR REPLACE` semantics so re-running a pipeline with
the same `run_id` updates rather than duplicates records.

---

## Extending the framework

**Add a new transformation rule:**
1. Add the rule type to `_apply_rule()` in `transformation.py`
2. Add a test to `test_transformation.py`
3. Add the rule to `pipeline_config.yaml` if needed for the sample pipeline

**Add a new validation constraint:**
1. Add the constraint to `ColumnSchema` in `config.py`
2. Implement the check in `validate()` in `validation.py`
3. Add a test to `test_validation.py`

**Add a new quality metric:**
1. Add the metric to `QualityReport` in `quality_engine.py`
2. Compute it in `assess_quality()`
3. Update `_health_score()` in `pipeline_runner.py` if it should affect health
4. Add a test to `test_quality_engine.py`
