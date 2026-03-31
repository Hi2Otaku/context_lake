from __future__ import annotations

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from context_lake.blueprints.models import BlueprintModel
from context_lake.blueprints.repository import BlueprintRepository
from context_lake.blueprints.schema_validator import SchemaChangeResult, SchemaChangeValidator
from context_lake.blueprints.schemas import (
    BlueprintCreate,
    BlueprintUpdate,
    PropertyType,
    RelationDefinition,
    SchemaDefinition,
)
from context_lake.blueprints.validator import invalidate_validator_cache
from context_lake.database import get_session
from context_lake.entities.repository import EntityRepository
from context_lake.exceptions import Conflict, NotFound, ValidationError


class BlueprintService:
    """Business logic layer for Blueprint operations.

    Handles schema validation, relation target validation, reverse relation
    auto-generation, and cascade behavior enforcement.
    """

    def __init__(
        self,
        repo: BlueprintRepository,
        entity_repo: EntityRepository | None = None,
    ) -> None:
        self.repo = repo
        self.entity_repo = entity_repo

    async def create(self, data: BlueprintCreate) -> BlueprintModel:
        """Create a new Blueprint with validation and reverse relation setup."""
        # Check uniqueness
        existing = await self.repo.get_by_identifier(data.identifier)
        if existing:
            raise Conflict(detail=f"Blueprint '{data.identifier}' already exists")

        # Validate schema and relation targets
        self._validate_schema(data.schema_)
        await self._validate_relation_targets(data.relations)

        # Create the blueprint
        blueprint = await self.repo.create(data)

        # Auto-generate reverse relations on target blueprints (D-04, D-06)
        await self._create_reverse_relations(data.identifier, data.relations)

        return blueprint

    async def get(self, identifier: str) -> BlueprintModel:
        """Retrieve a Blueprint by identifier."""
        blueprint = await self.repo.get_by_identifier(identifier)
        if not blueprint:
            raise NotFound(detail=f"Blueprint '{identifier}' not found")
        return blueprint

    async def list(
        self, cursor: str | None = None, limit: int = 25
    ) -> tuple[list[BlueprintModel], str | None]:
        """List Blueprints with cursor-based pagination."""
        return await self.repo.list(cursor, limit)

    async def validate_schema_change(
        self,
        identifier: str,
        new_schema: SchemaDefinition,
    ) -> SchemaChangeResult | None:
        """Validate a schema change against existing entities.

        Returns None if the schema hasn't changed.
        Returns SchemaChangeResult with impact analysis otherwise.
        """
        existing = await self.repo.get_by_identifier(identifier)
        if not existing:
            raise NotFound(detail=f"Blueprint '{identifier}' not found")

        old_schema = existing.schema_
        new_schema_dict = new_schema.model_dump()

        # No change -- nothing to validate
        if old_schema == new_schema_dict:
            return None

        validator = SchemaChangeValidator(
            old_schema=old_schema,
            new_schema=new_schema_dict,
        )

        # Always run impact analysis against existing entities
        if self.entity_repo is None:
            # No entity repo available -- structural check only
            breaking = validator.detect_breaking_changes()
            return SchemaChangeResult(
                total_entities=0,
                affected_count=0,
                violations=[],
                safe_to_apply=not any(v.severity == "error" for v in breaking),
            )

        entities = await self.entity_repo.list_all_properties(identifier)
        return validator.analyze_impact(entities)

    async def update(
        self,
        identifier: str,
        data: BlueprintUpdate,
        dry_run: bool = False,
    ) -> BlueprintModel | SchemaChangeResult:
        """Update a Blueprint. Identifier is immutable (D-04).

        When dry_run=True and schema changes are provided, returns a
        SchemaChangeResult instead of applying the update.
        """
        existing = await self.repo.get_by_identifier(identifier)
        if not existing:
            raise NotFound(detail=f"Blueprint '{identifier}' not found")

        # Schema validation and impact analysis
        if data.schema_ is not None:
            self._validate_schema(data.schema_)

            change_result = await self.validate_schema_change(identifier, data.schema_)

            if change_result is not None:
                if dry_run:
                    return change_result

                if not change_result.safe_to_apply:
                    violation_msgs = []
                    for impact in change_result.violations:
                        for v in impact.violations:
                            violation_msgs.append(
                                f"{impact.entity_identifier}: {v.message}"
                            )
                    raise ValidationError(
                        detail=f"Schema change would break {change_result.affected_count} "
                        f"entities: {'; '.join(violation_msgs[:5])}"
                    )
            elif dry_run:
                # Schema unchanged -- return a no-op result
                entity_count = 0
                if self.entity_repo:
                    entity_count = await self.entity_repo.count_by_blueprint(identifier)
                return SchemaChangeResult(
                    total_entities=entity_count,
                    affected_count=0,
                    violations=[],
                    safe_to_apply=True,
                )
        elif dry_run:
            # No schema changes provided in a dry-run request
            entity_count = 0
            if self.entity_repo:
                entity_count = await self.entity_repo.count_by_blueprint(identifier)
            return SchemaChangeResult(
                total_entities=entity_count,
                affected_count=0,
                violations=[],
                safe_to_apply=True,
            )

        if data.relations is not None:
            await self._validate_relation_targets(data.relations)
            # Remove old reverse relations, create new ones
            await self._remove_reverse_relations(identifier, existing.relations)
            await self._create_reverse_relations(identifier, data.relations)

        old_schema = existing.schema_
        result = await self.repo.update(identifier, data)

        # Invalidate validator cache for the old schema after successful update
        if data.schema_ is not None:
            invalidate_validator_cache(old_schema)

        return result

    async def delete(self, identifier: str) -> None:
        """Delete a Blueprint after checking dependencies."""
        existing = await self.repo.get_by_identifier(identifier)
        if not existing:
            raise NotFound(detail=f"Blueprint '{identifier}' not found")

        # Check if other blueprints have forward relations targeting this one
        await self._check_relation_dependencies(identifier)

        # Remove reverse relations this blueprint created on others
        await self._remove_reverse_relations(identifier, existing.relations)

        await self.repo.delete(identifier)

    async def upsert(self, data: BlueprintCreate) -> tuple[BlueprintModel, bool]:
        """Create-or-update a Blueprint (D-11)."""
        self._validate_schema(data.schema_)
        await self._validate_relation_targets(data.relations)

        existing = await self.repo.get_by_identifier(data.identifier)
        blueprint, created = await self.repo.upsert(data)

        if created:
            await self._create_reverse_relations(data.identifier, data.relations)
        elif existing and data.relations:
            # Update path: remove old reverse relations, create new ones
            await self._remove_reverse_relations(data.identifier, existing.relations)
            await self._create_reverse_relations(data.identifier, data.relations)

        return blueprint, created

    def _validate_schema(self, schema: SchemaDefinition) -> None:
        """Validate Blueprint schema: required fields, enum, format constraints."""
        for req in schema.required:
            if req not in schema.properties:
                raise ValidationError(
                    detail=f"Required field '{req}' not in properties"
                )

        for name, prop in schema.properties.items():
            if prop.enum is not None and len(prop.enum) == 0:
                raise ValidationError(
                    detail=f"Property '{name}' has empty enum list"
                )
            # Format is only valid for string type
            if prop.format is not None and prop.type != PropertyType.STRING:
                raise ValidationError(
                    detail=f"Property '{name}': format is only valid for string type"
                )

    async def _validate_relation_targets(
        self, relations: dict[str, RelationDefinition]
    ) -> None:
        """Verify that all relation targets reference existing Blueprints."""
        for rel_name, rel_def in relations.items():
            target = await self.repo.get_by_identifier(rel_def.target)
            if not target:
                raise ValidationError(
                    detail=(
                        f"Relation '{rel_name}' targets blueprint "
                        f"'{rel_def.target}' which does not exist"
                    )
                )

    async def _create_reverse_relations(
        self, source_identifier: str, relations: dict[str, RelationDefinition]
    ) -> None:
        """Auto-generate reverse relations on target blueprints (D-06)."""
        for rel_name, rel_def in relations.items():
            target_bp = await self.repo.get_by_identifier(rel_def.target)
            if not target_bp:
                continue

            reverse_name = rel_def.reverse_name or self._generate_reverse_name(
                source_identifier, rel_name, target_bp.relations
            )

            reverse_rel = {
                "target": source_identifier,
                "many": True,  # reverse is always many
                "required": False,
                "title": f"{source_identifier} (reverse of {rel_name})",
                "on_delete": "DETACH",  # reverse relations detach by default
                "_reverse_of": rel_name,
                "_source_blueprint": source_identifier,
            }

            target_relations = dict(target_bp.relations)
            target_relations[reverse_name] = reverse_rel

            await self.repo.update_relations_raw(rel_def.target, target_relations)

    def _generate_reverse_name(
        self, source_identifier: str, forward_name: str, existing_relations: dict
    ) -> str:
        """Generate reverse relation name (D-06).

        Default: source blueprint identifier.
        If collision: append _via_{forward_relation_name}.
        """
        candidate = source_identifier
        if candidate in existing_relations:
            candidate = f"{source_identifier}_via_{forward_name}"
        return candidate

    async def _remove_reverse_relations(
        self, source_identifier: str, relations: dict
    ) -> None:
        """Remove reverse relations that this blueprint created on targets."""
        for rel_name, rel_def_raw in relations.items():
            if isinstance(rel_def_raw, dict):
                target_id = rel_def_raw.get("target")
            else:
                target_id = rel_def_raw.target

            if not target_id:
                continue

            target_bp = await self.repo.get_by_identifier(target_id)
            if not target_bp:
                continue

            # Remove entries where _source_blueprint matches
            target_relations = {
                k: v
                for k, v in target_bp.relations.items()
                if not (
                    isinstance(v, dict) and v.get("_source_blueprint") == source_identifier
                )
            }

            await self.repo.update_relations_raw(target_id, target_relations)

    async def _check_relation_dependencies(self, identifier: str) -> None:
        """Check if other blueprints have forward relations targeting this one."""
        all_bps, _ = await self.repo.list(cursor=None, limit=1000)
        for bp in all_bps:
            if bp.identifier == identifier:
                continue
            for rel_name, rel_def in bp.relations.items():
                rel_target = rel_def.get("target") if isinstance(rel_def, dict) else None
                if rel_target == identifier:
                    # Skip auto-generated reverse relations
                    is_reverse = isinstance(rel_def, dict) and rel_def.get("_reverse_of")
                    if not is_reverse:
                        raise Conflict(
                            detail=(
                                f"Blueprint '{bp.identifier}' has relation "
                                f"'{rel_name}' targeting '{identifier}'. "
                                f"Remove the relation first."
                            )
                        )


async def get_blueprint_service(
    session: AsyncSession = Depends(get_session),
) -> BlueprintService:
    """FastAPI dependency that provides a BlueprintService instance."""
    return BlueprintService(BlueprintRepository(session), EntityRepository(session))
