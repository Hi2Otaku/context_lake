"""Schema change validation engine for Blueprint schema migrations.

Compares old and new blueprint schemas to detect breaking changes
and analyzes impact on existing entities. Can be used in dry-run mode
(no mutations) or as a pre-update gate.
"""

from __future__ import annotations

import uuid
from typing import Any, Literal

from pydantic import BaseModel, ValidationError

from context_lake.blueprints.validator import build_validator_model


class SchemaViolation(BaseModel):
    """A single schema violation found during change analysis."""

    property_name: str
    violation_type: str
    message: str
    severity: Literal["error", "warning"]


class EntityImpact(BaseModel):
    """Impact assessment for a single entity."""

    entity_id: uuid.UUID
    entity_identifier: str
    violations: list[SchemaViolation]


class SchemaChangeResult(BaseModel):
    """Aggregated result of schema change impact analysis."""

    total_entities: int
    affected_count: int
    violations: list[EntityImpact]
    safe_to_apply: bool


class SchemaChangeValidator:
    """Validates schema changes and analyzes impact on existing entities.

    Args:
        old_schema: The current blueprint schema dict (raw schema_ from BlueprintModel).
        new_schema: The proposed new schema dict.
    """

    def __init__(self, old_schema: dict, new_schema: dict) -> None:
        self.old_schema = old_schema
        self.new_schema = new_schema

    def detect_breaking_changes(self) -> list[SchemaViolation]:
        """Compare old vs new schema structure and return detected violations.

        Detects:
        - Property removed (warning -- data will be orphaned)
        - Required property removed (error)
        - Property type changed (error)
        - New required property added without default (error)
        - Enum values narrowed (error)
        """
        violations: list[SchemaViolation] = []

        old_props = self.old_schema.get("properties", {})
        new_props = self.new_schema.get("properties", {})
        old_required = set(self.old_schema.get("required", []))
        new_required = set(self.new_schema.get("required", []))

        # Check removed properties
        for prop_name in old_props:
            if prop_name not in new_props:
                if prop_name in old_required:
                    violations.append(
                        SchemaViolation(
                            property_name=prop_name,
                            violation_type="required_property_removed",
                            message=f"Required property '{prop_name}' was removed from schema",
                            severity="error",
                        )
                    )
                violations.append(
                    SchemaViolation(
                        property_name=prop_name,
                        violation_type="property_removed",
                        message=f"Property '{prop_name}' was removed; existing entity data will be orphaned",
                        severity="warning",
                    )
                )

        # Check type changes on properties that still exist
        for prop_name, new_def in new_props.items():
            if prop_name in old_props:
                old_type = old_props[prop_name].get("type")
                new_type = new_def.get("type")
                if old_type != new_type:
                    violations.append(
                        SchemaViolation(
                            property_name=prop_name,
                            violation_type="type_changed",
                            message=f"Property '{prop_name}' type changed from '{old_type}' to '{new_type}'",
                            severity="error",
                        )
                    )

                # Check enum narrowing
                old_enum = old_props[prop_name].get("enum")
                new_enum = new_def.get("enum")
                if old_enum and new_enum:
                    removed_values = set(old_enum) - set(new_enum)
                    if removed_values:
                        violations.append(
                            SchemaViolation(
                                property_name=prop_name,
                                violation_type="enum_values_narrowed",
                                message=f"Enum values removed from '{prop_name}': {sorted(removed_values)}",
                                severity="error",
                            )
                        )

        # Check new required properties without defaults
        for prop_name in new_required:
            if prop_name not in old_props and prop_name in new_props:
                new_def = new_props[prop_name]
                if new_def.get("default") is None:
                    violations.append(
                        SchemaViolation(
                            property_name=prop_name,
                            violation_type="required_property_added",
                            message=f"New required property '{prop_name}' has no default value; existing entities will fail validation",
                            severity="error",
                        )
                    )

        return violations

    def validate_entity(self, entity_properties: dict) -> list[SchemaViolation]:
        """Validate a single entity's properties against the NEW schema.

        Uses build_validator_model() to create a dynamic Pydantic model
        from the new schema and attempts validation. Returns violations
        instead of raising exceptions.
        """
        violations: list[SchemaViolation] = []

        try:
            model_cls = build_validator_model(self.new_schema)
            model_cls(**entity_properties)
        except ValidationError as exc:
            for error in exc.errors():
                field = error["loc"][0] if error["loc"] else "unknown"
                violations.append(
                    SchemaViolation(
                        property_name=str(field),
                        violation_type="validation_error",
                        message=error["msg"],
                        severity="error",
                    )
                )
        except Exception as exc:
            violations.append(
                SchemaViolation(
                    property_name="__schema__",
                    violation_type="validation_error",
                    message=str(exc),
                    severity="error",
                )
            )

        return violations

    def analyze_impact(self, entities: list[dict]) -> SchemaChangeResult:
        """Analyze impact of schema change on a list of entities.

        Args:
            entities: List of dicts with keys {id, identifier, properties}.

        Returns:
            SchemaChangeResult with total count, affected count, and per-entity violations.
        """
        entity_impacts: list[EntityImpact] = []

        for entity in entities:
            entity_violations = self.validate_entity(entity["properties"])
            if entity_violations:
                entity_impacts.append(
                    EntityImpact(
                        entity_id=entity["id"],
                        entity_identifier=entity["identifier"],
                        violations=entity_violations,
                    )
                )

        return SchemaChangeResult(
            total_entities=len(entities),
            affected_count=len(entity_impacts),
            violations=entity_impacts,
            safe_to_apply=len(entity_impacts) == 0,
        )
