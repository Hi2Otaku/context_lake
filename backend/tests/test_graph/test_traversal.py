"""Tests for multi-hop traversal query construction and filtering."""

from __future__ import annotations

import pytest

from context_lake.graph import queries


class _FakeRecord:
    """Simulate a Neo4j record with .data() method."""

    def __init__(self, data: dict):
        self._data = data

    def data(self) -> dict:
        return self._data


class _FakeResult:
    """Simulate an async Neo4j result that is async-iterable."""

    def __init__(self, records: list[dict]):
        self._records = [_FakeRecord(r) for r in records]

    def __aiter__(self):
        return _FakeResultIter(self._records)


class _FakeResultIter:
    def __init__(self, records):
        self._records = iter(records)

    async def __anext__(self):
        try:
            return next(self._records)
        except StopIteration:
            raise StopAsyncIteration


@pytest.fixture
def captured_tx():
    """A fake tx that captures the query and params passed to tx.run()."""
    calls = []
    sample_records = [
        {"pg_id": "uuid-1", "title": "Svc A", "blueprint_id": "service",
         "identifier": "svc-a", "depth": 1},
        {"pg_id": "uuid-2", "title": "Svc B", "blueprint_id": "service",
         "identifier": "svc-b", "depth": 2},
    ]

    class FakeTx:
        async def run(self, query, **kwargs):
            calls.append({"query": query, "params": kwargs})
            return _FakeResult(sample_records)

    return FakeTx(), calls, sample_records


@pytest.mark.asyncio
async def test_traverse_builds_correct_cypher_no_filters(captured_tx):
    tx, calls, _ = captured_tx
    await queries.traverse(tx, "entity-uuid", depth=3)
    assert len(calls) == 1
    q = calls[0]["query"]
    assert "*1..3" in q
    assert ":Entity" in q
    assert calls[0]["params"]["pg_id"] == "entity-uuid"


@pytest.mark.asyncio
async def test_traverse_with_blueprint_filter(captured_tx):
    tx, calls, _ = captured_tx
    await queries.traverse(tx, "entity-uuid", depth=2, blueprint_filter="git-repository")
    q = calls[0]["query"]
    assert ":`git-repository`" in q
    # Should NOT have bare :Entity when blueprint filter is set
    assert "(target:`git-repository`)" in q


@pytest.mark.asyncio
async def test_traverse_with_relation_filter(captured_tx):
    tx, calls, _ = captured_tx
    await queries.traverse(tx, "entity-uuid", depth=2, relation_filter="deployed_in")
    q = calls[0]["query"]
    assert ":`deployed_in`" in q


@pytest.mark.asyncio
async def test_traverse_with_both_filters(captured_tx):
    tx, calls, _ = captured_tx
    await queries.traverse(
        tx, "entity-uuid", depth=2,
        blueprint_filter="k8s-deployment", relation_filter="runs_on",
    )
    q = calls[0]["query"]
    assert ":`k8s-deployment`" in q
    assert ":`runs_on`" in q


@pytest.mark.asyncio
async def test_traverse_depth_clamped(captured_tx):
    tx, calls, _ = captured_tx
    for depth in [1, 3, 5]:
        calls.clear()
        await queries.traverse(tx, "entity-uuid", depth=depth)
        q = calls[0]["query"]
        assert f"*1..{depth}" in q


@pytest.mark.asyncio
async def test_traverse_returns_list_of_dicts(captured_tx):
    tx, _, sample_records = captured_tx
    result = await queries.traverse(tx, "entity-uuid", depth=3)
    assert isinstance(result, list)
    assert len(result) == 2
    assert result[0]["pg_id"] == "uuid-1"
    assert result[1]["depth"] == 2
