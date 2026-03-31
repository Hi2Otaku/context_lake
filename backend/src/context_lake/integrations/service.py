"""Business logic for integration management and sync orchestration."""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from context_lake.blueprints.repository import BlueprintRepository
from context_lake.config import settings
from context_lake.database import get_session
from context_lake.entities.repository import EntityRepository
from context_lake.entities.schemas import EntityCreate
from context_lake.entities.service import EntityService
from context_lake.exceptions import NotFound
from context_lake.provenance.schemas import ProvenanceContext
from context_lake.integrations.connector.base import BaseConnector
from context_lake.integrations.encryption import CredentialEncryptor
from context_lake.integrations.mapping_engine import MappingEngine
from context_lake.integrations.models import IntegrationConfig, SyncRun
from context_lake.integrations.repository import IntegrationRepository
from context_lake.integrations.schemas import (
    IntegrationConfigCreate,
    IntegrationConfigUpdate,
)

logger = logging.getLogger(__name__)


class IntegrationService:
    """Business logic for integration management and sync orchestration."""

    CONNECTOR_REGISTRY: dict[str, type[BaseConnector]] = {}

    def __init__(
        self,
        repo: IntegrationRepository,
        entity_service: EntityService,
        blueprint_repo: BlueprintRepository,
        encryptor: CredentialEncryptor,
        graph_sync: "GraphSyncService | None" = None,
    ) -> None:
        self.repo = repo
        self.entity_service = entity_service
        self.blueprint_repo = blueprint_repo
        self.encryptor = encryptor
        self.graph_sync = graph_sync
        self.mapping_engine = MappingEngine()

    @classmethod
    def register_connector(cls, connector_type: str, connector_cls: type[BaseConnector]) -> None:
        """Register a connector class for a given connector type."""
        cls.CONNECTOR_REGISTRY[connector_type] = connector_cls

    # --- Integration CRUD ---

    async def create_integration(self, data: IntegrationConfigCreate) -> IntegrationConfig:
        """Create an integration config, encrypting credentials if provided."""
        encrypted = self.encryptor.encrypt(data.credentials) if data.credentials else None
        return await self.repo.create_integration(
            identifier=data.identifier,
            title=data.title,
            connector_type=data.connector_type,
            target_blueprint_id=data.target_blueprint_id,
            credentials_encrypted=encrypted,
            schedule=data.schedule,
            enabled=data.enabled,
        )

    async def get_integration(self, identifier: str) -> IntegrationConfig:
        """Get an integration by its unique identifier."""
        result = await self.repo.get_integration_by_identifier(identifier)
        if not result:
            raise NotFound(detail=f"Integration '{identifier}' not found")
        return result

    async def list_integrations(
        self, cursor: str | None = None, limit: int = 25
    ) -> tuple[list[IntegrationConfig], str | None]:
        """List integrations with cursor pagination."""
        return await self.repo.list_integrations(cursor, limit)

    async def update_integration(
        self, identifier: str, data: IntegrationConfigUpdate
    ) -> IntegrationConfig:
        """Update an integration config by identifier."""
        integration = await self.get_integration(identifier)
        kwargs: dict[str, Any] = {}
        if data.title is not None:
            kwargs["title"] = data.title
        if data.schedule is not None:
            kwargs["schedule"] = data.schedule
        if data.enabled is not None:
            kwargs["enabled"] = data.enabled
        if data.credentials is not None:
            kwargs["credentials_encrypted"] = self.encryptor.encrypt(data.credentials)
        if not kwargs:
            return integration
        return await self.repo.update_integration(integration.id, **kwargs)

    async def delete_integration(self, identifier: str) -> None:
        """Delete an integration by identifier."""
        integration = await self.get_integration(identifier)
        await self.repo.delete_integration(integration.id)

    # --- Sync Orchestration ---

    async def trigger_full_sync(self, integration_id: UUID) -> SyncRun:
        """Create a pending sync run for a full sync. Router dispatches Celery task."""
        return await self.repo.create_sync_run(integration_id, sync_type="full")

    async def trigger_incremental_sync(self, integration_id: UUID) -> SyncRun:
        """Create a pending sync run for an incremental sync."""
        return await self.repo.create_sync_run(integration_id, sync_type="incremental")

    async def execute_sync(self, sync_run_id: UUID) -> SyncRun:
        """Core sync orchestration (called from Celery task or directly).

        1. Load sync run + integration config
        2. Decrypt credentials, instantiate connector
        3. Authenticate
        4. Fetch data (full or incremental based on sync_type)
        5. Get mappings (integration-specific or default for connector_type)
        6. For each raw record: apply JQ mapping, upsert entity
        7. Record per-entity errors (partial failure tolerance)
        8. Update sync run with counts + status
        9. Update integration sync_state with last_sync_at
        """
        sync_run = await self.repo.get_sync_run(sync_run_id)
        if sync_run is None:
            raise NotFound(detail=f"SyncRun '{sync_run_id}' not found")
        integration = await self.repo.get_integration_by_id(sync_run.integration_id)
        if integration is None:
            raise NotFound(detail="Integration for sync run not found")

        # Mark running
        await self.repo.update_sync_run(
            sync_run.id,
            status="running",
            started_at=datetime.now(UTC),
        )

        try:
            # Decrypt credentials (available for connectors that need them)
            _credentials = (  # noqa: F841
                self.encryptor.decrypt(integration.credentials_encrypted)
                if integration.credentials_encrypted
                else {}
            )

            # Instantiate connector
            connector_cls = self.CONNECTOR_REGISTRY.get(integration.connector_type)
            if not connector_cls:
                raise ValueError(f"Unknown connector type: {integration.connector_type}")
            connector = connector_cls(config=integration)

            # Authenticate
            await connector.authenticate()

            # Fetch
            if sync_run.sync_type == "incremental":
                since_str = (integration.sync_state or {}).get("last_sync_at")
                since = (
                    datetime.fromisoformat(since_str)
                    if since_str
                    else datetime.min.replace(tzinfo=UTC)
                )
                raw_records = await connector.fetch_changes(since=since)
            else:
                raw_records = await connector.fetch_all()

            # Get mappings
            mappings = await self.repo.get_mappings_for_integration(integration.id)
            if not mappings:
                mappings = await self.repo.get_default_mappings(integration.connector_type)

            # Build source_kind -> mapping dispatch table
            mapping_by_kind: dict[str, Any] = {m.source_kind: m for m in mappings}

            # Blueprint cache to avoid repeated DB lookups
            blueprint_cache: dict[str, Any] = {}

            # Create provenance context from integration config
            provenance_ctx = ProvenanceContext(
                source_type="connector",
                connector_id=integration.identifier,
                connector_type=integration.connector_type,
                sync_run_id=sync_run.id,
                priority=integration.priority,
            )

            # Process records (Pass 1: entity upserts)
            created, updated = 0, 0
            errors_list: list[dict[str, Any]] = []
            pending_relations: list[dict[str, Any]] = []
            for raw in raw_records:
                try:
                    # Dispatch by __source_kind
                    kind = raw.pop("__source_kind", "default")
                    mapping = mapping_by_kind.get(kind)

                    # Backward compat: single mapping with no matching kind
                    if mapping is None and len(mappings) == 1:
                        mapping = mappings[0]
                    elif mapping is None and len(mappings) > 1:
                        connector.record_error(raw, f"No mapping for source_kind={kind}")
                        errors_list.append(
                            {"record": raw.get("identifier", "unknown"), "error": f"No mapping for source_kind={kind}"}
                        )
                        continue

                    # Apply mapping (or identity if no mappings at all)
                    if mapping:
                        mapped_list = self.mapping_engine.transform(
                            mapping.jq_expression, raw
                        )
                        mapped = mapped_list[0] if mapped_list else raw
                    else:
                        mapped = raw

                    # Determine target blueprint
                    target_bp_id = (
                        (mapping.target_blueprint_id if mapping else None)
                        or integration.target_blueprint_id
                    )

                    # Fetch and cache blueprint for validation
                    if target_bp_id and target_bp_id not in blueprint_cache:
                        blueprint_cache[target_bp_id] = await self.blueprint_repo.get_by_identifier(target_bp_id)
                    blueprint = blueprint_cache.get(target_bp_id) if target_bp_id else None

                    # Validate against blueprint if schema exists
                    if blueprint and blueprint.schema_:
                        props = mapped.get("properties", {})
                        self.mapping_engine.validate_output(props, blueprint.schema_)

                    # Extract __owner_refs for pass 2 (relation creation)
                    owner_refs = mapped.pop("__owner_refs", [])

                    # Upsert entity
                    entity_data = EntityCreate(
                        identifier=mapped["identifier"],
                        title=mapped.get("title", mapped["identifier"]),
                        owner=mapped.get("owner", ["system"]),
                        properties=mapped.get("properties", {}),
                    )
                    _, was_created = await self.entity_service.upsert(
                        target_bp_id, entity_data, provenance_context=provenance_ctx
                    )
                    if was_created:
                        created += 1
                    else:
                        updated += 1

                    # Collect relation data for pass 2
                    if owner_refs:
                        pending_relations.append({
                            "source_identifier": mapped["identifier"],
                            "source_blueprint_id": target_bp_id,
                            "owner_refs": owner_refs,
                        })
                except Exception as e:
                    connector.record_error(raw, str(e))
                    errors_list.append(
                        {
                            "record": raw.get("identifier", "unknown"),
                            "error": str(e),
                        }
                    )

            # Pass 2: Create relations from __owner_refs (per D-02)
            relations_created = 0
            # K8s kind -> blueprint identifier mapping (matches JQ mapping prefixes)
            _kind_to_blueprint = {
                "ReplicaSet": "k8s-replicaset",
                "Deployment": "k8s-deployment",
                "StatefulSet": "k8s-statefulset",
                "DaemonSet": "k8s-daemonset",
                "Job": "k8s-job",
                "CronJob": "k8s-cronjob",
                "Node": "k8s-node",
            }
            # K8s kind -> relation name on the source blueprint
            _kind_to_relation = {
                "ReplicaSet": "replicaset",
                "Deployment": "deployment",
                "StatefulSet": "statefulset",
                "DaemonSet": "daemonset",
                "Job": "job",
                "CronJob": "cronjob",
                "Node": "node",
            }
            # Blueprint -> identifier prefix (matching JQ mapping expressions)
            _bp_to_prefix = {
                "k8s-replicaset": "k8s-rs",
                "k8s-deployment": "k8s-deploy",
                "k8s-statefulset": "k8s-sts",
                "k8s-daemonset": "k8s-ds",
                "k8s-job": "k8s-job",
                "k8s-cronjob": "k8s-cj",
                "k8s-node": "k8s-node",
            }

            for rel_info in pending_relations:
                try:
                    source_entity = await self.entity_service.repo.get_by_identifier(
                        rel_info["source_blueprint_id"], rel_info["source_identifier"]
                    )
                    if not source_entity:
                        continue

                    source_props = source_entity.properties or {}
                    cluster = source_props.get("cluster", "")
                    namespace = source_props.get("namespace", "")

                    for ref in rel_info["owner_refs"]:
                        owner_kind = ref.get("kind", "")
                        owner_name = ref.get("name", "")
                        if not owner_kind or not owner_name:
                            continue

                        target_bp_id_rel = _kind_to_blueprint.get(owner_kind)
                        relation_name = _kind_to_relation.get(owner_kind)
                        if not target_bp_id_rel or not relation_name:
                            continue

                        # Build owner identifier matching the JQ mapping pattern
                        prefix = _bp_to_prefix.get(target_bp_id_rel, target_bp_id_rel)
                        if namespace and owner_kind != "Node":
                            owner_identifier = f"{prefix}-{cluster}-{namespace}-{owner_name}"
                        else:
                            owner_identifier = f"{prefix}-{cluster}-{owner_name}"

                        target_entity = await self.entity_service.repo.get_by_identifier(
                            target_bp_id_rel, owner_identifier
                        )
                        if not target_entity:
                            # Owner entity may not exist yet -- skip silently
                            continue

                        try:
                            await self.entity_service.repo.create_relation(
                                source_id=source_entity.id,
                                target_id=target_entity.id,
                                relation_name=relation_name,
                            )
                            if self.graph_sync:
                                await self.graph_sync.sync_relation(
                                    source_entity.id, target_entity.id, relation_name
                                )
                            relations_created += 1
                        except Exception:
                            # Handle duplicate relations (IntegrityError) gracefully
                            logger.debug(
                                "Duplicate relation skipped: %s -> %s (%s)",
                                rel_info["source_identifier"],
                                owner_identifier,
                                relation_name,
                            )

                    # Create namespace relation for namespaced entities
                    if namespace and rel_info["source_blueprint_id"] != "k8s-namespace":
                        ns_identifier = f"k8s-ns-{cluster}-{namespace}"
                        ns_entity = await self.entity_service.repo.get_by_identifier(
                            "k8s-namespace", ns_identifier
                        )
                        if ns_entity:
                            try:
                                await self.entity_service.repo.create_relation(
                                    source_id=source_entity.id,
                                    target_id=ns_entity.id,
                                    relation_name="namespace",
                                )
                                if self.graph_sync:
                                    await self.graph_sync.sync_relation(
                                        source_entity.id, ns_entity.id, "namespace"
                                    )
                                relations_created += 1
                            except Exception:
                                logger.debug(
                                    "Duplicate namespace relation skipped: %s -> %s",
                                    rel_info["source_identifier"],
                                    ns_identifier,
                                )
                except Exception as exc:
                    # Relation creation failures should not fail the sync
                    logger.warning(
                        "Failed to create relation for %s: %s",
                        rel_info.get("source_identifier", "unknown"),
                        str(exc),
                    )

            if relations_created:
                logger.info("Created %d relations from __owner_refs", relations_created)

            # Determine final status
            total = created + updated + len(errors_list)
            if errors_list and (created + updated) > 0:
                status = "completed_with_errors"
            elif errors_list and (created + updated) == 0:
                status = "failed"
            else:
                status = "completed"

            # Update sync run
            await self.repo.update_sync_run(
                sync_run.id,
                status=status,
                completed_at=datetime.now(UTC),
                entities_processed=total,
                entities_created=created,
                entities_updated=updated,
                errors={"items": errors_list} if errors_list else {},
            )

            # Update sync state with last_sync_at
            new_state = dict(integration.sync_state or {})
            new_state["last_sync_at"] = datetime.now(UTC).isoformat()
            await self.repo.update_integration(integration.id, sync_state=new_state)

            return await self.repo.get_sync_run(sync_run.id)

        except Exception as e:
            logger.exception("Sync execution failed for run %s", sync_run_id)
            await self.repo.update_sync_run(
                sync_run.id,
                status="failed",
                completed_at=datetime.now(UTC),
                errors={"items": [{"error": str(e)}]},
            )
            return await self.repo.get_sync_run(sync_run.id)


# Register built-in connectors
from context_lake.integrations.connector.mock import MockConnector  # noqa: E402

IntegrationService.register_connector("mock", MockConnector)

from context_lake.integrations.connector.gitlab import GitLabConnector  # noqa: E402

IntegrationService.register_connector("gitlab", GitLabConnector)

from context_lake.integrations.connector.github import GitHubConnector  # noqa: E402

IntegrationService.register_connector("github", GitHubConnector)

from context_lake.integrations.connector.kubernetes import KubernetesConnector  # noqa: E402

IntegrationService.register_connector("kubernetes", KubernetesConnector)


async def get_integration_service(
    session: AsyncSession = Depends(get_session),
) -> IntegrationService:
    """FastAPI dependency that provides an IntegrationService instance."""
    from context_lake.embeddings.client import EmbeddingClient
    from context_lake.embeddings.service import EmbeddingService
    from context_lake.graph.client import Neo4jClient
    from context_lake.graph.service import GraphSyncService

    from context_lake.provenance.service import ProvenanceService as _PS

    encryptor = CredentialEncryptor(settings.fernet_key)
    graph_sync = GraphSyncService() if Neo4jClient.is_connected() else None
    embedding_service = EmbeddingService(session) if EmbeddingClient.is_loaded() else None
    provenance_service = _PS(session)
    return IntegrationService(
        repo=IntegrationRepository(session),
        entity_service=EntityService(
            EntityRepository(session), BlueprintRepository(session), graph_sync, embedding_service, provenance_service
        ),
        blueprint_repo=BlueprintRepository(session),
        encryptor=encryptor,
        graph_sync=graph_sync,
    )
