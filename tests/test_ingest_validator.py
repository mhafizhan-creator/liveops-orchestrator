"""Tests for JSON Schema ingest validation."""
import json

import pytest

from liveops.core.ingest_validator import DEFAULT_SCHEMA_PATH, IngestValidator


def test_default_schema_file_exists_and_accepts_valid_event():
    assert DEFAULT_SCHEMA_PATH.is_file()
    validator = IngestValidator()
    validator.validate({"id": "evt-1", "payload": {"level": "P1"}, "priority": 2})


def test_missing_id_rejected():
    with pytest.raises(ValueError, match="invalid event payload"):
        IngestValidator().validate({"payload": {}})


def test_unknown_field_rejected():
    with pytest.raises(ValueError):
        IngestValidator().validate({"id": "x", "surprise": True})


def test_non_dict_rejected():
    with pytest.raises(ValueError, match="must be a dictionary"):
        IngestValidator().validate(["not", "a", "dict"])


def test_custom_inline_schema():
    validator = IngestValidator(schema={"type": "object", "required": ["level"]})
    validator.validate({"level": "P1"})
    with pytest.raises(ValueError):
        validator.validate({})


def test_schema_path_argument(tmp_path):
    path = tmp_path / "schema.json"
    path.write_text(json.dumps({"type": "object", "required": ["id"]}), encoding="utf-8")
    validator = IngestValidator(schema_path=path)
    assert validator.schema_path == path
    validator.validate({"id": "a"})
