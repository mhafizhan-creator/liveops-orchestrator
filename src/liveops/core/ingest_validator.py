"""JSON Schema validation for ingest payloads."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Optional, Union

import jsonschema

DEFAULT_SCHEMA_PATH = Path(__file__).resolve().parents[3] / "schema" / "ingest.json"


class IngestValidator:
    """Validate events against a JSON Schema before they reach the pool."""

    def __init__(
        self,
        schema_path: Optional[Union[str, Path]] = None,
        schema: Optional[dict[str, Any]] = None,
    ) -> None:
        self.schema_path = Path(schema_path) if schema_path else DEFAULT_SCHEMA_PATH
        if schema is not None:
            self.schema = schema
        else:
            with self.schema_path.open(encoding="utf-8") as handle:
                self.schema = json.load(handle)

    def validate(self, payload: Any) -> None:
        """Raise ``ValueError`` with the schema's message when the payload is invalid."""
        if not isinstance(payload, dict):
            raise ValueError("payload must be a dictionary")
        try:
            jsonschema.validate(instance=payload, schema=self.schema)
        except jsonschema.ValidationError as exc:
            raise ValueError(f"invalid event payload: {exc.message}") from exc
