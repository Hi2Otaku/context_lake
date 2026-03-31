"""Pydantic response schemas for graph operations."""

from pydantic import BaseModel


class GraphNodeResponse(BaseModel):
    pg_id: str
    title: str
    identifier: str
    blueprint_id: str


class TraversalNode(BaseModel):
    pg_id: str
    title: str
    identifier: str
    blueprint_id: str
    depth: int


class TraversalResponse(BaseModel):
    start_entity_id: str
    depth: int
    nodes: list[TraversalNode]


class BlastRadiusNode(BaseModel):
    pg_id: str
    title: str
    identifier: str
    blueprint_id: str
    depth: int
    path: list[str]


class BlastRadiusResponse(BaseModel):
    target_entity_id: str
    max_depth: int
    affected: list[BlastRadiusNode]
    total_affected: int


class GraphHealthResponse(BaseModel):
    neo4j_connected: bool
    pg_entity_count: int
    neo4j_entity_count: int
    pg_relation_count: int
    neo4j_relation_count: int
    in_sync: bool
