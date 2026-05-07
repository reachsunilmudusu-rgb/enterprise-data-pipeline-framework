from __future__ import annotations

import hashlib
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

import pandas as pd

from .config import IngestionConfig
from .exceptions import IngestionError


@dataclass
class IngestionResult:
    run_id: str
    source_path: str
    source_name: str
    row_count: int
    column_count: int
    columns: list[str]
    inferred_dtypes: dict[str, str]
    checksum: str
    ingested_at: datetime
    warnings: list[str] = field(default_factory=list)


def ingest(
    path: str,
    config: IngestionConfig | None = None,
) -> tuple[IngestionResult, pd.DataFrame]:
    if config is None:
        config = IngestionConfig()

    try:
        df = _read_source(path, config)
    except IngestionError:
        raise
    except Exception as exc:
        raise IngestionError(f"Failed to read {path}: {exc}") from exc

    if df.empty:
        raise IngestionError(f"Source file is empty: {path}")

    checksum = _sha256(path)
    inferred = {col: str(df[col].dtype) for col in df.columns}
    warnings: list[str] = []
    if df.isnull().values.any():
        null_cols = [c for c in df.columns if df[c].isnull().any()]
        warnings.append(f"Null values detected in: {', '.join(null_cols)}")

    result = IngestionResult(
        run_id=str(uuid.uuid4()),
        source_path=path,
        source_name=Path(path).stem,
        row_count=len(df),
        column_count=len(df.columns),
        columns=list(df.columns),
        inferred_dtypes=inferred,
        checksum=checksum,
        ingested_at=datetime.utcnow(),
        warnings=warnings,
    )
    return result, df


def _read_source(path: str, config: IngestionConfig) -> pd.DataFrame:
    if not Path(path).exists():
        raise IngestionError(f"Source file not found: {path}")

    stype = config.source_type.lower()
    if stype == "csv":
        return pd.read_csv(
            path,
            delimiter=config.delimiter,
            encoding=config.encoding,
            header=0 if config.has_header else None,
        )
    if stype == "json":
        return pd.read_json(path, encoding=config.encoding)
    if stype == "jsonl":
        return pd.read_json(path, lines=True, encoding=config.encoding)
    raise IngestionError(f"Unsupported source_type: {config.source_type!r}")


def _sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()
