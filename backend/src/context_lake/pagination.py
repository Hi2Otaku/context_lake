import base64
import json
from datetime import datetime
from typing import Generic, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


def encode_cursor(created_at: datetime, identifier: str) -> str:
    """Encode a cursor from a created_at timestamp and identifier."""
    payload = json.dumps({"c": created_at.isoformat(), "i": identifier})
    return base64.urlsafe_b64encode(payload.encode()).decode()


def decode_cursor(cursor: str) -> tuple[datetime, str]:
    """Decode a cursor string back to (created_at, identifier) tuple."""
    payload = json.loads(base64.urlsafe_b64decode(cursor.encode()).decode())
    return datetime.fromisoformat(payload["c"]), payload["i"]


class PaginatedResponse(BaseModel, Generic[T]):
    """Generic paginated response with cursor-based pagination."""

    items: list[T]
    next_cursor: str | None = None
    has_more: bool = False
