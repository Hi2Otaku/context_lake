# Phase 7: Semantic Search - Research

**Researched:** 2026-03-31
**Domain:** Vector embeddings, semantic search, pgvector, sentence-transformers
**Confidence:** HIGH

## Summary

Phase 7 adds semantic search capability by embedding entity metadata (title + blueprint_id) using a local sentence-transformers model, storing vectors in PostgreSQL via pgvector, and exposing a new `POST /api/v1/entities/semantic-search` endpoint. The technical domain is well-understood: pgvector is the standard for PostgreSQL vector storage, sentence-transformers is the standard for local embedding generation, and both have mature Python integrations with SQLAlchemy/asyncpg.

The key architectural challenge is the testing strategy: existing tests use SQLite which cannot support pgvector's VECTOR type. Semantic search tests must either mock the embedding/vector-search layer or use testcontainers with real PostgreSQL. The embedding generation itself is straightforward (~5ms per embedding with MiniLM-L6-v2) and fits the existing service-layer hook pattern used for Neo4j sync.

**Primary recommendation:** Use `sentence-transformers` with `all-MiniLM-L6-v2` for embeddings, `pgvector` 0.4.x for storage with HNSW indexing, a separate `entity_embeddings` table linked by entity_id, and load the model once in FastAPI lifespan as a singleton.

<user_constraints>

## User Constraints (from CONTEXT.md)

### Locked Decisions
- **D-01:** Local sentence-transformers model (all-MiniLM-L6-v2 or similar). No API keys, no external dependency, ~5ms per embedding, 384-dimensional vectors.
- **D-02:** pgvector PostgreSQL extension for embedding storage. Vector column on an embeddings table (or on the entities table). Cosine similarity via `<=>` operator.
- **D-03:** Alembic migration to enable pgvector extension and add the vector column/table.
- **D-04:** Generate embeddings synchronously on entity create/update — same pattern as Neo4j sync hooks. ~5ms overhead with local model is negligible.
- **D-05:** Embed title + blueprint identifier concatenated (e.g. "payment-service GitRepository"). Lightweight, captures the most searchable info.
- **D-06:** New dedicated endpoint: `POST /api/v1/entities/semantic-search` with a natural language query string. Returns ranked results with similarity scores. Existing structured search unchanged.
- **D-07:** Optional `blueprint_id` filter parameter on semantic search to narrow results by entity type.

### Claude's Discretion
- Exact sentence-transformers model selection (MiniLM-L6-v2 vs alternatives)
- pgvector index type (IVFFlat vs HNSW) and parameters
- Embedding table schema (separate table vs column on entities)
- Similarity score threshold for result inclusion
- Model loading strategy (singleton, lazy init, etc.)
- Batch re-embed command for backfill (nice-to-have, not required)

### Deferred Ideas (OUT OF SCOPE)
None

</user_constraints>

<phase_requirements>

## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| GRPH-05 | System generates vector embeddings for entity metadata to enable semantic search | sentence-transformers model encodes title+blueprint_id to 384-dim vector, stored via pgvector in PostgreSQL, generated on entity create/update via service-layer hooks |
| GRPH-06 | User can search entities using natural language queries via semantic similarity | POST /api/v1/entities/semantic-search endpoint performs cosine similarity search via pgvector `<=>` operator, returns ranked results with scores |

</phase_requirements>

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| sentence-transformers | 5.2.x | Local embedding generation | Industry standard for local text embeddings. Wraps HuggingFace transformers with a simple encode() API. No API keys required. |
| pgvector (Python) | 0.4.2 | pgvector SQLAlchemy/asyncpg integration | Official Python bindings for pgvector. Provides VECTOR type for SQLAlchemy, register_vector for asyncpg, and distance operators. |
| pgvector (extension) | 0.8.x | PostgreSQL vector similarity search | Standard PostgreSQL extension for vector storage and similarity search. Supports HNSW and IVFFlat indexes. |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| numpy | (transitive) | Vector operations | Installed as dependency of sentence-transformers. Used for embedding array conversion. |
| torch | (transitive) | Model inference | Installed as dependency of sentence-transformers. CPU-only sufficient for MiniLM. |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| all-MiniLM-L6-v2 | all-MiniLM-L12-v2 | L12 is slightly more accurate but 2x slower (~10ms vs ~5ms). L6 is the sweet spot for catalog metadata. |
| all-MiniLM-L6-v2 | all-mpnet-base-v2 | MPNet is more accurate but 768-dim (2x storage) and ~3x slower. Overkill for short title+type strings. |
| pgvector | Separate vector DB (Qdrant, Milvus) | Adds infrastructure complexity. pgvector keeps everything in PostgreSQL — same backup, same HA, same connection. |
| HNSW index | IVFFlat index | IVFFlat is faster to build and uses less memory, but degrades with data changes (needs rebuild). HNSW handles incremental inserts well, which matches the entity create/update pattern. |

**Installation:**
```bash
# Backend dependencies
pip install "sentence-transformers>=5.0.0,<6.0.0" "pgvector>=0.4.0,<0.5.0"
```

**Docker Compose change:**
```yaml
# Replace postgres:16-alpine with pgvector image
postgres:
  image: pgvector/pgvector:0.8.0-pg16
```

**Version verification:** pgvector 0.4.2 (Dec 2025, PyPI). sentence-transformers 5.2.0 (PyPI, current). pgvector extension 0.8.x (Docker Hub pgvector/pgvector).

## Architecture Patterns

### Recommended Project Structure
```
backend/src/context_lake/
├── search/
│   ├── service.py          # Existing SearchService (unchanged)
│   ├── router.py           # Existing search router (unchanged)
│   ├── schemas.py          # Existing search schemas (unchanged)
│   ├── semantic_service.py # NEW: SemanticSearchService
│   ├── semantic_router.py  # NEW: semantic search endpoint
│   └── semantic_schemas.py # NEW: request/response schemas
├── embeddings/
│   ├── __init__.py
│   ├── models.py           # NEW: EntityEmbedding SQLAlchemy model
│   ├── service.py          # NEW: EmbeddingService (encode + store)
│   └── client.py           # NEW: Singleton model loader
├── entities/
│   └── service.py          # MODIFIED: add embedding hook in create/update/upsert
├── config.py               # MODIFIED: add embedding settings
├── main.py                 # MODIFIED: load model in lifespan
└── database.py             # MODIFIED: register pgvector type with asyncpg
```

### Pattern 1: Singleton Model Loading via FastAPI Lifespan

**What:** Load the sentence-transformers model once at app startup, store as module-level singleton, access via dependency injection.
**When to use:** Always — model loading takes 2-5 seconds, must happen once.
**Example:**
```python
# embeddings/client.py
from sentence_transformers import SentenceTransformer

class EmbeddingClient:
    """Singleton for the sentence-transformers model."""
    _model: SentenceTransformer | None = None

    @classmethod
    def load(cls, model_name: str = "all-MiniLM-L6-v2") -> None:
        cls._model = SentenceTransformer(model_name)

    @classmethod
    def get_model(cls) -> SentenceTransformer | None:
        return cls._model

    @classmethod
    def is_loaded(cls) -> bool:
        return cls._model is not None

    @classmethod
    def encode(cls, text: str) -> list[float]:
        if cls._model is None:
            raise RuntimeError("Embedding model not loaded")
        return cls._model.encode(text).tolist()
```

```python
# main.py lifespan addition (same pattern as Neo4j connect)
from context_lake.embeddings.client import EmbeddingClient

# In lifespan, after Neo4j connect:
try:
    EmbeddingClient.load(settings.embedding_model)
    logger.info("Embedding model loaded: %s", settings.embedding_model)
except Exception:
    logger.warning("Embedding model unavailable -- semantic search disabled", exc_info=True)
```

### Pattern 2: Separate Embeddings Table with Foreign Key

**What:** Store embeddings in a dedicated `entity_embeddings` table rather than adding a vector column to the entities table.
**When to use:** Keeps entity model clean, allows independent migration, avoids loading vectors for non-search queries.
**Example:**
```python
# embeddings/models.py
from pgvector.sqlalchemy import Vector
from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column
from context_lake.database import Base

class EntityEmbedding(Base):
    __tablename__ = "entity_embeddings"

    id: Mapped[uuid.UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    entity_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("entities.id", ondelete="CASCADE"),
        nullable=False,
    )
    content: Mapped[str] = mapped_column(String(1000), nullable=False)  # The embedded text
    embedding: Mapped[list] = mapped_column(Vector(384), nullable=False)

    __table_args__ = (
        UniqueConstraint("entity_id", name="uq_entity_embedding"),
    )
```

### Pattern 3: Service-Layer Hook for Embedding Generation

**What:** Same pattern as Neo4j graph sync — call embedding service after entity create/update in EntityService.
**When to use:** Every entity create/update/upsert.
**Example:**
```python
# In EntityService.create(), after graph_sync:
if self.embedding_service:
    await self.embedding_service.upsert_embedding(entity)

# In EntityService.update(), after graph_sync:
if self.embedding_service:
    await self.embedding_service.upsert_embedding(updated_entity)
```

### Pattern 4: pgvector Type Registration with asyncpg

**What:** Register the vector type with asyncpg connections so SQLAlchemy can serialize/deserialize vectors.
**When to use:** Once at engine creation time via event listener.
**Example:**
```python
# database.py addition
from pgvector.asyncpg import register_vector
from sqlalchemy import event

@event.listens_for(engine.sync_engine, "connect")
def _register_vector(dbapi_connection, connection_record):
    dbapi_connection.run_async(register_vector)
```

### Pattern 5: Cosine Similarity Search Query

**What:** Query embeddings table using pgvector cosine distance operator, join with entities, return ranked results.
**When to use:** In SemanticSearchService.
**Example:**
```python
# Embed the query text, then search
query_embedding = EmbeddingClient.encode(query_text)

stmt = (
    select(EntityModel, EntityEmbedding.embedding.cosine_distance(query_embedding).label("distance"))
    .join(EntityEmbedding, EntityModel.id == EntityEmbedding.entity_id)
    .order_by("distance")
    .limit(limit)
)

# Convert distance to similarity score: similarity = 1 - distance
```

### Anti-Patterns to Avoid
- **Loading model per request:** Model loading takes seconds. Load once in lifespan, reuse via singleton.
- **Embedding in background task:** D-04 specifies synchronous embedding generation. ~5ms is negligible, and async Celery adds complexity without benefit at this scale.
- **Storing embeddings on the entities table:** Mixes concerns, forces vector loading on every entity query, complicates the existing SQLite test setup.
- **Using pgvector without HNSW index:** Sequential scan is O(n). With HNSW, approximate search is O(log n). Essential even for moderate entity counts.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Text embedding | Custom word2vec/TF-IDF | sentence-transformers | Pre-trained models capture semantic meaning far better than bag-of-words approaches |
| Vector storage | JSONB array + application-side distance | pgvector | PostgreSQL-native indexing (HNSW/IVFFlat), hardware-optimized distance calculations, proper query planning |
| Similarity search | Application-side cosine computation | pgvector `<=>` operator | Runs in PostgreSQL, uses HNSW index, handles pagination natively |
| Model download/cache | Manual file management | sentence-transformers auto-download | Caches to `~/.cache/huggingface/hub/`, handles versioning |

**Key insight:** pgvector turns PostgreSQL into a vector database without additional infrastructure. sentence-transformers handles all model complexity. The integration code is thin — mostly wiring.

## Common Pitfalls

### Pitfall 1: pgvector Extension Not Installed in Docker Image
**What goes wrong:** `CREATE EXTENSION vector` fails because the standard `postgres:16-alpine` image doesn't include pgvector.
**Why it happens:** pgvector is a C extension that must be compiled into PostgreSQL.
**How to avoid:** Use the official `pgvector/pgvector:0.8.0-pg16` Docker image instead of `postgres:16-alpine`.
**Warning signs:** Alembic migration fails with "could not open extension control file".

### Pitfall 2: asyncpg Vector Type Not Registered
**What goes wrong:** Inserting/querying vector columns fails with serialization errors.
**Why it happens:** asyncpg doesn't know how to serialize Python lists to PostgreSQL vector type without explicit registration.
**How to avoid:** Register via `@event.listens_for(engine.sync_engine, "connect")` with `dbapi_connection.run_async(register_vector)`.
**Warning signs:** `asyncpg.exceptions.DataError` or type encoding errors on vector insert.

### Pitfall 3: SQLite Tests Break with Vector Column
**What goes wrong:** Existing tests use SQLite which doesn't support the VECTOR type from pgvector.
**Why it happens:** SQLAlchemy tries to create the entity_embeddings table with a VECTOR column type SQLite doesn't understand.
**How to avoid:** Use a separate embeddings table (not a column on entities), and conditionally skip embedding model creation in SQLite tests. Add a SQLite compiler override for Vector type (similar to existing JSONB/UUID overrides in conftest.py). For semantic search tests specifically, either mock the embedding service or use testcontainers with real PostgreSQL.
**Warning signs:** Test collection errors, `sqlalchemy.exc.CompileError` on table creation.

### Pitfall 4: First Request Slow Due to Model Download
**What goes wrong:** First app startup downloads the model (~90MB) from HuggingFace, taking 30+ seconds.
**Why it happens:** sentence-transformers auto-downloads models on first use to `~/.cache/huggingface/hub/`.
**How to avoid:** Pre-download the model in the Docker build step: `RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('all-MiniLM-L6-v2')"`. For local dev, first run will download and cache.
**Warning signs:** First startup hangs at model loading.

### Pitfall 5: HNSW Index on Empty Table
**What goes wrong:** Creating an HNSW index on an empty table works but is suboptimal — index parameters (like ef_construction) have no data to optimize against.
**Why it happens:** Unlike IVFFlat (which requires data for k-means clustering), HNSW works incrementally but still benefits from having data present during initial index creation.
**How to avoid:** Create the HNSW index in the Alembic migration (it works on empty tables). For optimal performance with existing data, run backfill first, then create index. For this project's scale, the difference is negligible.
**Warning signs:** None — this is a minor optimization concern.

### Pitfall 6: Embedding Service Must Be Optional (Like Neo4j)
**What goes wrong:** App fails to start if sentence-transformers is not installed or model can't load.
**Why it happens:** Not all environments (CI, lightweight dev) need embedding support.
**How to avoid:** Follow the Neo4j pattern: try to load in lifespan, set to None on failure, check `is_loaded()` before hook calls. Semantic search endpoint returns 503 if embedding service unavailable.
**Warning signs:** Import errors in CI where torch is not installed.

## Code Examples

### Alembic Migration for pgvector
```python
# alembic/versions/006_add_entity_embeddings.py
from alembic import op
import sqlalchemy as sa
from pgvector.sqlalchemy import Vector

def upgrade():
    # Enable pgvector extension
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    op.create_table(
        "entity_embeddings",
        sa.Column("id", sa.dialects.postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("entity_id", sa.dialects.postgresql.UUID(as_uuid=True),
                  sa.ForeignKey("entities.id", ondelete="CASCADE"), nullable=False),
        sa.Column("content", sa.String(1000), nullable=False),
        sa.Column("embedding", Vector(384), nullable=False),
        sa.UniqueConstraint("entity_id", name="uq_entity_embedding"),
    )

    # HNSW index for cosine similarity
    op.execute("""
        CREATE INDEX ix_entity_embeddings_hnsw
        ON entity_embeddings
        USING hnsw (embedding vector_cosine_ops)
        WITH (m = 16, ef_construction = 64)
    """)

def downgrade():
    op.drop_table("entity_embeddings")
    op.execute("DROP EXTENSION IF EXISTS vector")
```

### Semantic Search Request/Response Schemas
```python
# search/semantic_schemas.py
from pydantic import BaseModel, Field

class SemanticSearchRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=500)
    blueprint_id: str | None = None  # Optional filter by entity type
    limit: int = Field(10, ge=1, le=100)
    min_score: float = Field(0.0, ge=0.0, le=1.0)  # Minimum similarity threshold

class SemanticSearchResult(BaseModel):
    entity: EntityResponse  # Reuse existing schema
    score: float  # Cosine similarity (0-1, higher = more similar)

class SemanticSearchResponse(BaseModel):
    items: list[SemanticSearchResult]
    query: str
```

### Settings Extension
```python
# config.py additions
embedding_model: str = "all-MiniLM-L6-v2"
embedding_dim: int = 384
embedding_enabled: bool = True
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Elasticsearch for semantic search | pgvector in PostgreSQL | 2023-2024 | No additional infrastructure needed; PostgreSQL handles both structured and vector search |
| IVFFlat indexes | HNSW indexes (default) | pgvector 0.5.0 (2023) | HNSW handles incremental inserts without rebuild, better recall |
| OpenAI API for embeddings | Local sentence-transformers | Ongoing | No API costs, no latency, no data leaving the network |
| Word2vec/GloVe | Transformer-based embeddings | 2019+ | Far better semantic understanding, especially for short texts |

## Open Questions

1. **Torch CPU vs GPU**
   - What we know: MiniLM-L6-v2 runs fine on CPU (~5ms per embedding). GPU would only matter for batch re-embedding thousands of entities.
   - What's unclear: Whether to install torch CPU-only variant to save disk space (~2GB difference).
   - Recommendation: Install CPU-only torch via `pip install torch --index-url https://download.pytorch.org/whl/cpu` to save ~2GB. Or just let sentence-transformers pull the default (includes CUDA support but uses CPU if no GPU).

2. **Backfill Strategy for Existing Entities**
   - What we know: Entities created before Phase 7 won't have embeddings. A management command or endpoint to generate embeddings for all existing entities is needed.
   - What's unclear: Whether to expose this as an API endpoint (like rebuild_graph) or a CLI command.
   - Recommendation: Add a `POST /api/v1/embeddings/rebuild` endpoint (same pattern as graph rebuild). This is listed as "nice-to-have" in Claude's Discretion.

3. **Similarity Score Threshold**
   - What we know: Cosine similarity ranges 0-1 for normalized vectors. Below ~0.3 results are usually noise.
   - What's unclear: Optimal threshold for entity catalog data.
   - Recommendation: Default `min_score=0.0` (return all), let the client filter. Expose as optional parameter. Tune after seeing real data.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Docker | pgvector PostgreSQL image | Unknown (not running) | -- | Install pgvector extension manually into existing PostgreSQL |
| PostgreSQL 16 | pgvector extension host | Via Docker Compose | 16 | pgvector supports PG 13+ |
| Python 3.12+ | sentence-transformers | Yes (project requirement) | 3.12+ | -- |
| sentence-transformers | Embedding generation | Not installed | -- | Install via pip (pip install sentence-transformers) |
| pgvector (Python) | SQLAlchemy vector type | Not installed | -- | Install via pip (pip install pgvector) |

**Missing dependencies with no fallback:**
- pgvector PostgreSQL extension must be available in the Docker image (switch from postgres:16-alpine to pgvector/pgvector)

**Missing dependencies with fallback:**
- sentence-transformers and pgvector Python packages: install via pip (add to pyproject.toml)
- Embedding model: auto-downloads on first use (~90MB), cached in ~/.cache/huggingface/

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 9.x + pytest-asyncio 0.24.x |
| Config file | backend/pyproject.toml [tool.pytest.ini_options] |
| Quick run command | `cd backend && python -m pytest tests/test_search/ -x -q` |
| Full suite command | `cd backend && python -m pytest tests/ -x -q` |

### Phase Requirements to Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| GRPH-05 | Embedding generated on entity create | unit | `pytest tests/test_search/test_semantic.py::test_embedding_created_on_entity_create -x` | No - Wave 0 |
| GRPH-05 | Embedding updated on entity update | unit | `pytest tests/test_search/test_semantic.py::test_embedding_updated_on_entity_update -x` | No - Wave 0 |
| GRPH-06 | Semantic search returns ranked results | integration | `pytest tests/test_search/test_semantic_api.py::test_semantic_search_returns_results -x` | No - Wave 0 |
| GRPH-06 | Semantic search finds conceptual matches | integration | `pytest tests/test_search/test_semantic_api.py::test_semantic_search_conceptual_match -x` | No - Wave 0 |
| GRPH-06 | Semantic search filters by blueprint_id | integration | `pytest tests/test_search/test_semantic_api.py::test_semantic_search_blueprint_filter -x` | No - Wave 0 |
| GRPH-06 | Semantic search requires auth | integration | `pytest tests/test_search/test_semantic_api.py::test_semantic_search_requires_auth -x` | No - Wave 0 |

### Testing Strategy for pgvector
The existing test infrastructure uses SQLite (via aiosqlite) for speed and Docker-free CI. pgvector's VECTOR type is PostgreSQL-specific and cannot run on SQLite. Two approaches:

1. **Unit tests (embedding generation):** Mock the EmbeddingClient and EmbeddingService. Test that hooks are called correctly on entity create/update. These run on SQLite — no vector column needed since we mock the service.

2. **Integration tests (semantic search endpoint):** Two options:
   - **Option A (recommended):** Mock EmbeddingService in the API tests. Verify the endpoint schema, auth, error handling. The actual vector search logic is thin enough to trust pgvector.
   - **Option B (thorough):** Use testcontainers with real PostgreSQL + pgvector for semantic search integration tests. More confidence but slower and requires Docker.

Add a SQLite compiler override for Vector type in conftest.py (similar to existing JSONB/UUID overrides) so the table can at least be created in SQLite for non-vector tests:

```python
from pgvector.sqlalchemy import Vector

@compiles(Vector, "sqlite")
def compile_vector_sqlite(type_, compiler, **kw):
    return f"VARCHAR({type_.dim})"
```

### Sampling Rate
- **Per task commit:** `cd backend && python -m pytest tests/test_search/ -x -q`
- **Per wave merge:** `cd backend && python -m pytest tests/ -x -q`
- **Phase gate:** Full suite green before /gsd:verify-work

### Wave 0 Gaps
- [ ] `tests/test_search/test_semantic.py` -- unit tests for embedding generation hooks
- [ ] `tests/test_search/test_semantic_api.py` -- integration tests for semantic search endpoint
- [ ] conftest.py update -- SQLite Vector type compiler override
- [ ] conftest.py update -- mock EmbeddingClient fixture

## Sources

### Primary (HIGH confidence)
- [pgvector/pgvector-python GitHub](https://github.com/pgvector/pgvector-python) -- SQLAlchemy integration, asyncpg registration, HNSW index creation, cosine distance API
- [pgvector/pgvector GitHub](https://github.com/pgvector/pgvector) -- Extension capabilities, index types, operator reference
- [sentence-transformers PyPI](https://pypi.org/project/sentence-transformers/) -- Version 5.2.0, installation, Python 3.10+ requirement
- [pgvector PyPI](https://pypi.org/project/pgvector/) -- Version 0.4.2 (Dec 2025)
- [HuggingFace all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) -- Model details: 384-dim, 22.7M params, ~5ms encode
- [pgvector/pgvector Docker Hub](https://hub.docker.com/r/pgvector/pgvector) -- Pre-built images with pgvector extension

### Secondary (MEDIUM confidence)
- [AWS pgvector HNSW vs IVFFlat](https://aws.amazon.com/blogs/database/optimize-generative-ai-applications-with-pgvector-indexing-a-deep-dive-into-ivfflat-and-hnsw-techniques/) -- Index comparison, HNSW recommended for incremental writes
- [FastAPI Lifespan Events docs](https://fastapi.tiangolo.com/advanced/events/) -- Singleton model loading pattern
- [DeepWiki pgvector SQLAlchemy](https://deepwiki.com/pgvector/pgvector-python/3.1-sqlalchemy-integration) -- SQLAlchemy type mapping details

### Tertiary (LOW confidence)
- None

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH -- pgvector and sentence-transformers are the established tools for this exact use case, versions verified on PyPI
- Architecture: HIGH -- follows existing project patterns (Neo4j singleton, service-layer hooks, separate module), pgvector SQLAlchemy integration is well-documented
- Pitfalls: HIGH -- based on official documentation and known asyncpg/pgvector integration requirements

**Research date:** 2026-03-31
**Valid until:** 2026-04-30 (stable ecosystem, low churn)
