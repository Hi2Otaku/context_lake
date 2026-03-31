# Context Lake — Internal Developer Portal

## What This Is

An Internal Developer Portal (IDP) that provides a dynamic Software Catalog with a Knowledge Graph (Context Lake) on top. It lets an organization define custom entity types (Blueprints), automatically sync data from infrastructure tools (GitLab, GitHub, Kubernetes), and query the resulting knowledge graph for dependency analysis and impact assessment. Accessed via REST API and web UI. Architecture reference: Port.io.

## Core Value

A unified, automatically-synced catalog of all software entities and their relationships, queryable as a knowledge graph for impact analysis and dependency understanding.

## Current Milestone: v1.2 Redesign GraphUI

**Goal:** Redesign the graph visualization to match Port.io's data model graph — a blueprint-level relationship diagram with polished node rendering, relation labels, and a standalone explorer page.

**Target features:**
- Standalone data model graph page (blueprint-level, like Port.io /settings/data-model)
- Rounded rectangle nodes with icon, blueprint name, and entity count
- Color-coded blueprints with consistent palette
- Labeled relation edges with direction arrows and single/many indicators
- Click-to-select with side panel showing blueprint details
- Zoom, pan, drag interaction with stable layout (no force jitter)
- Dark/light theme support

## Current State (v1.0 shipped)

- **Backend:** ~7,000 LOC Python (FastAPI + SQLAlchemy + asyncpg), 425 tests
- **Frontend:** ~4,700 LOC TypeScript (Next.js 15 + React 19 + shadcn/ui)
- **Infrastructure:** PostgreSQL + pgvector, Neo4j, Redis, Docker Compose
- **Connectors:** GitLab, GitHub, Kubernetes (3 connectors, 17 blueprint types)
- **Graph:** Neo4j knowledge graph with multi-hop traversal and blast radius queries
- **Search:** Structured (ILIKE) + semantic (sentence-transformers + pgvector)
- **UI:** Catalog browser (table/card), entity detail (tabbed), graph visualization, Cmd+K search

## Requirements

### Validated (v1.0)

- ✓ Dynamic Blueprint CRUD — define entity types, properties, and relations at runtime — v1.0
- ✓ Property types — string, number, boolean, array, object, and format variants — v1.0
- ✓ Relation Engine — single/many, required/optional, reverse relations, cascade behaviors — v1.0
- ✓ Entity CRUD with JSONB storage — v1.0
- ✓ Authentication — JWT-based API auth — v1.0
- ✓ REST API — Blueprint CRUD, Entity CRUD, Relations, Search, Graph endpoints — v1.0
- ✓ Integration connector architecture — plugin-based with auth, fetch, error handling — v1.0
- ✓ JQ-based mapping engine — v1.0
- ✓ Sync mechanisms — full sync, incremental polling — v1.0
- ✓ GitLab connector — repos, teams, languages, CI status — v1.0
- ✓ GitHub connector — repos, teams, languages, CI status — v1.0
- ✓ Kubernetes connector — namespaces, deployments, pods, services, health — v1.0
- ✓ Knowledge Graph — Neo4j graph construction, multi-hop traversal, blast radius — v1.0
- ✓ Semantic search — vector embeddings, natural language entity search — v1.0
- ✓ Web UI — catalog browser, entity detail, graph visualization, search — v1.0

### Active

- [ ] Derived Properties — mirror properties and calculation properties
- [ ] Schema validation pipeline — syntax validation, relation validation, migration checks
- [ ] Webhook real-time sync
- [ ] Entity provenance — track which integration sourced which properties
- [ ] Login page / auth UI
- [ ] Full graph explorer page (standalone, not just entity detail tab)

### Out of Scope

- MCP interface for AI agents — not needed in current scope
- Scorecard & Policy Engine — deferred to future milestone
- Self-service Actions — deferred to future milestone
- Full RBAC with entity-level permissions — basic auth sufficient
- ArgoCD connector — deferred to next connector batch
- Cloud provider connectors (AWS/GCP/Azure) — deferred
- Jira/Datadog/SonarQube connectors — deferred
- Multi-tenant isolation — single org deployment
- SSO/SAML — deferred to enterprise phase

## Context

- Architecture follows Port.io's design patterns (Dynamic Blueprints, Port Ocean connectors, JQ mapping)
- PostgreSQL (port 5433, pgvector-enabled) + Neo4j for dual store
- Python 3.12+ backend, Next.js 15 frontend
- 147 commits, 8 phases, 21 plans shipped in v1.0

## Constraints

- **Database**: PostgreSQL + JSONB for entity/blueprint storage, Neo4j for graph traversal — dual store architecture
- **Data consistency**: Service-layer hooks for synchronous Neo4j writes, rebuild command for reconciliation
- **Connector pattern**: Plugin architecture with base class — each connector handles auth, fetch, error handling, normalization, state tracking independently

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| PostgreSQL + Neo4j dual store | JSONB for CRUD, Neo4j for multi-hop graph | ✓ Working well |
| JQ for mapping engine | Standardized, Port.io pattern | ✓ Working well |
| Service-layer sync hooks | Synchronous Neo4j + embedding writes | ✓ Simple, immediate consistency |
| pgvector for embeddings | No extra infrastructure, PostgreSQL native | ✓ Working well |
| sentence-transformers local | No API keys, ~5ms/embedding | ✓ Working well |
| shadcn/ui + Tailwind | Copy-paste components, no vendor lock-in | ✓ Working well |
| No auth UI in v1 | Dev token via env vars | ⚠ Revisit for v1.1 |

## Evolution

This document evolves at phase transitions and milestone boundaries.

---
*Last updated: 2026-03-31 — v1.2 milestone started*
