"""Unit tests for schema change validation logic.

Tests SchemaChangeValidator's ability to detect breaking changes
when a blueprint schema is modified and analyze impact on existing entities.
"""

import uuid

import pytest

from context_lake.blueprints.schema_validator import (
    EntityImpact,
    SchemaChangeResult,
    SchemaChangeValidator,
    SchemaViolation,
)


def _base_schema(
    properties: dict | None = None,
    required: list[str] | None = None,
) -> dict:
    """Helper to build a schema dict matching SchemaDefinition structure."""
    return {
        "properties": properties or {},
        "required": required or [],
    }


def _prop(
    type_: str = "string",
    title: str = "Test",
    enum: list[str] | None = None,
    default=None,
    **kwargs,
) -> dict:
    """Helper to build a property definition dict."""
    d: dict = {"type": type_, "title": title}
    if enum is not None:
        d["enum"] = enum
    if default is not None:
        d["default"] = default
    d.update(kwargs)
    return d


def _entity(identifier: str, properties: dict) -> dict:
    """Helper to build an entity dict for analyze_impact."""
    return {
        "id": uuid.uuid4(),
        "identifier": identifier,
        "properties": properties,
    }


class TestDetectBreakingChanges:
    """Tests for detect_breaking_changes() method."""

    def test_property_removed_produces_warning(self):
        """Test 1: Removing a property that exists produces a 'property_removed' violation."""
        old = _base_schema(properties={"name": _prop()})
        new = _base_schema(properties={})
        validator = SchemaChangeValidator(old, new)
        violations = validator.detect_breaking_changes()
        assert len(violations) == 1
        assert violations[0].violation_type == "property_removed"
        assert violations[0].property_name == "name"
        assert violations[0].severity == "warning"

    def test_required_property_removed_produces_error(self):
        """Test 2: Removing a required property produces a 'required_property_removed' violation (severity=error)."""
        old = _base_schema(
            properties={"name": _prop()},
            required=["name"],
        )
        new = _base_schema(properties={})
        validator = SchemaChangeValidator(old, new)
        violations = validator.detect_breaking_changes()
        # Should have both property_removed and required_property_removed
        types = {v.violation_type for v in violations}
        assert "required_property_removed" in types
        error_violations = [v for v in violations if v.violation_type == "required_property_removed"]
        assert error_violations[0].severity == "error"

    def test_type_changed_produces_error(self):
        """Test 3: Changing a property type (string->number) produces a 'type_changed' violation."""
        old = _base_schema(properties={"age": _prop(type_="string")})
        new = _base_schema(properties={"age": _prop(type_="number")})
        validator = SchemaChangeValidator(old, new)
        violations = validator.detect_breaking_changes()
        assert len(violations) == 1
        assert violations[0].violation_type == "type_changed"
        assert violations[0].severity == "error"

    def test_required_property_added_without_default_produces_error(self):
        """Test 4: Adding a new required property without default produces 'required_property_added' violation."""
        old = _base_schema(properties={})
        new = _base_schema(
            properties={"email": _prop()},
            required=["email"],
        )
        validator = SchemaChangeValidator(old, new)
        violations = validator.detect_breaking_changes()
        assert len(violations) == 1
        assert violations[0].violation_type == "required_property_added"
        assert violations[0].severity == "error"

    def test_optional_property_added_is_safe(self):
        """Test 5: Adding a new optional property produces no violations (safe change)."""
        old = _base_schema(properties={})
        new = _base_schema(properties={"nickname": _prop()})
        validator = SchemaChangeValidator(old, new)
        violations = validator.detect_breaking_changes()
        assert len(violations) == 0

    def test_removing_from_required_list_is_safe(self):
        """Test 6: Removing a property from required list produces no violations (property still exists)."""
        old = _base_schema(
            properties={"name": _prop()},
            required=["name"],
        )
        new = _base_schema(
            properties={"name": _prop()},
            required=[],
        )
        validator = SchemaChangeValidator(old, new)
        violations = validator.detect_breaking_changes()
        assert len(violations) == 0

    def test_enum_narrowed_produces_error(self):
        """Test 7: Adding an enum constraint that narrows allowed values produces violations."""
        old = _base_schema(
            properties={"status": _prop(enum=["active", "inactive", "pending"])}
        )
        new = _base_schema(
            properties={"status": _prop(enum=["active", "inactive"])}
        )
        validator = SchemaChangeValidator(old, new)
        violations = validator.detect_breaking_changes()
        assert len(violations) == 1
        assert violations[0].violation_type == "enum_values_narrowed"
        assert violations[0].severity == "error"


class TestValidateEntity:
    """Tests for validate_entity() method."""

    def test_entity_with_invalid_type_returns_violation(self):
        """validate_entity catches type mismatches against the new schema."""
        old = _base_schema(properties={"count": _prop(type_="string")})
        new = _base_schema(
            properties={"count": _prop(type_="number")},
            required=["count"],
        )
        validator = SchemaChangeValidator(old, new)
        violations = validator.validate_entity({"count": "not-a-number"})
        assert len(violations) >= 1


class TestAnalyzeImpact:
    """Tests for analyze_impact() method."""

    def test_analyze_impact_returns_structured_result(self):
        """Test 8: analyze_impact returns SchemaChangeResult with totals and per-entity violations."""
        old = _base_schema(
            properties={"name": _prop()},
            required=["name"],
        )
        new = _base_schema(
            properties={"name": _prop(), "email": _prop()},
            required=["name", "email"],
        )
        entities = [
            _entity("svc-a", {"name": "Service A"}),
            _entity("svc-b", {"name": "Service B", "email": "b@test.com"}),
        ]
        validator = SchemaChangeValidator(old, new)
        result = validator.analyze_impact(entities)
        assert isinstance(result, SchemaChangeResult)
        assert result.total_entities == 2
        assert result.affected_count == 1  # svc-a missing email
        assert result.safe_to_apply is False
        assert len(result.violations) == 1
        assert result.violations[0].entity_identifier == "svc-a"

    def test_empty_entity_set_returns_zero_affected(self):
        """Test 9: Empty entity set produces SchemaChangeResult with affected_count=0."""
        old = _base_schema(properties={"name": _prop()})
        new = _base_schema(properties={})
        validator = SchemaChangeValidator(old, new)
        result = validator.analyze_impact([])
        assert isinstance(result, SchemaChangeResult)
        assert result.total_entities == 0
        assert result.affected_count == 0
        assert result.safe_to_apply is True
        assert result.violations == []
