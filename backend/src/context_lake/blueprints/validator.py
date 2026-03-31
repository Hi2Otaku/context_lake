"""Dynamic Pydantic model builder for Blueprint schema validation.

Converts Blueprint schema dicts into Pydantic models that can validate
entity property data at runtime. Used in Phase 2 for entity validation.
"""

import json
from enum import Enum as StdEnum
from typing import Any, Optional

from pydantic import Field, create_model

# Module-level cache: JSON-serialized schema -> Pydantic model class
_validator_cache: dict[str, type] = {}

PROPERTY_TYPE_MAP: dict[str, type] = {
    "string": str,
    "number": float,
    "boolean": bool,
    "array": list,
    "object": dict,
}

FORMAT_TYPE_MAP: dict[str, tuple[type, Any]] = {
    "url": (str, Field(pattern=r"^https?://.*")),
    "email": (str, Field(pattern=r"^[^@]+@[^@]+\.[^@]+$")),
    "datetime": (str, None),  # ISO 8601 string
    "markdown": (str, None),
    "user": (str, None),
    "team": (str, None),
}


def build_validator_model(schema: dict) -> type:
    """Convert Blueprint schema dict into a Pydantic model for entity validation.

    Uses a module-level cache keyed by deterministic JSON serialization of
    the schema dict. Cache hits return the existing model class directly.

    Args:
        schema: Dict with keys ``properties`` (dict of PropertyDefinition-like dicts)
                and ``required`` (list of str).

    Returns:
        A dynamically-created Pydantic model class.
    """
    cache_key = json.dumps(schema, sort_keys=True)
    if cache_key in _validator_cache:
        return _validator_cache[cache_key]

    fields: dict[str, Any] = {}
    required_fields = set(schema.get("required", []))

    for prop_name, prop_def in schema.get("properties", {}).items():
        prop_type = prop_def["type"]
        fmt = prop_def.get("format")

        # Handle enum constraint
        if prop_def.get("enum"):
            enum_cls = StdEnum(f"{prop_name}_enum", {v: v for v in prop_def["enum"]})
            field_type: type = enum_cls
            field_info = None
        elif fmt and fmt in FORMAT_TYPE_MAP:
            field_type, field_info = FORMAT_TYPE_MAP[fmt]
        else:
            field_type = PROPERTY_TYPE_MAP.get(prop_type, str)
            field_info = None

        if prop_name in required_fields:
            if field_info:
                fields[prop_name] = (field_type, field_info)
            else:
                fields[prop_name] = (field_type, ...)
        else:
            if field_info:
                # Clone field constraints but add default=None for optional fields.
                # Without this, Pydantic treats Field(pattern=...) as required even
                # when the type annotation is Optional.
                field_kwargs = {}
                if hasattr(field_info, "metadata"):
                    for meta in field_info.metadata:
                        if hasattr(meta, "pattern"):
                            field_kwargs["pattern"] = meta.pattern
                fields[prop_name] = (Optional[field_type], Field(default=None, **field_kwargs))
            else:
                fields[prop_name] = (Optional[field_type], None)

    model = create_model("DynamicEntityValidator", **fields)
    _validator_cache[cache_key] = model
    return model


def invalidate_validator_cache(schema: dict | None = None) -> None:
    """Invalidate cached validator models.

    Args:
        schema: If provided, remove only the cache entry for this schema.
                If None, clear the entire cache.
    """
    if schema is None:
        _validator_cache.clear()
    else:
        cache_key = json.dumps(schema, sort_keys=True)
        _validator_cache.pop(cache_key, None)


def get_cache_size() -> int:
    """Return the number of cached validator models (for testing)."""
    return len(_validator_cache)
