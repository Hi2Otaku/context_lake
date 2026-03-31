from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator


class PropertyType(str, Enum):
    """Supported property types for Blueprint schema definitions."""

    STRING = "string"
    NUMBER = "number"
    BOOLEAN = "boolean"
    ARRAY = "array"
    OBJECT = "object"


class PropertyFormat(str, Enum):
    """Format variants for string-type properties."""

    URL = "url"
    EMAIL = "email"
    DATETIME = "datetime"
    MARKDOWN = "markdown"
    USER = "user"
    TEAM = "team"


class PropertyDefinition(BaseModel):
    """Definition of a single property within a Blueprint schema."""

    type: PropertyType
    title: str
    description: str | None = None
    format: PropertyFormat | None = None
    enum: list[str] | None = None
    default: Any | None = None


class RelationDefinition(BaseModel):
    """Definition of a relation between Blueprints."""

    target: str  # target blueprint identifier
    many: bool = False
    required: bool = False
    title: str
    on_delete: str = "RESTRICT"  # CASCADE, SET_NULL, RESTRICT, DETACH (D-07: default RESTRICT)
    reverse_name: str | None = None  # custom reverse relation name (D-06)

    @field_validator("on_delete")
    @classmethod
    def validate_on_delete(cls, v: str) -> str:
        allowed = {"CASCADE", "SET_NULL", "RESTRICT", "DETACH"}
        if v.upper() not in allowed:
            raise ValueError(f"on_delete must be one of: {allowed}")
        return v.upper()


class SchemaDefinition(BaseModel):
    """Schema section of a Blueprint: properties and required fields."""

    properties: dict[str, PropertyDefinition] = {}
    required: list[str] = []


class BlueprintCreate(BaseModel):
    """Request schema for creating a new Blueprint."""

    identifier: str = Field(pattern=r"^[a-z][a-z0-9-]*$", min_length=1, max_length=255)
    title: str = Field(min_length=1, max_length=500)
    icon: str | None = None
    description: str | None = None
    schema_: SchemaDefinition = Field(alias="schema", default_factory=SchemaDefinition)
    relations: dict[str, RelationDefinition] = {}

    model_config = ConfigDict(populate_by_name=True)


class BlueprintUpdate(BaseModel):
    """Request schema for updating a Blueprint. Identifier is immutable (D-04)."""

    title: str | None = Field(None, min_length=1, max_length=500)
    icon: str | None = None
    description: str | None = None
    schema_: SchemaDefinition | None = Field(None, alias="schema")
    relations: dict[str, RelationDefinition] | None = None

    model_config = ConfigDict(populate_by_name=True)


class SchemaChangeResponse(BaseModel):
    """API response model for dry-run schema change impact analysis."""

    total_entities: int
    affected_count: int
    safe_to_apply: bool
    violations: list[dict] = []


class BlueprintResponse(BaseModel):
    """Response schema for Blueprint data."""

    identifier: str
    title: str
    icon: str | None
    description: str | None
    schema_: dict = Field(alias="schema")
    relations: dict
    mirror_properties: dict
    calculation_properties: dict
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class DataModelNode(BaseModel):
    """A blueprint node in the data model graph."""

    identifier: str
    title: str
    icon: str | None
    description: str | None
    entity_count: int


class DataModelEdge(BaseModel):
    """A relation edge between two blueprint nodes."""

    source: str  # source blueprint identifier
    target: str  # target blueprint identifier
    relation_id: str  # relation key name
    title: str  # human-readable relation name
    many: bool  # single vs many cardinality
    required: bool


class DataModelGraphResponse(BaseModel):
    """Aggregated graph response with all blueprint nodes and relation edges."""

    nodes: list[DataModelNode]
    edges: list[DataModelEdge]
