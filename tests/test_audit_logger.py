"""Tests for edpf.audit_logger module."""

from __future__ import annotations

import uuid
from datetime import datetime

import pytest

from edpf.audit_logger import AuditEvent, AuditLogger


class TestLogEvent:
    def test_log_returns_audit_event(self, tmp_db):
        logger = AuditLogger(tmp_db)
        event = logger.log("run-1", "ingestion", "load_source")
        assert isinstance(event, AuditEvent)

    def test_log_event_has_event_id(self, tmp_db):
        logger = AuditLogger(tmp_db)
        event = logger.log("run-1", "ingestion", "load_source")
        parsed = uuid.UUID(event.event_id)
        assert str(parsed) == event.event_id

    def test_log_event_stores_stage(self, tmp_db):
        logger = AuditLogger(tmp_db)
        event = logger.log("run-1", "validation", "validate_schema")
        assert event.stage == "validation"

    def test_log_event_stores_action(self, tmp_db):
        logger = AuditLogger(tmp_db)
        event = logger.log("run-1", "ingestion", "load_source")
        assert event.action == "load_source"

    def test_log_event_default_status_success(self, tmp_db):
        logger = AuditLogger(tmp_db)
        event = logger.log("run-1", "ingestion", "load_source")
        assert event.status == "success"

    def test_log_event_custom_status(self, tmp_db):
        logger = AuditLogger(tmp_db)
        event = logger.log("run-1", "quality", "assess", status="warning")
        assert event.status == "warning"

    def test_log_event_failure_status(self, tmp_db):
        logger = AuditLogger(tmp_db)
        event = logger.log("run-1", "pipeline", "run", status="failure")
        assert event.status == "failure"

    def test_log_event_timestamp_is_datetime(self, tmp_db):
        logger = AuditLogger(tmp_db)
        event = logger.log("run-1", "ingestion", "load_source")
        assert isinstance(event.timestamp, datetime)

    def test_log_event_detail_stored(self, tmp_db):
        logger = AuditLogger(tmp_db)
        event = logger.log("run-1", "ingestion", "load_source", detail="20 rows loaded")
        assert event.detail == "20 rows loaded"


class TestGetEvents:
    def test_get_events_filtered_by_run_id(self, tmp_db):
        logger = AuditLogger(tmp_db)
        logger.log("run-A", "ingestion", "load")
        logger.log("run-B", "ingestion", "load")
        events_a = logger.get_events("run-A")
        assert len(events_a) == 1
        assert all(e.run_id == "run-A" for e in events_a)

    def test_get_events_all_returns_all(self, tmp_db):
        logger = AuditLogger(tmp_db)
        logger.log("run-A", "s1", "a1")
        logger.log("run-B", "s2", "a2")
        logger.log("run-A", "s3", "a3")
        assert len(logger.get_events()) == 3

    def test_multiple_events_same_run_id(self, tmp_db):
        logger = AuditLogger(tmp_db)
        for stage in ["ingestion", "validation", "transformation", "quality"]:
            logger.log("run-1", stage, "execute")
        events = logger.get_events("run-1")
        assert len(events) == 4

    def test_event_count_by_run_id(self, tmp_db):
        logger = AuditLogger(tmp_db)
        logger.log("run-X", "s", "a")
        logger.log("run-X", "s", "b")
        logger.log("run-Y", "s", "c")
        assert logger.event_count("run-X") == 2

    def test_event_count_all(self, tmp_db):
        logger = AuditLogger(tmp_db)
        for i in range(5):
            logger.log(f"run-{i}", "s", "a")
        assert logger.event_count() == 5

    def test_empty_logger_returns_empty_list(self, tmp_db):
        logger = AuditLogger(tmp_db)
        assert logger.get_events() == []

    def test_events_ordered_by_timestamp(self, tmp_db):
        logger = AuditLogger(tmp_db)
        logger.log("run-1", "stage1", "action")
        logger.log("run-1", "stage2", "action")
        logger.log("run-1", "stage3", "action")
        events = logger.get_events("run-1")
        timestamps = [e.timestamp for e in events]
        assert timestamps == sorted(timestamps)
