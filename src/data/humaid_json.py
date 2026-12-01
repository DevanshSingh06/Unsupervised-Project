"""Read HumAID source JSON and JSON Lines without changing source files."""

import json
from pathlib import Path
from typing import Any


def load_source_records(path: Path) -> list[dict[str, Any]]:
    """Load a JSON array, JSON object, or JSON Lines source file."""
    text = path.read_text(encoding="utf-8")
    if not text.strip():
        return []

    try:
        payload = json.loads(text)
    except json.JSONDecodeError:
        records: list[Any] = []
        for line_number, line in enumerate(text.splitlines(), start=1):
            if not line.strip():
                continue
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError as error:
                raise ValueError(f"Invalid JSON at {path}, line {line_number}: {error}") from error
    else:
        if isinstance(payload, list):
            records = payload
        elif isinstance(payload, dict) and isinstance(payload.get("data"), list):
            records = payload["data"]
        else:
            records = [payload]

    if not all(isinstance(record, dict) for record in records):
        raise ValueError(f"Every record in {path} must be a JSON object.")
    return records
