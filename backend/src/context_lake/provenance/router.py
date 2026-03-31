"""Provenance API endpoints for querying property-level data sources and audit trails."""

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from context_lake.database import get_session
from context_lake.provenance.schemas import ProvenanceInfo, ProvenanceRecord
from context_lake.provenance.service import ProvenanceService

router = APIRouter(
    prefix="/api/provenance",
    tags=["provenance"],
)


async def get_provenance_service(
    session: AsyncSession = Depends(get_session),
) -> ProvenanceService:
    """FastAPI dependency that provides a ProvenanceService instance."""
    return ProvenanceService(session)


@router.get("/{entity_id}", response_model=dict[str, ProvenanceInfo])
async def get_provenance(
    entity_id: uuid.UUID,
    service: ProvenanceService = Depends(get_provenance_service),
):
    """Return current provenance map for all properties of an entity (D-08)."""
    return await service.get_provenance_for_entity(entity_id)


@router.get("/{entity_id}/{property_key}/history", response_model=list[ProvenanceRecord])
async def get_audit_trail(
    entity_id: uuid.UUID,
    property_key: str,
    service: ProvenanceService = Depends(get_provenance_service),
):
    """Return audit trail for a specific property of an entity (D-08)."""
    return await service.get_audit_trail(entity_id, property_key)


@router.get("/{entity_id}/conflicts-count")
async def get_conflicts_count(
    entity_id: uuid.UUID,
    service: ProvenanceService = Depends(get_provenance_service),
):
    """Return the number of conflict-resolved provenance records for an entity."""
    count = await service.count_conflicts(entity_id)
    return {"conflicts_count": count}
