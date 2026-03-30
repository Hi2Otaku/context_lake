# Context Lake — Internal Developer Portal

## What This Is

An Internal Developer Portal (IDP) that provides a dynamic Software Catalog with a Knowledge Graph (Context Lake) on top. It lets an organization define custom entity types (Blueprints), automatically sync data from infrastructure tools (GitLab, GitHub, Kubernetes), and query the resulting knowledge graph for dependency analysis and impact assessment. Accessed via REST API and web UI. Architecture reference: Port.io.

## Core Value

A unified, automatically-synced catalog of all software entities and their relationships, queryable as a knowledge graph for impact analysis and dependency understanding.

## Requirements

### Validated

(None yet — ship to validate)

### Active

- [ ] Dynamic Blueprint CRUD — define entity types, properties, and relations at runtime
- [ ] Property types — string, number, boolean, array, object, and format variants (url, email, datetime, markdown, user, team)
- [ ] Relation Engine — single/many, required/optional, reverse relations, cascade behaviors
- [ ] Derived Properties — mirror properties and calculation properties (count, avg, sum, min, max)
- [ ] Schema validation pipeline — syntax validation, relation validation, migration checks, cache invalidation
- [ ] Entity CRUD with JSONB storage — create, read, update, delete entities conforming to blueprints
- [ ] Integration connector architecture — plugin-based connectors with auth, data fetching, error handling, normalization, state tracking
- [ ] GitLab connector — repos, teams, languages, CI status
- [ ] GitHub connector — repos, teams, languages, CI status
- [ ] Kubernetes connector — namespaces, deployments, pods, services, health
- [ ] JQ-based mapping engine — transform source data to entities using JQ expressions
- [ ] Sync mechanisms — full sync, incremental polling, webhook real-time sync
- [ ] Entity provenance — track which integration sourced which properties, conflict resolution
- [ ] Knowledge Graph construction — entities and relations as graph nodes/edges, implicit nodes (temporal, metric)
- [ ] Multi-hop graph queries — dependency traversal, impact analysis, blast radius
- [ ] Semantic search — vector embeddings for natural language entity search
- [ ] REST API — Blueprint CRUD, Entity CRUD, Relations, Search, Graph query endpoints
- [ ] Web UI — catalog browser (table/card view), entity detail page, blueprint editor, graph visualization, search
- [ ] Authentication — JWT-based API auth

### Out of Scope

- MCP interface for AI agents — not needed in current scope, no AI agent integration
- Scorecard & Policy Engine — deferred to future milestone
- Self-service Actions — deferred to future milestone
- Full RBAC with entity-level permissions — deferred, basic auth sufficient for now
- ArgoCD connector — deferred to next connector batch
- Cloud provider connectors (AWS/GCP/Azure) — deferred
- Jira/Datadog/SonarQube connectors — deferred
- Multi-tenant isolation — single org deployment
- SSO/SAML — deferred to enterprise phase

## Context

- Architecture follows Port.io's design patterns (Dynamic Blueprints, Port Ocean connectors, JQ mapping)
- Real organization use — will connect to actual GitLab, GitHub, and Kubernetes infrastructure
- The architecture document (`idp-architecture.docx`) contains detailed specs including database schemas, connector interfaces, API endpoint designs, and JQ mapping examples
- PostgreSQL + JSONB for entity storage with Neo4j for graph queries (dual store from day one)
- Python for backend (connector interface defined in Python in the architecture doc)
- Context Lake is the key differentiator — transforms a passive catalog into a queryable knowledge graph

## Constraints

- **Database**: PostgreSQL + JSONB for entity/blueprint storage, Neo4j for graph traversal — dual store architecture
- **Data consistency**: Must maintain consistency between PostgreSQL and Neo4j (CDC or event-driven sync)
- **Connector pattern**: Plugin architecture with base class — each connector handles auth, fetch, error handling, normalization, state tracking independently

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| PostgreSQL + Neo4j dual store | Best of both worlds — JSONB flexibility for CRUD, Neo4j for multi-hop graph queries. Context Lake is core scope so graph DB needed from start | — Pending |
| JQ for mapping engine | Standardized, powerful, well-tooled, developer-familiar. Matches Port.io approach | — Pending |
| No MCP/AI agent interface | AI agents not in current scope — focus on catalog + graph foundation first | — Pending |
| No Scorecards/Actions | Layers 4-5 deferred — get the data foundation right first | — Pending |

## Evolution

This document evolves at phase transitions and milestone boundaries.

**After each phase transition** (via `/gsd:transition`):
1. Requirements invalidated? → Move to Out of Scope with reason
2. Requirements validated? → Move to Validated with phase reference
3. New requirements emerged? → Add to Active
4. Decisions to log? → Add to Key Decisions
5. "What This Is" still accurate? → Update if drifted

**After each milestone** (via `/gsd:complete-milestone`):
1. Full review of all sections
2. Core Value check — still the right priority?
3. Audit Out of Scope — reasons still valid?
4. Update Context with current state

---
*Last updated: 2026-03-30 after initialization*
