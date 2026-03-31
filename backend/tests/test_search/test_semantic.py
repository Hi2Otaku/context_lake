"""Tests for semantic search: embedding hooks and search endpoint."""

import uuid
from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest

from context_lake.blueprints.repository import BlueprintRepository
from context_lake.entities.models import EntityModel
from context_lake.entities.repository import EntityRepository
from context_lake.entities.service import EntityService


def _make_entity_model(**overrides) -> EntityModel:
    """Create a mock EntityModel with all required fields."""
    defaults = {
        "id": uuid.uuid4(),
        "blueprint_id": "microservice",
        "identifier": "payment-svc",
        "title": "Payment Service",
        "owner": ["team-platform"],
        "properties": {"language": "python"},
        "created_at": datetime(2026, 1, 1, tzinfo=UTC),
        "updated_at": datetime(2026, 1, 1, tzinfo=UTC),
    }
    defaults.update(overrides)
    entity = MagicMock(spec=EntityModel)
    for k, v in defaults.items():
        setattr(entity, k, v)
    return entity


# ---------- Embedding hook tests (Tests 1-5) ----------


@pytest.mark.asyncio
async def test_create_calls_upsert_embedding():
    """Test 1: EntityService.create() calls embedding_service.upsert_embedding()."""
    entity = _make_entity_model()

    entity_repo = AsyncMock(spec=EntityRepository)
    entity_repo.create = AsyncMock(return_value=entity)
    blueprint_repo = AsyncMock(spec=BlueprintRepository)
    bp_mock = MagicMock()
    bp_mock.schema_ = {}
    blueprint_repo.get_by_identifier = AsyncMock(return_value=bp_mock)
    embedding_service = AsyncMock()

    svc = EntityService(entity_repo, blueprint_repo, graph_sync=None, embedding_service=embedding_service)

    from context_lake.entities.schemas import EntityCreate

    data = EntityCreate(identifier="payment-svc", title="Payment Service", owner=["team-a"], properties={})
    result = await svc.create("microservice", data)

    embedding_service.upsert_embedding.assert_awaited_once_with(result)


@pytest.mark.asyncio
async def test_update_calls_upsert_embedding():
    """Test 2: EntityService.update() calls embedding_service.upsert_embedding()."""
    entity = _make_entity_model()
    updated_entity = _make_entity_model(title="Updated Payment Service")

    entity_repo = AsyncMock(spec=EntityRepository)
    entity_repo.get_by_identifier = AsyncMock(return_value=entity)
    entity_repo.update = AsyncMock(return_value=updated_entity)
    blueprint_repo = AsyncMock(spec=BlueprintRepository)
    bp_mock = MagicMock()
    bp_mock.schema_ = {}
    blueprint_repo.get_by_identifier = AsyncMock(return_value=bp_mock)
    embedding_service = AsyncMock()

    svc = EntityService(entity_repo, blueprint_repo, graph_sync=None, embedding_service=embedding_service)

    from context_lake.entities.schemas import EntityUpdate

    data = EntityUpdate(title="Updated Payment Service")
    result = await svc.update("microservice", "payment-svc", data)

    embedding_service.upsert_embedding.assert_awaited_once_with(result)


@pytest.mark.asyncio
async def test_upsert_calls_upsert_embedding():
    """Test 3: EntityService.upsert() calls embedding_service.upsert_embedding()."""
    entity = _make_entity_model()

    entity_repo = AsyncMock(spec=EntityRepository)
    entity_repo.upsert = AsyncMock(return_value=(entity, True))
    blueprint_repo = AsyncMock(spec=BlueprintRepository)
    bp_mock = MagicMock()
    bp_mock.schema_ = {}
    blueprint_repo.get_by_identifier = AsyncMock(return_value=bp_mock)
    embedding_service = AsyncMock()

    svc = EntityService(entity_repo, blueprint_repo, graph_sync=None, embedding_service=embedding_service)

    from context_lake.entities.schemas import EntityCreate

    data = EntityCreate(identifier="payment-svc", title="Payment Service", owner=["team-a"], properties={})
    result_entity, _ = await svc.upsert("microservice", data)

    embedding_service.upsert_embedding.assert_awaited_once_with(result_entity)


@pytest.mark.asyncio
async def test_delete_calls_delete_embedding():
    """Test 4: EntityService.delete_entity() calls embedding_service.delete_embedding()."""
    entity_id = uuid.uuid4()
    entity = _make_entity_model(id=entity_id)

    entity_repo = AsyncMock(spec=EntityRepository)
    entity_repo.get_by_id = AsyncMock(return_value=entity)
    entity_repo.get_relations_as_target = AsyncMock(return_value=[])
    entity_repo.get_relations_as_source = AsyncMock(return_value=[])
    entity_repo.delete = AsyncMock()
    blueprint_repo = AsyncMock(spec=BlueprintRepository)
    embedding_service = AsyncMock()

    svc = EntityService(entity_repo, blueprint_repo, graph_sync=None, embedding_service=embedding_service)

    await svc.delete_entity(entity_id)

    embedding_service.delete_embedding.assert_awaited_once_with(entity_id)


@pytest.mark.asyncio
async def test_no_embedding_call_when_service_is_none():
    """Test 5: No embedding call when embedding_service is None."""
    entity = _make_entity_model()

    entity_repo = AsyncMock(spec=EntityRepository)
    entity_repo.create = AsyncMock(return_value=entity)
    blueprint_repo = AsyncMock(spec=BlueprintRepository)
    bp_mock = MagicMock()
    bp_mock.schema_ = {}
    blueprint_repo.get_by_identifier = AsyncMock(return_value=bp_mock)

    svc = EntityService(entity_repo, blueprint_repo, graph_sync=None, embedding_service=None)

    from context_lake.entities.schemas import EntityCreate

    data = EntityCreate(identifier="payment-svc", title="Payment Service", owner=["team-a"], properties={})
    # Should not raise -- graceful degradation
    await svc.create("microservice", data)


# ---------- API endpoint error tests (Tests 6-8) ----------


@pytest.mark.asyncio
async def test_semantic_search_requires_auth(client: httpx.AsyncClient):
    """Test 6: POST /api/v1/entities/semantic-search returns 401 without auth."""
    resp = await client.post(
        "/api/v1/entities/semantic-search",
        json={"query": "payment service"},
    )
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_semantic_search_503_when_model_not_loaded(
    authenticated_client: httpx.AsyncClient,
):
    """Test 7: POST /api/v1/entities/semantic-search returns 503 when model not loaded."""
    with patch("context_lake.search.semantic_service.EmbeddingClient") as mock_client:
        mock_client.is_loaded.return_value = False
        resp = await authenticated_client.post(
            "/api/v1/entities/semantic-search",
            json={"query": "payment service"},
        )
    assert resp.status_code == 503


@pytest.mark.asyncio
async def test_semantic_search_422_empty_query(
    authenticated_client: httpx.AsyncClient,
):
    """Test 8: POST /api/v1/entities/semantic-search rejects empty query as 422."""
    resp = await authenticated_client.post(
        "/api/v1/entities/semantic-search",
        json={"query": ""},
    )
    assert resp.status_code == 422


# ---------- API endpoint positive-path tests (Tests 9-11) ----------


@pytest.mark.asyncio
async def test_semantic_search_returns_ranked_results(
    authenticated_client: httpx.AsyncClient,
):
    """Test 9: Semantic search returns ranked entity+score results."""
    entity1 = _make_entity_model(
        id=uuid.uuid4(),
        identifier="payment-svc",
        title="Payment Service",
        blueprint_id="microservice",
    )
    entity2 = _make_entity_model(
        id=uuid.uuid4(),
        identifier="orders-svc",
        title="Orders Service",
        blueprint_id="microservice",
    )

    mock_service = AsyncMock()
    mock_service.search = AsyncMock(return_value=[(entity1, 0.95), (entity2, 0.82)])

    from context_lake.search.semantic_service import get_semantic_search_service

    from context_lake.main import app

    app.dependency_overrides[get_semantic_search_service] = lambda: mock_service

    try:
        resp = await authenticated_client.post(
            "/api/v1/entities/semantic-search",
            json={"query": "payment service"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["items"]) == 2
        assert data["items"][0]["score"] == 0.95
        assert data["items"][1]["score"] == 0.82
        assert data["items"][0]["entity"]["title"] == "Payment Service"
        assert data["items"][1]["entity"]["title"] == "Orders Service"
    finally:
        app.dependency_overrides.pop(get_semantic_search_service, None)


@pytest.mark.asyncio
async def test_semantic_search_passes_blueprint_filter(
    authenticated_client: httpx.AsyncClient,
):
    """Test 10: blueprint_id filter is passed to service search."""
    mock_service = AsyncMock()
    mock_service.search = AsyncMock(return_value=[])

    from context_lake.search.semantic_service import get_semantic_search_service

    from context_lake.main import app

    app.dependency_overrides[get_semantic_search_service] = lambda: mock_service

    try:
        resp = await authenticated_client.post(
            "/api/v1/entities/semantic-search",
            json={"query": "payment", "blueprint_id": "microservice"},
        )
        assert resp.status_code == 200
        mock_service.search.assert_awaited_once()
        call_kwargs = mock_service.search.call_args
        assert call_kwargs.kwargs.get("blueprint_id") == "microservice" or \
            (len(call_kwargs.args) >= 4 and call_kwargs.args[3] == "microservice")
    finally:
        app.dependency_overrides.pop(get_semantic_search_service, None)


@pytest.mark.asyncio
async def test_semantic_search_response_schema(
    authenticated_client: httpx.AsyncClient,
):
    """Test 11: Response matches SemanticSearchResponse schema with query echo."""
    entity = _make_entity_model(
        id=uuid.uuid4(),
        identifier="api-gateway",
        title="API Gateway",
        blueprint_id="microservice",
    )
    mock_service = AsyncMock()
    mock_service.search = AsyncMock(return_value=[(entity, 0.88)])

    from context_lake.search.semantic_service import get_semantic_search_service

    from context_lake.main import app

    app.dependency_overrides[get_semantic_search_service] = lambda: mock_service

    try:
        resp = await authenticated_client.post(
            "/api/v1/entities/semantic-search",
            json={"query": "api gateway"},
        )
        assert resp.status_code == 200
        data = resp.json()

        # Query echo
        assert data["query"] == "api gateway"

        # Items schema
        assert isinstance(data["items"], list)
        item = data["items"][0]
        assert "entity" in item
        assert "score" in item
        assert 0 <= item["score"] <= 1

        # Entity fields
        ent = item["entity"]
        for field in ["id", "blueprint_id", "identifier", "title", "owner", "properties", "created_at", "updated_at"]:
            assert field in ent, f"Missing field: {field}"
    finally:
        app.dependency_overrides.pop(get_semantic_search_service, None)
