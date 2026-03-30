"""Dynamic Pydantic model builder for Blueprint schema validation.

Converts Blueprint schema dicts into Pydantic models that can validate
entity property data at runtime. Used in Phase 2 for entity validation.
"""

from enum import Enum as StdEnum
from typing import Any, Optional

from pydantic import Field, create_model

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

    Args:
        schema: Dict with keys ``properties`` (dict of PropertyDefinition-like dicts)
                and ``required`` (list of str).

    Returns:
        A dynamically-created Pydantic model class.
    """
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
                fields[prop_name] = (Optional[field_type], field_info)
            else:
                fields[prop_name] = (Optional[field_type], None)

    return create_model("DynamicEntityValidator", **fields)
