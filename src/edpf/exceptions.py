class EDPFError(Exception):
    """Base exception for all EDPF errors."""


class IngestionError(EDPFError):
    """Raised when data ingestion fails."""


class ValidationError(EDPFError):
    """Raised when schema or constraint validation fails."""


class TransformationError(EDPFError):
    """Raised when a transformation rule cannot be applied."""


class QualityCheckError(EDPFError):
    """Raised when the quality assessment engine encounters an error."""


class PipelineConfigError(EDPFError):
    """Raised when pipeline configuration is invalid."""


class MetadataStoreError(EDPFError):
    """Raised when metadata persistence fails."""


class LineageError(EDPFError):
    """Raised when lineage recording or retrieval fails."""


class AuditLogError(EDPFError):
    """Raised when an audit event cannot be persisted."""
