"""Tests for JQ-based MappingEngine: compile caching, transform, and validation."""

import pytest

from context_lake.integrations.mapping_engine import MappingEngine
from context_lake.exceptions import ValidationError


@pytest.fixture
def engine():
    return MappingEngine()


# Simple blueprint schema for validation tests
TEST_SCHEMA = {
    "properties": {
        "name": {"type": "string"},
        "port": {"type": "number"},
    },
    "required": ["name"],
}


class TestMappingEngineTransform:
    """Tests for JQ expression compilation and transformation."""

    def test_transform_single_object(self, engine):
        """Test 1: Transform a single dict using JQ expression."""
        result = engine.transform(
            '. | {title: .name, identifier: .id}',
            {"name": "my-svc", "id": "svc-1"},
        )
        assert result == [{"title": "my-svc", "identifier": "svc-1"}]

    def test_transform_array_input(self, engine):
        """Test 2: Transform an array input with per-element JQ expression."""
        result = engine.transform(
            '.[] | {title: .name}',
            [{"name": "a"}, {"name": "b"}],
        )
        assert result == [{"title": "a"}, {"title": "b"}]

    def test_compile_caches_program(self, engine):
        """Test 3: Calling compile() twice with same expression returns same object."""
        prog1 = engine.compile('. | {x: .a}')
        prog2 = engine.compile('. | {x: .a}')
        assert prog1 is prog2

    def test_compile_different_expressions_not_cached(self, engine):
        """Different expressions produce different compiled programs."""
        prog1 = engine.compile('.a')
        prog2 = engine.compile('.b')
        assert prog1 is not prog2

    def test_transform_invalid_expression_raises(self, engine):
        """Test 4: Invalid JQ expression raises ValueError."""
        with pytest.raises(ValueError, match="Invalid JQ expression"):
            engine.transform('invalid[[[', {"a": 1})


class TestMappingEngineValidation:
    """Tests for output validation against blueprint schemas."""

    def test_validate_output_valid(self, engine):
        """Test 5: Valid properties matching schema returns validated dict."""
        result = engine.validate_output(
            {"name": "my-service", "port": 8080},
            TEST_SCHEMA,
        )
        assert result == {"name": "my-service", "port": 8080.0}

    def test_validate_output_missing_required(self, engine):
        """Test 6: Missing required field raises ValidationError."""
        with pytest.raises(ValidationError):
            engine.validate_output({"port": 8080}, TEST_SCHEMA)

    def test_validate_output_wrong_type(self, engine):
        """Test 6b: Wrong type raises ValidationError."""
        with pytest.raises(ValidationError):
            engine.validate_output(
                {"name": 12345, "port": "not-a-number"},
                TEST_SCHEMA,
            )

    def test_transform_and_validate(self, engine):
        """Test 7: transform_and_validate chains transform + validate."""
        raw = {"svc_name": "web", "svc_port": 3000}
        expression = '. | {name: .svc_name, port: .svc_port}'
        results = engine.transform_and_validate(expression, raw, TEST_SCHEMA)
        assert len(results) == 1
        assert results[0]["name"] == "web"
        assert results[0]["port"] == 3000.0

    def test_transform_and_validate_invalid_output(self, engine):
        """transform_and_validate raises when output doesn't match schema."""
        raw = {"svc_port": 3000}
        expression = '. | {port: .svc_port}'  # missing required 'name'
        with pytest.raises(ValidationError):
            engine.transform_and_validate(expression, raw, TEST_SCHEMA)
