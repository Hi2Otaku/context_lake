# Milestones

## v1.2 Redesign GraphUI (Shipped: 2026-03-31)

**Phases completed:** 5 phases, 6 plans, 9 tasks

**Key accomplishments:**

- GET /api/v1/blueprints/graph endpoint with batch GROUP BY entity counts and reverse-relation-filtered edges, backed by 6 integration tests
- TypeScript data model types, react-query hook for /blueprints/graph, and /data-model page shell with sidebar navigation -- ready for React Flow rendering in Phase 13
- Commit:
- 1. [Rule 1 - Bug] TypeScript error on MiniMap nodeColor callback

---

## v1.0 MVP (Shipped: 2026-03-31)

**Phases completed:** 8 phases, 21 plans, 41 tasks

**Key accomplishments:**

- FastAPI backend with SQLAlchemy 2.0 async models (Blueprint, Entity, EntityRelation), Alembic migrations, Docker Compose PostgreSQL, and shared infrastructure (config, RFC 7807 errors, cursor pagination)
- Full Blueprint CRUD API with 12 property types, reverse relation auto-generation, cascade behavior, cursor pagination, and 40 passing tests
- EntityService.delete_entity enforcing all 4 cascade behaviors (RESTRICT/CASCADE/SET_NULL/DETACH) with recursive deletion and circular-graph protection
- JWT auth with bcrypt password hashing via pwdlib, PyJWT token creation/verification, OAuth2 password flow endpoint, and get_current_user FastAPI dependency protecting all blueprint routes
- Full entity CRUD service with build_validator_model schema validation, JSONB owner array enforcement, and cursor-paginated listing
- Entity CRUD and cross-entity search REST endpoints with JWT auth enforcement and full integration test coverage (93 tests passing)
- Relations REST API with create/list/delete endpoints, fixed Alembic migration chain, and 11 integration tests closing APUI-01

---

## v1.1 Update Graph System (Shipped: 2026-03-31)

**Phases completed:** 2 phases (9-10), schema validation pipeline

**Key accomplishments:**

- Schema validation pipeline with dry-run support, validator cache with invalidation
- Two-pass blueprint seeding for circular relation dependencies
- Entity provenance table and integration priority column (migration 007)

---
