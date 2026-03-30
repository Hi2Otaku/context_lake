"""Rate-limited async HTTP client with exponential backoff on 429 responses.

Wraps httpx.AsyncClient to handle rate limiting transparently for connectors.
"""

from __future__ import annotations

import asyncio
import random

import httpx


class RateLimitedClient:
    """Async HTTP client that retries on 429 Too Many Requests with exponential backoff and jitter.

    Args:
        base_url: Base URL for all requests.
        headers: Default headers to include on every request.
        max_retries: Maximum number of retry attempts on 429.
        timeout: Request timeout in seconds.
    """

    def __init__(
        self,
        base_url: str,
        headers: dict | None = None,
        max_retries: int = 3,
        timeout: float = 30.0,
    ) -> None:
        self._client = httpx.AsyncClient(
            base_url=base_url,
            headers=headers or {},
            timeout=timeout,
        )
        self._max_retries = max_retries

    async def get(self, path: str, **kwargs) -> httpx.Response:
        """Send a GET request with automatic retry on 429.

        Uses exponential backoff with jitter: wait = retry_after * 2^attempt + random(0,1).

        Args:
            path: URL path relative to base_url.
            **kwargs: Additional arguments passed to httpx.AsyncClient.get().

        Returns:
            The successful httpx.Response.

        Raises:
            httpx.HTTPStatusError: If rate limited after all retries, or on other HTTP errors.
        """
        response: httpx.Response | None = None
        for attempt in range(self._max_retries + 1):
            response = await self._client.get(path, **kwargs)
            if response.status_code == 429:
                if attempt == self._max_retries:
                    break
                retry_after = int(response.headers.get("Retry-After", "1"))
                jitter = random.uniform(0, 1)
                wait = retry_after * (2**attempt) + jitter
                await asyncio.sleep(wait)
                continue
            response.raise_for_status()
            return response
        # Exhausted retries on 429
        assert response is not None
        raise httpx.HTTPStatusError(
            "Rate limited after max retries",
            request=response.request,
            response=response,
        )

    async def post(self, path: str, **kwargs) -> httpx.Response:
        """Send a POST request with automatic retry on 429.

        Same retry logic as get().
        """
        response: httpx.Response | None = None
        for attempt in range(self._max_retries + 1):
            response = await self._client.post(path, **kwargs)
            if response.status_code == 429:
                if attempt == self._max_retries:
                    break
                retry_after = int(response.headers.get("Retry-After", "1"))
                jitter = random.uniform(0, 1)
                wait = retry_after * (2**attempt) + jitter
                await asyncio.sleep(wait)
                continue
            response.raise_for_status()
            return response
        assert response is not None
        raise httpx.HTTPStatusError(
            "Rate limited after max retries",
            request=response.request,
            response=response,
        )

    async def close(self) -> None:
        """Close the underlying httpx client."""
        await self._client.aclose()

    async def __aenter__(self) -> RateLimitedClient:
        return self

    async def __aexit__(self, *args) -> None:
        await self.close()
