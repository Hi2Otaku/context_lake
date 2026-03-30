# Technology Stack

**Project:** Context Lake -- Internal Developer Portal
**Researched:** 2026-03-30
**Overall confidence:** MEDIUM-HIGH (most choices verified against current releases; some version pins based on PyPI/NPM search results)

---

## Recommended Stack

### Core Framework

| Technology | Version | Purpose | Why | Confidence |
|------------|---------|---------|-----|------------|
| Python | 3.12+ | Runtime | Mature async support, type hints, broad library ecosystem. 3.12 has significant performance improvements. Avoid 3.13 in production until ecosystem catches up. | HIGH |
| FastAPI | 0.128.x | REST API framework | Async-native, automatic OpenAPI docs, Pydantic integration for request/response validation. The project is API-first with dynamic schemas -- FastAPI's type system maps perfectly to Blueprint validation. SSE support (added recently) useful for real-time sync status. | HIGH |
| Uvicorn | 0.41.x | ASGI server | Standard FastAPI deployment server. Use with `--workers` for production multi-process. | HIGH |
| Pydantic | 2.12.x | Data validation & settings | Core to FastAPI. Also used for Blueprint property validation, config management via pydantic-settings, and serialization of JSONB data. V2 is 5-50x faster than V1. | HIGH |

### Database -- Primary Store

| Technology | Version | Purpose | Why | Confidence |
|------------|---------|---------|-----|------------|
| PostgreSQL | 16+ | Entity/Blueprint storage | JSONB for dynamic entity properties, GIN indexes for fast property queries, mature ACID transactions. The project needs dynamic schemas without DDL migrations per blueprint -- JSONB is the correct pattern. | HIGH |
| SQLAlchemy | 2.0.48 | ORM / query builder | Async support via `AsyncSession`, first-class JSONB operators, mature migration tooling. Use 2.0 style (not legacy 1.x patterns). The 2.1 beta exists but is not production-ready. | HIGH |
| asyncpg | 0.30.x | Async PostgreSQL driver | 5x faster than psycopg3 for simple queries. Since the app is async-first (FastAPI) and we need high throughput for catalog queries, asyncpg is the right driver. Use via SQLAlchemy's `postgresql+asyncpg` dialect. | HIGH |
| Alembic | 1.18.x | Schema migrations | Standard SQLAlchemy migration tool. Manages the fixed schema (blueprints table, entities table, relations table) -- NOT the dynamic JSONB content. Supports async via `run_async`. | HIGH |

### Database -- Knowledge Graph

| Technology | Version | Purpose | Why | Confidence |
|------------|---------|---------|-----|------------|
| Neo4j Community | 2025.x (CalVer) | Graph traversal & queries | Multi-hop dependency queries, blast radius analysis, impact assessment. PostgreSQL can do basic graph queries with recursive CTEs but falls apart at 3+ hops with variable-length paths. Neo4j is purpose-built for this. Community Edition is free, single-node (sufficient for single-org deployment). | HIGH |
| neo4j (Python driver) | 6.1.x | Neo4j client | Official driver. Do NOT use the deprecated `neo4j-driver` package. Supports async via `AsyncDriver`. Thin, fast, well-maintained. | HIGH |

**Do NOT use neomodel.** While neomodel is a nice OGM, the dynamic schema nature of Blueprints means entity types are defined at runtime, not as Python classes. An OGM's static class-to-node mapping fights the core design. Use raw Cypher via the official driver.

### Mapping Engine

| Technology | Version | Purpose | Why | Confidence |
|------------|---------|---------|-----|------------|
| jq (Python bindings) | 1.11.x (`jq` package) | JQ expression evaluation | Binds to jq 1.8.1 C library. Compile-then-execute pattern is efficient for repeated mapping evaluations. Has Windows wheels (important -- project runs on Windows). | MEDIUM-HIGH |

**Do NOT use pyjq** -- requires compilation tools on Windows and is incompatible with the `jq` package API. **Do NOT use jqpy** -- wraps the jq CLI binary rather than linking the library, which adds subprocess overhead per evaluation.

**Fallback option:** If jq.py causes Windows build issues in CI, consider `jqpy` (baterflyrity/jqpy) as a zero-compilation alternative, accepting the performance tradeoff. Test jq.py first -- it now ships Windows AMD64 wheels.

### Task Queue & Background Processing

| Technology | Version | Purpose | Why | Confidence |
|------------|---------|---------|-----|------------|
| Celery | 5.4.x | Background sync jobs | Integration syncs (GitLab, GitHub, K8s) are long-running, need retry logic, scheduling (periodic full sync), and dead letter handling. Celery is battle-tested for this. Dramatiq is simpler but Celery's periodic task support (celery-beat) and chain/chord workflows are needed for sync orchestration. | MEDIUM-HIGH |
| Redis | 7.x | Celery broker + caching | Message broker for Celery, cache layer for Blueprint schema lookups (hot path), and pub/sub for CDC notifications between PostgreSQL and Neo4j sync. Single dependency for three concerns. | HIGH |

### Frontend

| Technology | Version | Purpose | Why | Confidence |
|------------|---------|---------|-----|------------|
| React | 19.x | UI framework | Dominant ecosystem, best library availability for the required UI components (tables, forms, graph viz). | HIGH |
| Next.js | 15.x | React framework | App Router for file-based routing, SSR for catalog pages, API routes as BFF layer if needed. Stick with 15 (stable) -- Next.js 16 is too new for production. | MEDIUM-HIGH |
| TypeScript | 5.x | Type safety | Non-negotiable for a dynamic-schema UI. Blueprint property types must be reflected in the frontend type system. | HIGH |
| Tailwind CSS | 4.x | Styling | Utility-first, fast iteration, no component lock-in. Pairs with shadcn/ui for pre-built components. | HIGH |
| shadcn/ui | latest | Component library | Not a dependency -- copies components into your project. Built on Radix UI primitives (accessible, unstyled) + Tailwind. Gives table, form, dialog, command palette components needed for catalog UI. No version lock-in since it's copy-paste. | MEDIUM-HIGH |
| react-force-graph | 1.x | Graph visualization | 2D/3D force-directed graphs using Canvas/WebGL (fast). Built on d3-force. Good for entity relationship visualization. Cytoscape.js is more feature-rich but heavier -- react-force-graph is sufficient for dependency graph exploration and easier to integrate with React. | MEDIUM |
| @tanstack/react-query | 5.x | Server state management | Handles caching, refetching, optimistic updates for catalog data. Essential for keeping the catalog UI responsive. | HIGH |
| @tanstack/react-table | 8.x | Data table | Headless table for catalog list views. Handles sorting, filtering, pagination without UI opinions. | HIGH |

### Authentication

| Technology | Version | Purpose | Why | Confidence |
|------------|---------|---------|-----|------------|
| python-jose[cryptography] | 3.3.x | JWT token handling | JOSE standard superset of JWT. Used by FastAPI's official security tutorial. Handles token creation, verification, and claim extraction. | HIGH |
| passlib[bcrypt] | 1.7.x | Password hashing | Industry standard for password storage. Used alongside python-jose for the auth flow. | HIGH |

### Supporting Libraries

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| httpx | 0.28.x | Async HTTP client | All integration connectors (GitLab API, GitHub API, K8s API). Async-native, connection pooling, retry support. |
| kubernetes (client) | 31.x | K8s API client | Kubernetes connector specifically. Official client with watch support for real-time sync. |
| pydantic-settings | 2.x | Configuration | Loading config from env vars, .env files. Typed configuration for connectors, database URLs, secrets. |
| structlog | 24.x | Structured logging | JSON-formatted logs for production observability. Pairs with standard logging. |
| pytest | 8.x | Testing | Test framework. Use with pytest-asyncio for async test support. |
| pytest-asyncio | 0.24.x | Async test support | Testing async FastAPI endpoints and database operations. |
| testcontainers | 4.x | Integration testing | Spin up PostgreSQL and Neo4j containers for integration tests. Avoids mocking database behavior. |
| ruff | 0.9.x | Linting + formatting | Replaces flake8, isort, black in a single tool. 10-100x faster. |

### DevOps & Infrastructure

| Technology | Version | Purpose | Why |
|------------|---------|---------|-----|
| Docker | latest | Containerization | PostgreSQL, Neo4j, Redis as dev containers. App container for deployment. |
| Docker Compose | v2 | Local dev orchestration | Single `docker compose up` for full stack (pg + neo4j + redis + app). |
| Gunicorn | 23.x | Production process manager | Manages Uvicorn workers in production. Use `gunicorn -k uvicorn.workers.UvicornWorker`. |

---

## Alternatives Considered

| Category | Recommended | Alternative | Why Not |
|----------|-------------|-------------|---------|
| Web Framework | FastAPI | Django REST Framework | Django's ORM assumes static models -- fights dynamic Blueprint/Entity schema. Django admin is irrelevant (entities are dynamic). FastAPI's async-native design is better for integration connectors doing I/O. |
| Web Framework | FastAPI | Flask | No async support without hacks. No built-in validation. No automatic OpenAPI. Too bare-bones for this project's scope. |
| PostgreSQL Driver | asyncpg | psycopg3 | asyncpg is faster for the simple-query patterns (JSONB CRUD) this app needs. psycopg3 is better if you need LISTEN/NOTIFY or sync+async in one driver, but we use Redis pub/sub instead. |
| Graph DB | Neo4j | Apache AGE (PG extension) | AGE adds graph queries to PostgreSQL but is less mature, limited Cypher support, and poor Python tooling. Neo4j's query planner is optimized for multi-hop traversals. |
| Graph DB | Neo4j | ArangoDB | Multi-model (doc + graph) sounds appealing but adds operational complexity. PostgreSQL already handles documents (JSONB). Neo4j is purpose-built for graphs. |
| Graph OGM | Raw Cypher | neomodel | Dynamic schemas mean entity types are created at runtime. Neomodel requires Python class definitions per node type -- fundamentally incompatible with Blueprint-driven entities. |
| JQ Bindings | jq (1.11.x) | pyjq | pyjq requires build tools on Windows, hasn't been updated recently. jq.py has prebuilt Windows wheels and binds to newer jq 1.8.1. |
| Task Queue | Celery | Dramatiq | Dramatiq is simpler but lacks built-in periodic scheduling (celery-beat). Integration syncs need scheduled full-sync + on-demand incremental sync. |
| Task Queue | Celery | ARQ | ARQ underperforms in benchmarks and lacks multi-worker support. Not suitable for production sync workloads. |
| Frontend Framework | Next.js | Vite + React | Vite is lighter but we need SSR for catalog SEO (internal search indexing), API route proxying, and file-based routing for the many catalog pages. |
| Component Library | shadcn/ui | Ant Design | Ant Design is heavier (200KB+ gzipped), opinionated styling that's hard to customize for a custom portal look. shadcn/ui gives building blocks without style lock-in. |
| Graph Viz | react-force-graph | Cytoscape.js | Cytoscape is more feature-rich but heavier to learn and integrate. react-force-graph covers force-directed layout needs with a simpler React API. Can upgrade to Cytoscape later if needed. |
| Styling | Tailwind CSS | CSS Modules | Tailwind is faster for iteration, produces smaller bundles with purging, and pairs perfectly with shadcn/ui. |

---

## Architecture Decision: Dual Store Sync

The PostgreSQL + Neo4j dual store requires a sync mechanism. Recommended approach:

**Event-driven sync via application layer:**
1. Entity CRUD operations write to PostgreSQL (source of truth)
2. After successful PG commit, publish event to Redis pub/sub
3. Neo4j sync worker consumes events, updates graph nodes/edges
4. On failure, events are retried via Celery dead-letter queue

**Do NOT use PostgreSQL CDC (logical replication)** for this. CDC adds operational complexity (WAL management, replication slots) and the sync logic needs application-level context (Blueprint definitions) to construct graph nodes correctly. Application-layer events are simpler and more debuggable.

---

## Installation

```bash
# Core backend
pip install fastapi==0.128.0 uvicorn[standard]==0.41.0 pydantic==2.12.5 pydantic-settings==2.8.1

# Database
pip install sqlalchemy[asyncio]==2.0.48 asyncpg==0.30.0 alembic==1.18.4

# Neo4j
pip install neo4j==6.1.0

# JQ mapping
pip install jq==1.11.0

# Task queue
pip install celery[redis]==5.4.0 redis==5.2.1

# Auth
pip install python-jose[cryptography]==3.3.0 passlib[bcrypt]==1.7.4

# HTTP clients for connectors
pip install httpx==0.28.1 kubernetes==31.0.0

# Observability
pip install structlog==24.4.0

# Dev dependencies
pip install pytest==8.3.4 pytest-asyncio==0.24.0 testcontainers==4.9.0 ruff==0.9.4
```

```bash
# Frontend
npx create-next-app@15 --typescript --tailwind --app
npm install @tanstack/react-query @tanstack/react-table react-force-graph-2d
npx shadcn@latest init
```

---

## Version Pinning Strategy

Pin **major.minor** in requirements, allow patch updates:
- `fastapi>=0.128.0,<0.129.0`
- `sqlalchemy>=2.0.48,<2.1.0` (2.1 is beta -- do not adopt yet)
- `neo4j>=6.1.0,<7.0.0`
- `pydantic>=2.12.0,<3.0.0`

Use a lockfile (pip-compile from pip-tools, or uv.lock from uv) for reproducible builds.

**Recommended package manager:** `uv` -- 10-100x faster than pip, built-in lockfile support, replaces pip + pip-tools + virtualenv.

---

## Sources

- FastAPI releases: https://pypi.org/project/fastapi/ (v0.128.0, Feb 2026)
- SQLAlchemy releases: https://pypi.org/project/SQLAlchemy/ (v2.0.48, Mar 2026)
- Neo4j Python driver: https://pypi.org/project/neo4j/ (v6.1.0, Jan 2026)
- Neo4j versioning: https://neo4j.com/developer/kb/neo4j-supported-versions/ (CalVer 2025.x)
- jq Python bindings: https://pypi.org/project/jq/ (v1.11.0, Jan 2026)
- Pydantic releases: https://pypi.org/project/pydantic/ (v2.12.5, Nov 2025)
- Alembic releases: https://pypi.org/project/alembic/ (v1.18.4, Feb 2026)
- Uvicorn releases: https://github.com/Kludex/uvicorn/releases (v0.41.0, Feb 2026)
- asyncpg vs psycopg3: https://fernandoarteaga.dev/blog/psycopg-vs-asyncpg/
- FastAPI JWT auth: https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/
- react-force-graph: https://github.com/vasturiano/react-force-graph
- Port.io Ocean (reference architecture): https://github.com/port-labs
- Backstage lessons learned: https://getdx.com/blog/spotify-backstage/
- Next.js 15: https://nextjs.org/blog/next-15 (stable Oct 2024, current 15.2.4)
