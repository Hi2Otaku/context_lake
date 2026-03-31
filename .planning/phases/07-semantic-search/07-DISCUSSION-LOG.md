# Phase 7: Semantic Search - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-03-31
**Phase:** 07-semantic-search
**Areas discussed:** Embedding model, Storage & indexing, Embedding lifecycle, Search API design

---

## Embedding Model

| Option | Description | Selected |
|--------|-------------|----------|
| Local sentence-transformers | Run all-MiniLM-L6-v2 locally. Free, no API keys, ~5ms/embedding, 384-dim. | ✓ |
| OpenAI text-embedding-3-small | API-based, 1536-dim. Higher quality but costs money, external dependency. | |
| Pluggable interface | Abstract provider with local default + optional API. More flexible but more code. | |

**User's choice:** Local sentence-transformers
**Notes:** No external dependencies preferred

---

## Storage & Indexing

| Option | Description | Selected |
|--------|-------------|----------|
| pgvector extension | Add to existing PostgreSQL. Cosine similarity via <=> operator. No new infra. | ✓ |
| Dedicated vector DB (Qdrant) | Separate service optimized for similarity search. Adds infrastructure complexity. | |
| In-memory (FAISS/Annoy) | Fast but doesn't persist, limited by RAM, requires rebuild on restart. | |

**User's choice:** pgvector extension
**Notes:** Keeps infrastructure simple, single PostgreSQL for everything

---

## Embedding Lifecycle

### Q1: Generation timing

| Option | Description | Selected |
|--------|-------------|----------|
| On entity create/update | Synchronous, same pattern as Neo4j hooks. ~5ms overhead. | ✓ |
| Background batch job | Celery task, decoupled but stale between runs. | |
| Both real-time + batch | Real-time + batch re-embed command. Most robust but more code. | |

**User's choice:** On entity create/update

### Q2: Fields to embed

| Option | Description | Selected |
|--------|-------------|----------|
| Title + blueprint type | Concatenate "payment-service GitRepository". Lightweight. | ✓ |
| Title + type + key properties | Richer vectors but needs per-blueprint config. | |
| You decide | Claude picks. | |

**User's choice:** Title + blueprint type

---

## Search API Design

### Q1: API exposure

| Option | Description | Selected |
|--------|-------------|----------|
| New dedicated endpoint | POST /api/v1/entities/semantic-search. Separate from structured search. | ✓ |
| Extend existing search | Add mode parameter to existing endpoint. | |
| Hybrid on existing | Both text + semantic merged. More complex. | |

**User's choice:** New dedicated endpoint

### Q2: Blueprint filter

| Option | Description | Selected |
|--------|-------------|----------|
| Yes — optional blueprint filter | Narrow semantic search by entity type. | ✓ |
| No filtering | Pure semantic across all types. | |
| You decide | Claude picks. | |

**User's choice:** Yes — optional blueprint filter

---

## Claude's Discretion

- Exact sentence-transformers model selection
- pgvector index type and parameters
- Embedding table schema design
- Similarity score threshold
- Model loading strategy
- Batch re-embed command (nice-to-have)

## Deferred Ideas

None — discussion stayed within phase scope
