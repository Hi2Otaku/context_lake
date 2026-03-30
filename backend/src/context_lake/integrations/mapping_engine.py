"""JQ-based mapping engine for transforming raw integration data into entity-shaped dicts.

Compiles JQ expressions, caches compiled programs for reuse, and validates
output against blueprint schemas using the dynamic Pydantic model builder.
"""

from __future__ import annotations

from typing import Any

import jq
from pydantic import ValidationError as PydanticValidationError

from context_lake.blueprints.validator import build_validator_model
from context_lake.exceptions import ValidationError


class MappingEngine:
    """JQ-based mapping engine. Compiles, caches, executes JQ expressions,
    and validates output against blueprint schemas."""

    def __init__(self) -> None:
        self._cache: dict[str, Any] = {}

    def compile(self, expression: str) -> Any:
        """Compile a JQ expression, returning cached program if available.

        Args:
            expression: A valid JQ expression string.

        Returns:
            A compiled jq program object.

        Raises:
            ValueError: If the expression is syntactically invalid.
        """
        if expression not in self._cache:
            try:
                self._cache[expression] = jq.compile(expression)
            except ValueError as e:
                raise ValueError(f"Invalid JQ expression: {expression!r} - {e}") from e
        return self._cache[expression]

    def transform(self, expression: str, raw_data: dict | list) -> list[dict]:
        """Compile and execute a JQ expression against input data.

        Args:
            expression: JQ expression string.
            raw_data: Input JSON data (dict or list).

        Returns:
            List of result dicts produced by the JQ expression.

        Raises:
            ValueError: If the expression is invalid.
        """
        program = self.compile(expression)
        return program.input(raw_data).all()

    def validate_output(self, result: dict, blueprint_schema: dict) -> dict:
        """Validate a single result dict against a blueprint schema.

        Args:
            result: A dict of entity properties to validate.
            blueprint_schema: Blueprint schema with 'properties' and optional 'required'.

        Returns:
            Validated and coerced property dict.

        Raises:
            ValidationError: If the result does not conform to the schema.
        """
        validator_model = build_validator_model(blueprint_schema)
        try:
            validated = validator_model(**result)
            return validated.model_dump(mode="json")
        except PydanticValidationError as exc:
            raise ValidationError(
                detail=f"Mapping output validation failed: {exc}"
            ) from exc

    def transform_and_validate(
        self,
        expression: str,
        raw_data: dict | list,
        blueprint_schema: dict,
    ) -> list[dict]:
        """Transform raw data with JQ, then validate each result against a schema.

        Args:
            expression: JQ expression string.
            raw_data: Input JSON data.
            blueprint_schema: Blueprint schema for output validation.

        Returns:
            List of validated result dicts.

        Raises:
            ValueError: If the JQ expression is invalid.
            ValidationError: If any result fails schema validation.
        """
        results = self.transform(expression, raw_data)
        validated = []
        for result in results:
            validated_props = self.validate_output(result, blueprint_schema)
            validated.append(validated_props)
        return validated
