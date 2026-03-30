"""Abstract base class for integration connectors.

Defines the plugin contract that all connectors must implement:
authenticate -> fetch_all / fetch_changes -> normalize.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any


class BaseConnector(ABC):
    """Base class for all integration connectors.

    Lifecycle: authenticate() -> fetch_all()/fetch_changes() -> normalize()

    Each connector handles:
    - Authentication with external service
    - Full and incremental data fetching
    - Error recording for per-record failures
    """

    def __init__(self, config: Any, http_client: Any = None) -> None:
        self.config = config
        self.http = http_client
        self._errors: list[dict] = []

    @abstractmethod
    async def authenticate(self) -> None:
        """Authenticate with the external service.

        Called before any fetch operation. Should set up tokens, sessions,
        or validate existing credentials.
        """
        ...

    @abstractmethod
    async def fetch_all(self) -> list[dict[str, Any]]:
        """Fetch all records from the external source.

        Returns a list of raw dicts, each representing one entity from the source.
        """
        ...

    @abstractmethod
    async def fetch_changes(self, since: datetime) -> list[dict[str, Any]]:
        """Fetch records changed since the given timestamp.

        Used for incremental sync. Returns only new/modified records.
        """
        ...

    @abstractmethod
    def get_kind(self) -> str:
        """Return the connector kind identifier (e.g., 'gitlab', 'github', 'mock')."""
        ...

    def record_error(self, raw_record: dict, error: str) -> None:
        """Record a per-record processing error.

        Args:
            raw_record: The raw source record that caused the error.
            error: Human-readable error description.
        """
        self._errors.append({"record": raw_record, "error": error})

    @property
    def errors(self) -> list[dict]:
        """Return a copy of all recorded errors."""
        return list(self._errors)
