"""Minimal JSON Schema (draft-07 subset) validator — stdlib only.

Supports the subset used by this skill's config and output schemas:
``type``, ``enum``, ``const``, ``required``, ``properties``, ``additionalProperties``,
``items``, ``minimum``, ``maximum``, ``minLength``, ``maxLength``, ``pattern``,
``format`` (date/date-time only), and ``$ref`` via local ``$id`` resolution.

This avoids a hard dependency on the ``jsonschema`` package while still giving
fail-fast validation of config and structured outputs.
"""

from __future__ import annotations

import re
from datetime import date, datetime
from typing import Any, Dict, List, Optional, Tuple

from .errors import ValidationError


_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_DATETIME_RE = re.compile(
    r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?(Z|[+-]\d{2}:\d{2})?$"
)


def _resolve_ref(ref: str, root: dict) -> dict:
    """Resolve a local ``$ref`` of the form ``"<$id>"`` against the schema root."""
    if not ref.startswith("#") and not ref.endswith(".json"):
        # Allow plain "<file>.schema.json" internal refs by $id match.
        for node, _ in _walk(root):
            if isinstance(node, dict) and node.get("$id") == ref:
                return node
    if ref == "#":
        return root
    if ref.startswith("#/"):
        cursor: Any = root
        for part in ref[2:].split("/"):
            part = part.replace("~1", "/").replace("~0", "~")
            if isinstance(cursor, dict) and part in cursor:
                cursor = cursor[part]
            else:
                raise ValidationError(f"Cannot resolve $ref {ref!r}")
        return cursor
    # Treat as a local $id within the same document.
    for node, _ in _walk(root):
        if isinstance(node, dict) and node.get("$id") == ref:
            return node
    raise ValidationError(f"Cannot resolve $ref {ref!r}")


def _walk(node: Any, path: str = ""):
    if isinstance(node, dict):
        yield node, path
        for key, value in node.items():
            yield from _walk(value, f"{path}/{key}")
    elif isinstance(node, list):
        for idx, value in enumerate(node):
            yield from _walk(value, f"{path}/{idx}")


def _check_type(value: Any, type_name: str, path: str) -> None:
    checks = {
        "object": lambda v: isinstance(v, dict),
        "array": lambda v: isinstance(v, list),
        "string": lambda v: isinstance(v, str),
        "integer": lambda v: isinstance(v, int) and not isinstance(v, bool),
        "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
        "boolean": lambda v: isinstance(v, bool),
        "null": lambda v: v is None,
    }
    checker = checks.get(type_name)
    if checker is None:
        return  # unknown type → skip
    if not checker(value):
        raise ValidationError(
            f"At {path or '<root>'}: expected type {type_name}, got {type(value).__name__}"
        )


def _validate(value: Any, schema: dict, root: dict, path: str) -> None:
    if not isinstance(schema, dict):
        return

    if "$ref" in schema:
        schema = _resolve_ref(schema["$ref"], root)

    if "const" in schema and value != schema["const"]:
        raise ValidationError(
            f"At {path or '<root>'}: expected const {schema['const']!r}, got {value!r}"
        )

    if "enum" in schema and value not in schema["enum"]:
        raise ValidationError(
            f"At {path or '<root>'}: value {value!r} not in enum {schema['enum']!r}"
        )

    type_spec = schema.get("type")
    if type_spec is not None:
        types = type_spec if isinstance(type_spec, list) else [type_spec]
        matched = False
        for t in types:
            try:
                _check_type(value, t, path)
                matched = True
                break
            except ValidationError:
                continue
        if not matched:
            raise ValidationError(
                f"At {path or '<root>'}: value {value!r} does not match any type in {types!r}"
            )

    if isinstance(value, str):
        if "minLength" in schema and len(value) < schema["minLength"]:
            raise ValidationError(
                f"At {path}: string shorter than minLength {schema['minLength']}"
            )
        if "maxLength" in schema and len(value) > schema["maxLength"]:
            raise ValidationError(
                f"At {path}: string longer than maxLength {schema['maxLength']}"
            )
        if "pattern" in schema and not re.search(schema["pattern"], value):
            raise ValidationError(
                f"At {path}: string {value!r} does not match pattern {schema['pattern']!r}"
            )
        fmt = schema.get("format")
        if fmt == "date" and not _DATE_RE.match(value):
            raise ValidationError(f"At {path}: not a valid date {value!r}")
        if fmt == "date-time" and not _DATETIME_RE.match(value):
            raise ValidationError(f"At {path}: not a valid date-time {value!r}")

    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in schema and value < schema["minimum"]:
            raise ValidationError(f"At {path}: {value} < minimum {schema['minimum']}")
        if "maximum" in schema and value > schema["maximum"]:
            raise ValidationError(f"At {path}: {value} > maximum {schema['maximum']}")

    if isinstance(value, dict):
        required: List[str] = schema.get("required", [])
        missing = [r for r in required if r not in value]
        if missing:
            raise ValidationError(f"At {path}: missing required keys {missing!r}")
        props: Dict[str, dict] = schema.get("properties", {})
        for key, sub in props.items():
            if key in value:
                _validate(value[key], sub, root, f"{path}/{key}")
        if "additionalProperties" in schema and schema["additionalProperties"] is False:
            extra = [k for k in value if k not in props]
            if extra:
                raise ValidationError(f"At {path}: additional properties not allowed {extra!r}")

    if isinstance(value, list) and "items" in schema:
        item_schema = schema["items"]
        for idx, item in enumerate(value):
            _validate(item, item_schema, root, f"{path}/{idx}")

        if "minItems" in schema and len(value) < schema["minItems"]:
            raise ValidationError(f"At {path}: fewer than minItems {schema['minItems']}")


def validate(instance: Any, schema: dict) -> None:
    """Validate ``instance`` against ``schema``; raise ``ValidationError`` on failure."""
    _validate(instance, schema, schema, "")


def collect_errors(instance: Any, schema: dict) -> List[str]:
    """Return a list of validation error messages (empty if valid)."""
    try:
        validate(instance, schema)
        return []
    except ValidationError as exc:
        return [str(exc)]
