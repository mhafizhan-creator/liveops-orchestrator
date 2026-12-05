"""JSON schema validator for event integrity at ingest."""
import jsonschema
from typing import Optional

class IngestValidator:
    """Schema-based validation for IngestEvent payloads."""
    def __init__(self, schema_path: str = "schema/ingest.json"):
        self.schema_path = schema_path
        with open(self.schema_path) as f:
            self.schema = json.load(f)

    def validate(self, payload: dict[str, object]) -> None:
        if not isinstance(payload, dict):
            raise ValueError("payload must be a dictionary")
        try:
            jsonschema.validate(instance=payload, schema=self.schema)
        except jsonschema.ValidationError as e:
            raise ValueError(f"Invalid event payload: {e.message}") from e
