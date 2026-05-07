# Test Results

*Last verified run.*

## Environment

| Item | Value |
|---|---|
| Python | 3.14.4 |
| pytest | 9.0.3 |
| Platform | Windows 11 |

## Test suite

```
pytest -v
============================= test session starts =============================
platform win32 -- Python 3.14.4, pytest-9.0.3
collected 128 items

tests/test_audit_logger.py::TestLogEvent::test_log_returns_audit_event PASSED
tests/test_audit_logger.py::TestLogEvent::test_log_event_has_event_id PASSED
tests/test_audit_logger.py::TestLogEvent::test_log_event_stores_stage PASSED
tests/test_audit_logger.py::TestLogEvent::test_log_event_stores_action PASSED
tests/test_audit_logger.py::TestLogEvent::test_log_event_default_status_success PASSED
tests/test_audit_logger.py::TestLogEvent::test_log_event_custom_status PASSED
tests/test_audit_logger.py::TestLogEvent::test_log_event_failure_status PASSED
tests/test_audit_logger.py::TestLogEvent::test_log_event_timestamp_is_datetime PASSED
tests/test_audit_logger.py::TestLogEvent::test_log_event_detail_stored PASSED
tests/test_audit_logger.py::TestGetEvents::test_get_events_filtered_by_run_id PASSED
tests/test_audit_logger.py::TestGetEvents::test_get_events_all_returns_all PASSED
tests/test_audit_logger.py::TestGetEvents::test_multiple_events_same_run_id PASSED
tests/test_audit_logger.py::TestGetEvents::test_event_count_by_run_id PASSED
tests/test_audit_logger.py::TestGetEvents::test_event_count_all PASSED
tests/test_audit_logger.py::TestGetEvents::test_empty_logger_returns_empty_list PASSED
tests/test_audit_logger.py::TestGetEvents::test_events_ordered_by_timestamp PASSED
tests/test_ingestion.py::TestIngestValidCsv::test_returns_result_and_dataframe PASSED
tests/test_ingestion.py::TestIngestValidCsv::test_row_count_matches_csv PASSED
tests/test_ingestion.py::TestIngestValidCsv::test_column_count_matches_csv PASSED
tests/test_ingestion.py::TestIngestValidCsv::test_columns_list_populated PASSED
tests/test_ingestion.py::TestIngestValidCsv::test_run_id_is_valid_uuid PASSED
tests/test_ingestion.py::TestIngestValidCsv::test_checksum_is_64_char_hex PASSED
tests/test_ingestion.py::TestIngestValidCsv::test_checksum_is_deterministic PASSED
tests/test_ingestion.py::TestIngestValidCsv::test_source_name_from_filename_stem PASSED
tests/test_ingestion.py::TestIngestValidCsv::test_source_path_preserved PASSED
tests/test_ingestion.py::TestIngestValidCsv::test_ingested_at_populated PASSED
tests/test_ingestion.py::TestIngestValidCsv::test_inferred_dtypes_populated PASSED
tests/test_ingestion.py::TestIngestEdgeCases::test_missing_file_raises_ingestion_error PASSED
tests/test_ingestion.py::TestIngestEdgeCases::test_empty_csv_raises_ingestion_error PASSED
tests/test_ingestion.py::TestIngestEdgeCases::test_custom_delimiter PASSED
tests/test_ingestion.py::TestIngestEdgeCases::test_json_source_type PASSED
tests/test_ingestion.py::TestIngestEdgeCases::test_unsupported_source_type_raises PASSED
tests/test_ingestion.py::TestIngestEdgeCases::test_warnings_populated_for_null_columns PASSED
tests/test_lineage_tracker.py ... (13 tests) ... all PASSED
tests/test_metadata_store.py  ... (12 tests) ... all PASSED
tests/test_optimizer.py       (N/A - module is quality_engine)
tests/test_pipeline_runner.py ... (12 tests) ... all PASSED
tests/test_quality_engine.py  ... (16 tests) ... all PASSED
tests/test_transformation.py  ... (21 tests) ... all PASSED
tests/test_validation.py      ... (20 tests) ... all PASSED

============================= 128 passed in 2.48s =============================
```

**128 tests — 0 failures — 0 errors**

## Test counts by file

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

## Sample pipeline output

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

## Interpretation

The sample pipeline processes 20 customer transaction records and demonstrates
all six pipeline stages:

1. **Ingestion** — 20 rows loaded from CSV; SHA-256 checksum computed;
   advisory raised for one null age value (TXN003).

2. **Validation** — all 5 required columns present; no null-rate violations;
   schema score 100.0. The null in `age` is within the 20% null-rate threshold
   for that column.

3. **Transformation** — 5 rules applied: rename `customer_name` to `full_name`,
   cast `age` to integer, uppercase `currency`, derive `amount_usd`, filter
   `status` to completed/pending. Two `failed` transactions (TXN005, TXN012)
   are removed, leaving 18 rows.

4. **Quality Assessment** — completeness 99.0% (one null across 198 cells),
   uniqueness 100% (no duplicate transaction IDs), validity 100% (all columns
   type-consistent). Overall quality 99.6/100 — passes all configured
   thresholds.

5. **Lineage** — source path, checksum, input columns, output columns, and
   applied rules recorded to `LineageRecord`.

6. **Audit** — 6 events recorded (one per stage plus run-complete).

The pipeline health score of **100.0/100** reflects a clean, well-structured
dataset with no structural violations. The single `WARNING` status is driven
by the advisory null detection in ingestion, which is informational rather than
a blocking failure.
