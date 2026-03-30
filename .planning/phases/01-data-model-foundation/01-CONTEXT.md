# Phase 1: Data Model Foundation - Context

**Gathered:** 2026-03-30
**Status:** Ready for planning

<domain>
## Phase Boundary

Blueprint CRUD, property types, relations (single/many, required/optional), reverse relations, cascade behaviors, and PostgreSQL + JSONB storage. This is the type system that every other component builds on. No entities, no connectors, no graph — just the schema layer and its persistence.

</domain>

<decisions>
## Implementation Decisions

### Schema Design
- **D-01:** Port.io-style custom JSON format for Blueprint definitions — properties section with type/title/enum, relations as separate section, mirrorProperties and calculationProperties as separate sections (empty for Phase 1)
- **D-02:** Strict validation with type coercion on entity writes — validate every property, attempt coercion (e.g., string "42" to number 42) before rejecting
- **D-03:** Schema changes allowed even when existing entities don't comply — mark non-compliant entities with a flag, don't block the schema update (matches Port.io approach)
- **D-04:** Blueprint identifiers are immutable after creation — set once, never renamed. Title is mutable.

### Relation Modeling
- **D-05:** Relation metadata (cascade behavior, required/optional, single/many) is stored in the Blueprint definition — the junction table (entity_relations) holds only the link between entities
- **D-06:** Reverse relations: user can optionally provide a custom name when defining a forward relation. If not provided, system auto-generates a name.
- **D-07:** Default cascade behavior is RESTRICT (block deletion if dependents exist) when not explicitly specified
- **D-08:** Circular mandatory relations (A requires B, B requires A) are allowed at schema definition time but the system warns about them

### API Conventions
- **D-09:** Cursor-based pagination for all list endpoints — opaque cursor token, stable under concurrent writes
- **D-10:** RFC 7807 Problem Details format for all error responses — {type, title, status, detail, instance}
- **D-11:** Upsert pattern included from Phase 1 — POST with ?upsert=true for create-or-update in one call
- **D-12:** Auto-generated OpenAPI/Swagger documentation via FastAPI's built-in /docs endpoint

### Project Structure
- **D-13:** Monorepo with domain-based organization — each domain (blueprints/, entities/, integrations/, knowledge_graph/) has its own models, API routes, and service logic
- **D-14:** uv for Python package/dependency management
- **D-15:** Frontend (Next.js, Phase 8) lives in same repo — backend/ and frontend/ directories at root level
- **D-16:** Docker Compose for local development — PostgreSQL, Neo4j, Redis as containerized services

### Claude's Discretion
- Exact Pydantic model structure for Blueprint validation
- Database migration tool choice (Alembic or alternatives)
- Blueprint schema caching strategy
- Auto-generated reverse relation naming convention

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Architecture Specification
- `idp-architecture.docx` — Full system architecture document. Sections 2.1 (Dynamic Schema Registry), 2.2 (Relation Engine), 2.4 (Database Design) are directly relevant to Phase 1. Contains PostgreSQL schema DDL, Blueprint JSON structure examples, property type table, relation type table, and cascade behavior definitions.

### Research Outputs
- `.planning/research/STACK.md` — Technology stack decisions: FastAPI, Pydantic 2, asyncpg, SQLAlchemy 2.0, PostgreSQL + JSONB
- `.planning/research/ARCHITECTURE.md` — Component boundaries, data flow, build order
- `.planning/research/PITFALLS.md` — JSONB GIN index traps, schema validation pipeline considerations

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- None — greenfield project, no existing code

### Established Patterns
- None — this phase establishes the foundational patterns

### Integration Points
- Phase 2 (Entity Engine & API) will build directly on Blueprint models and validation logic from this phase
- Phase 3 (Integration Framework) will use the upsert API endpoint established here
- Phase 6 (Knowledge Graph) will consume relation data from the junction table

</code_context>

<specifics>
## Specific Ideas

- Follow Port.io's Blueprint structure closely — the architecture doc has detailed examples of the exact JSON format
- The PostgreSQL schema from the architecture doc (section 2.4.1) should be the starting point for table design
- Blueprint identifier pattern: lowercase alphanumeric with hyphens (e.g., "microservice", "deployment-config")

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---

*Phase: 01-data-model-foundation*
*Context gathered: 2026-03-30*
