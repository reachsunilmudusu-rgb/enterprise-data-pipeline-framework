"""End-to-end pipeline demonstration using the enterprise-data-pipeline-framework."""

from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from edpf.config import load_config
from edpf.pipeline_runner import run_pipeline

CONFIG_PATH = Path(__file__).parent / "pipeline_config.yaml"
DATA_PATH = Path(__file__).parent / "sample_input.csv"


def _bar(width: int = 64) -> str:
    return "=" * width


def main() -> None:
    config = load_config(str(CONFIG_PATH))
    result = run_pipeline(str(DATA_PATH), config)

    r = result

    print(_bar())
    print("  Enterprise Data Pipeline Framework - Pipeline Execution")
    print(_bar())

    # ── Stage 1: Ingestion ────────────────────────────────────────────────────
    ing = r.ingestion
    print("\n[1] Data Ingestion")
    print(f"    run_id        : {r.run_id}")
    print(f"    source        : {ing.source_name}")
    print(f"    rows loaded   : {ing.row_count}")
    print(f"    columns       : {ing.column_count}")
    print(f"    checksum      : {ing.checksum[:16]}...")
    if ing.warnings:
        for w in ing.warnings:
            print(f"    ADVISORY      : {w}")

    # ── Stage 2: Validation ───────────────────────────────────────────────────
    val = r.validation
    print("\n[2] Schema Validation")
    print(f"    schema score  : {val.schema_score}")
    print(f"    required cols : {val.total_columns_expected}")
    print(f"    missing cols  : {len(val.missing_columns)}")
    print(f"    null violations: {len(val.null_rate_violations)}")
    invalid_vals = [
        cr for cr in val.column_results if cr.invalid_values
    ]
    if invalid_vals:
        for cr in invalid_vals:
            print(
                f"    INVALID [{cr.column}]: {', '.join(cr.invalid_values[:5])}"
            )
    status_label = "VALID" if val.is_valid else "WARNINGS"
    print(f"    status        : {status_label}")

    # ── Stage 3: Transformation ───────────────────────────────────────────────
    tx = r.transformation
    print("\n[3] Data Transformation")
    print(f"    rules applied : {len(tx.rules_applied)}")
    print(f"    rows before   : {tx.rows_before}")
    print(f"    rows after    : {tx.rows_after}")
    print(f"    rows dropped  : {tx.rows_dropped}")
    if tx.columns_added:
        print(f"    columns added : {', '.join(tx.columns_added)}")
    if tx.columns_renamed:
        for old, new in tx.columns_renamed.items():
            print(f"    renamed       : {old} -> {new}")

    # ── Stage 4: Quality Assessment ───────────────────────────────────────────
    qr = r.quality
    print("\n[4] Quality Assessment")
    print(f"    completeness  : {qr.completeness_score:.1f}%")
    print(f"    uniqueness    : {qr.uniqueness_score:.1f}%")
    print(f"    validity      : {qr.validity_score:.1f}%")
    print(f"    overall score : {qr.overall_quality_score:.1f}/100")
    print(f"    duplicate rows: {qr.duplicate_row_count}")
    if qr.issues:
        for issue in qr.issues:
            print(f"    ISSUE         : {issue}")
    q_label = "PASSES ALL THRESHOLDS" if qr.passes_thresholds else "BELOW THRESHOLD"
    print(f"    status        : {q_label}")

    # ── Stage 5: Lineage ─────────────────────────────────────────────────────
    print("\n[5] Lineage Recorded")
    print(f"    lineage_id    : {r.lineage_id}")

    # ── Summary ───────────────────────────────────────────────────────────────
    print("\n" + _bar())
    print("  PIPELINE SUMMARY")
    print(_bar())
    print(f"  Run ID          : {r.run_id}")
    print(f"  Pipeline        : {r.pipeline_name}")
    print(f"  Source          : {ing.source_name} ({ing.row_count} rows)")
    print(f"  Processed       : {tx.rows_after} rows")
    print(f"  Schema score    : {val.schema_score}/100")
    print(f"  Quality score   : {qr.overall_quality_score:.1f}/100")
    print(f"  Health score    : {r.health_score}/100")
    print(f"  Audit events    : {r.audit_event_count}")
    print(f"  Warnings        : {len(r.warnings)}")
    print(f"  Status          : {r.status.upper()}")
    print(_bar())


if __name__ == "__main__":
    main()
