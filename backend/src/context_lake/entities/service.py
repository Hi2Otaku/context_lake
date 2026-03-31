"""Business logic layer for Entity operations with cascade behavior enforcement."""

import uuid

from fastapi import Depends
from pydantic import ValidationError as PydanticValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from context_lake.blueprints.repository import BlueprintRepository
from context_lake.blueprints.validator import build_validator_model
from context_lake.database import get_session
from context_lake.entities.models import EntityModel
from context_lake.entities.repository import EntityRepository
from context_lake.entities.schemas import EntityCreate, EntityUpdate
from context_lake.exceptions import Conflict, NotFound, ValidationError
from context_lake.graph.service import GraphSyncService


class EntityService:
    """Service layer for entity operations.

    Enforces cascade behaviors (RESTRICT, CASCADE, SET_NULL, DETACH) on
    entity deletion by reading on_delete from blueprint relation definitions.
    Validates entity properties against blueprint schema on create/update.
    Enforces owner requirement (DMOD-08).
    """

    def __init__(
        self,
        entity_repo: EntityRepository,
        blueprint_repo: BlueprintRepository,
        graph_sync: GraphSyncService | None = None,
        embedding_service: "EmbeddingService | None" = None,
    ) -> None:
        self.repo = entity_repo
        self.blueprint_repo = blueprint_repo
        self.graph_sync = graph_sync
        self.embedding_service = embedding_service

    async def _validate_properties(
        self, blueprint_id: str, properties: dict
    ) -> dict:
        """Validate entity properties against the blueprint schema.

        Returns validated properties with enum values serialized as plain strings
        (Pitfall 6: use model_dump(mode='json') to avoid Enum object storage).
        """
        blueprint = await self.blueprint_repo.get_by_identifier(blueprint_id)
        if blueprint is None:
            raise NotFound(detail=f"Blueprint '{blueprint_id}' not found")

        validator_model = build_validator_model(blueprint.schema_)
        try:
            validated = validator_model(**properties)
        except PydanticValidationError as exc:
            raise ValidationError(detail=str(exc))

        return validated.model_dump(mode="json")

    async def create(
        self, blueprint_id: str, data: EntityCreate
    ) -> EntityModel:
        """Create a new entity with schema validation and owner enforcement.

        1. Validate blueprint exists
        2. Validate properties against blueprint schema (DMOD-07)
        3. Enforce owner requirement (DMOD-08)
        4. Create entity via repository
        """
        validated_properties = await self._validate_properties(
            blueprint_id, data.properties
        )

        # Defense in depth: Pydantic schema enforces min_length=1, but double-check
        if not data.owner:
            raise ValidationError(
                detail="Entity must have at least one owner"
            )

        entity = await self.repo.create(
            blueprint_id=blueprint_id,
            identifier=data.identifier,
            title=data.title,
            owner=data.owner,
            properties=validated_properties,
        )
        if self.graph_sync:
            await self.graph_sync.sync_entity(entity)
        if self.embedding_service:
            await self.embedding_service.upsert_embedding(entity)
        return entity

    async def get(
        self, blueprint_id: str, identifier: str
    ) -> EntityModel:
        """Retrieve an entity by blueprint_id + identifier."""
        entity = await self.repo.get_by_identifier(blueprint_id, identifier)
        if entity is None:
            raise NotFound(
                detail=f"Entity '{identifier}' not found in blueprint '{blueprint_id}'"
            )
        return entity

    async def get_by_id(self, entity_id: uuid.UUID) -> EntityModel:
        """Retrieve an entity by its primary key."""
        entity = await self.repo.get_by_id(entity_id)
        if entity is None:
            raise NotFound(detail=f"Entity '{entity_id}' not found")
        return entity

    async def list(
        self,
        blueprint_id: str,
        cursor: str | None = None,
        limit: int = 25,
    ) -> tuple[list[EntityModel], str | None]:
        """List entities for a blueprint with cursor-based pagination."""
        # Verify blueprint exists
        blueprint = await self.blueprint_repo.get_by_identifier(blueprint_id)
        if blueprint is None:
            raise NotFound(detail=f"Blueprint '{blueprint_id}' not found")

        return await self.repo.list(blueprint_id, cursor, limit)

    async def update(
        self, blueprint_id: str, identifier: str, data: EntityUpdate
    ) -> EntityModel:
        """Update an entity with schema validation and owner enforcement.

        1. Get existing entity (NotFound if missing)
        2. Validate properties if provided (DMOD-07)
        3. Enforce non-empty owner if provided (DMOD-08)
        4. Build kwargs of non-None fields and update
        """
        entity = await self.repo.get_by_identifier(blueprint_id, identifier)
        if entity is None:
            raise NotFound(
                detail=f"Entity '{identifier}' not found in blueprint '{blueprint_id}'"
            )

        kwargs: dict = {}

        if data.properties is not None:
            validated_properties = await self._validate_properties(
                blueprint_id, data.properties
            )
            kwargs["properties"] = validated_properties

        if data.owner is not None:
            # Defense in depth: Pydantic schema already validates non-empty
            if len(data.owner) == 0:
                raise ValidationError(
                    detail="owner must have at least one element"
                )
            kwargs["owner"] = data.owner

        if data.title is not None:
            kwargs["title"] = data.title

        if not kwargs:
            return entity

        updated_entity = await self.repo.update(entity.id, **kwargs)
        if self.graph_sync:
            await self.graph_sync.sync_entity(updated_entity)
        if self.embedding_service:
            await self.embedding_service.upsert_embedding(updated_entity)
        return updated_entity

    async def upsert(
        self, blueprint_id: str, data: EntityCreate
    ) -> tuple[EntityModel, bool]:
        """Create or update an entity with schema validation and owner enforcement.

        1. Validate properties against blueprint schema
        2. Enforce owner requirement
        3. Delegate to repository upsert
        """
        validated_properties = await self._validate_properties(
            blueprint_id, data.properties
        )

        if not data.owner:
            raise ValidationError(
                detail="Entity must have at least one owner"
            )

        entity, was_created = await self.repo.upsert(
            blueprint_id=blueprint_id,
            identifier=data.identifier,
            title=data.title,
            owner=data.owner,
            properties=validated_properties,
        )
        if self.graph_sync:
            await self.graph_sync.sync_entity(entity)
        if self.embedding_service:
            await self.embedding_service.upsert_embedding(entity)
        return entity, was_created

    async def delete_entity(
        self,
        entity_id: uuid.UUID,
        _visited: set[uuid.UUID] | None = None,
    ) -> None:
        """Delete an entity, enforcing cascade behaviors on all relations.

        Algorithm:
        1. Fetch entity; raise NotFound if missing.
        2. Check relations where this entity is the TARGET (incoming relations).
           The source entity's blueprint defines on_delete for these.
        3. Check relations where this entity is the SOURCE (outgoing relations).
           This entity's blueprint defines on_delete for these.
        4. Delete the entity itself.

        Uses a visited set to prevent infinite recursion in circular graphs.
        """
        if _visited is None:
            _visited = set()

        if entity_id in _visited:
            return
        _visited.add(entity_id)

        # 1. Fetch the entity
        entity = await self.repo.get_by_id(entity_id)
        if entity is None:
            raise NotFound(detail=f"Entity '{entity_id}' not found")

        # 2. Process incoming relations (this entity is the target)
        incoming = await self.repo.get_relations_as_target(entity_id)
        for rel_row in incoming:
            source_entity = await self.repo.get_by_id(rel_row.source_entity_id)
            if source_entity is None:
                # Source already deleted (e.g., by prior cascade)
                continue

            source_bp = await self.blueprint_repo.get_by_identifier(
                source_entity.blueprint_id
            )
            if source_bp is None:
                # Blueprint missing -- treat as RESTRICT for safety
                raise Conflict(
                    detail=(
                        f"Cannot delete entity '{entity_id}': "
                        f"source entity '{source_entity.id}' has unknown blueprint"
                    )
                )

            on_delete = self._get_on_delete(
                source_bp.relations, rel_row.relation_id
            )

            if on_delete == "RESTRICT":
                raise Conflict(
                    detail=(
                        f"Cannot delete entity '{entity_id}': "
                        f"entity '{source_entity.id}' has relation "
                        f"'{rel_row.relation_id}' with on_delete=RESTRICT"
                    )
                )
            elif on_delete == "CASCADE":
                # Recursively delete the source entity that depends on this one
                await self.delete_entity(rel_row.source_entity_id, _visited)
            elif on_delete in ("SET_NULL", "DETACH"):
                # Remove the junction row; source entity survives
                await self.repo.delete_relation(rel_row.id)

        # 3. Process outgoing relations (this entity is the source)
        outgoing = await self.repo.get_relations_as_source(entity_id)
        for rel_row in outgoing:
            entity_bp = await self.blueprint_repo.get_by_identifier(
                entity.blueprint_id
            )
            if entity_bp is None:
                # Blueprint missing -- just detach
                await self.repo.delete_relation(rel_row.id)
                continue

            on_delete = self._get_on_delete(
                entity_bp.relations, rel_row.relation_id
            )

            if on_delete == "RESTRICT":
                # For outgoing: only block if the relation is required
                rel_def = self._get_relation_def(
                    entity_bp.relations, rel_row.relation_id
                )
                if rel_def and rel_def.get("required", False):
                    raise Conflict(
                        detail=(
                            f"Cannot delete entity '{entity_id}': "
                            f"required relation '{rel_row.relation_id}' exists"
                        )
                    )
                # Not required -- detach
                await self.repo.delete_relation(rel_row.id)
            elif on_delete == "CASCADE":
                # Delete the target entity recursively
                await self.delete_entity(rel_row.target_entity_id, _visited)
                # Clean up the junction row if it still exists
                try:
                    await self.repo.delete_relation(rel_row.id)
                except Exception:
                    pass  # Junction may already be gone from cascade
            elif on_delete in ("SET_NULL", "DETACH"):
                await self.repo.delete_relation(rel_row.id)

        # 4. Sync deletion to Neo4j before PostgreSQL delete
        if self.graph_sync:
            await self.graph_sync.delete_entity(entity_id)

        # 4b. Delete embedding before entity
        if self.embedding_service:
            await self.embedding_service.delete_embedding(entity_id)

        # 5. Delete the entity itself
        await self.repo.delete(entity_id)

    def _get_on_delete(self, relations: dict, relation_id: str) -> str:
        """Extract on_delete value from a blueprint's relations dict.

        Returns 'RESTRICT' as default per D-07 if the relation or
        on_delete field is not found.
        """
        rel_def = self._get_relation_def(relations, relation_id)
        if rel_def is None:
            return "RESTRICT"
        return rel_def.get("on_delete", "RESTRICT")

    def _get_relation_def(
        self, relations: dict, relation_id: str
    ) -> dict | None:
        """Look up a relation definition by its key in the relations dict."""
        rel = relations.get(relation_id)
        if isinstance(rel, dict):
            return rel
        return None


async def get_entity_service(
    session: AsyncSession = Depends(get_session),
) -> EntityService:
    """FastAPI dependency that provides an EntityService instance."""
    from context_lake.embeddings.client import EmbeddingClient
    from context_lake.embeddings.service import EmbeddingService
    from context_lake.graph.client import Neo4jClient

    graph_sync = GraphSyncService() if Neo4jClient.is_connected() else None
    embedding_service = EmbeddingService(session) if EmbeddingClient.is_loaded() else None
    return EntityService(
        EntityRepository(session), BlueprintRepository(session), graph_sync, embedding_service
    )
