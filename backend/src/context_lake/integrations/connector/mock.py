"""Mock connector for testing the integration framework end-to-end.

Generates fake microservice entities without requiring any external service.
"""

from __future__ import annotations

import random
from datetime import datetime
from typing import Any

from context_lake.integrations.connector.base import BaseConnector

# Pre-generate deterministic mock data using a fixed seed for reproducibility
_rng = random.Random(42)
_LANGUAGES = ["python", "go", "java", "typescript", "rust"]
_TIERS = ["tier-1", "tier-2", "tier-3"]

MOCK_DATA: list[dict[str, Any]] = [
    {
        "identifier": f"mock-svc-{i}",
        "title": f"Mock Service {i}",
        "properties": {
            "language": _rng.choice(_LANGUAGES),
            "tier": _rng.choice(_TIERS),
        },
    }
    for i in range(1, 11)
]


class MockConnector(BaseConnector):
    """A connector that produces fake microservice entity data for testing.

    Generates 10 mock entities with identifiers mock-svc-1 through mock-svc-10,
    each having language and tier properties.
    """

    async def authenticate(self) -> None:
        """Mock authentication always succeeds."""
        pass

    async def fetch_all(self) -> list[dict[str, Any]]:
        """Return all 10 mock entities."""
        return list(MOCK_DATA)

    async def fetch_changes(self, since: datetime) -> list[dict[str, Any]]:
        """Return last 3 mock entities as 'changed' records."""
        return list(MOCK_DATA[-3:])

    def get_kind(self) -> str:
        """Return 'mock' as the connector kind."""
        return "mock"
