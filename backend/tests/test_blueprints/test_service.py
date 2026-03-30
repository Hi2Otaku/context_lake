"""Unit tests for Blueprint service schema validation logic."""

import pytest

from context_lake.blueprints.schemas import (
    BlueprintCreate,
    BlueprintUpdate,
    PropertyDefinition,
    PropertyFormat,
    PropertyType,
    SchemaDefinition,
)
from context_lake.blueprints.service import BlueprintService
from context_lake.blueprints.repository import BlueprintRepository
from context_lake.exceptions import ValidationError


def _make_schema_with_property(
    prop_type: str,
    prop_format: str | None = None,
    prop_enum: list[str] | None = None,
) -> SchemaDefinition:
    """Create a SchemaDefinition with a single 'test_prop' property."""
    prop = {"type": prop_type, "title": "Test Property"}
    if prop_format:
        prop["format"] = prop_format
    if prop_enum:
        prop["enum"] = prop_enum
    return SchemaDefinition(
        properties={"test_prop": PropertyDefinition(**prop)},
        required=[],
    )


class TestPropertyTypeValidation:
    """Test that all property types pass schema validation."""

    def _validate(self, schema: SchemaDefinition):
        """Use BlueprintService._validate_schema directly."""
        service = BlueprintService.__new__(BlueprintService)
        service._validate_schema(schema)

    def test_property_types_string(self):
        schema = _make_schema_with_property("string")
        self._validate(schema)  # Should not raise

    def test_property_types_number(self):
        schema = _make_schema_with_property("number")
        self._validate(schema)

    def test_property_types_boolean(self):
        schema = _make_schema_with_property("boolean")
        self._validate(schema)

    def test_property_types_array(self):
        schema = _make_schema_with_property("array")
        self._validate(schema)

    def test_property_types_object(self):
        schema = _make_schema_with_property("object")
        self._validate(schema)

    def test_property_format_url(self):
        schema = _make_schema_with_property("string", prop_format="url")
        self._validate(schema)

    def test_property_format_email(self):
        schema = _make_schema_with_property("string", prop_format="email")
        self._validate(schema)

    def test_property_format_datetime(self):
        schema = _make_schema_with_property("string", prop_format="datetime")
        self._validate(schema)

    def test_property_format_markdown(self):
        schema = _make_schema_with_property("string", prop_format="markdown")
        self._validate(schema)

    def test_property_format_user(self):
        schema = _make_schema_with_property("string", prop_format="user")
        self._validate(schema)

    def test_property_format_team(self):
        schema = _make_schema_with_property("string", prop_format="team")
        self._validate(schema)

    def test_property_enum(self):
        schema = _make_schema_with_property("string", prop_enum=["Go", "Python"])
        self._validate(schema)

    def test_required_field_not_in_properties_rejected(self):
        schema = SchemaDefinition(
            properties={},
            required=["nonexistent"],
        )
        with pytest.raises(ValidationError):
            self._validate(schema)

    def test_format_on_non_string_rejected(self):
        """Format on a number property raises error."""
        prop = PropertyDefinition(
            type=PropertyType.NUMBER,
            title="Bad Prop",
            format=PropertyFormat.URL,
        )
        schema = SchemaDefinition(
            properties={"bad": prop},
            required=[],
        )
        with pytest.raises(ValidationError):
            self._validate(schema)

    def test_identifier_immutable(self):
        """BlueprintUpdate schema does NOT have identifier field."""
        update = BlueprintUpdate(title="Updated")
        # Confirm identifier is not a field on BlueprintUpdate
        assert "identifier" not in BlueprintUpdate.model_fields
