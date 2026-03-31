"""Tests for blast radius query construction."""

from __future__ import annotations

import pytest

from context_lake.graph import queries


class _FakeRecord:
    def __init__(self, data: dict):
        self._data = data

    def data(self) -> dict:
        return self._data


class _FakeResult:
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
        {
            "pg_id": "uuid-a",
            "title": "Frontend App",
            "blueprint_id": "web-app",
            "identifier": "frontend-app",
            "depth": 1,
            "path": ["frontend-app", "api-gateway", "target-svc"],
        },
        {
            "pg_id": "uuid-b",
            "title": "Mobile App",
            "blueprint_id": "mobile-app",
            "identifier": "mobile-app",
            "depth": 2,
            "path": ["mobile-app", "frontend-app", "api-gateway", "target-svc"],
        },
    ]

    class FakeTx:
        async def run(self, query, **kwargs):
            calls.append({"query": query, "params": kwargs})
            return _FakeResult(sample_records)

    return FakeTx(), calls, sample_records


@pytest.mark.asyncio
async def test_blast_radius_builds_incoming_traversal(captured_tx):
    tx, calls, _ = captured_tx
    await queries.blast_radius(tx, "entity-uuid", max_depth=3)
    assert len(calls) == 1
    q = calls[0]["query"]
    # Direction: affected -> target (incoming to target)
    assert "(affected:Entity)-[*1..3]->(target)" in q
    assert calls[0]["params"]["pg_id"] == "entity-uuid"


@pytest.mark.asyncio
async def test_blast_radius_default_depth_is_5(captured_tx):
    tx, calls, _ = captured_tx
    await queries.blast_radius(tx, "entity-uuid")
    q = calls[0]["query"]
    assert "*1..5" in q


@pytest.mark.asyncio
async def test_blast_radius_returns_flat_list(captured_tx):
    tx, _, sample_records = captured_tx
    result = await queries.blast_radius(tx, "entity-uuid", max_depth=3)
    assert isinstance(result, list)
    assert len(result) == 2
    assert result[0]["pg_id"] == "uuid-a"
    assert result[0]["depth"] == 1
    assert isinstance(result[0]["path"], list)
    assert result[1]["identifier"] == "mobile-app"
