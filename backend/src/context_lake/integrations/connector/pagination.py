"""Reusable pagination helpers for GitHub and GitLab REST APIs."""

from __future__ import annotations

import re
from typing import Any

_LINK_RE = re.compile(r'<([^>]+)>;\s*rel="([^"]+)"')


def parse_link_header(header: str) -> dict[str, str]:
    """Parse Link header into {rel: url} dict. Returns empty dict if header is empty."""
    if not header:
        return {}
    return {rel: url for url, rel in _LINK_RE.findall(header)}


async def paginate_github(
    client: Any,
    path: str,
    params: dict | None = None,
    per_page: int = 100,
) -> list[dict]:
    """Follow GitHub Link header rel='next' pagination.

    Args:
        client: RateLimitedClient instance.
        path: Initial URL path (e.g., "/orgs/{org}/repos").
        params: Initial query parameters (per_page added automatically).
        per_page: Items per page (max 100).

    Returns:
        All collected results across all pages.
    """
    results: list[dict] = []
    request_params = dict(params or {})
    request_params["per_page"] = per_page
    url: str | None = path
    while url:
        response = await client.get(url, params=request_params)
        data = response.json()
        if isinstance(data, list):
            results.extend(data)
        else:
            results.append(data)
        links = parse_link_header(response.headers.get("Link", ""))
        url = links.get("next")
        request_params = {}  # Params are embedded in the next URL
    return results


async def paginate_gitlab(
    client: Any,
    path: str,
    params: dict | None = None,
    per_page: int = 100,
) -> list[dict]:
    """Follow GitLab keyset pagination via Link header.

    Always includes pagination=keyset, order_by=id, sort=asc for efficiency.

    Args:
        client: RateLimitedClient instance.
        path: Initial URL path (e.g., "/groups/{id}/projects").
        params: Additional query parameters.
        per_page: Items per page (max 100).

    Returns:
        All collected results across all pages.
    """
    results: list[dict] = []
    request_params = dict(params or {})
    request_params.update({
        "per_page": per_page,
        "pagination": "keyset",
        "order_by": "id",
        "sort": "asc",
    })
    url: str | None = path
    while url:
        response = await client.get(url, params=request_params)
        data = response.json()
        if isinstance(data, list):
            results.extend(data)
        else:
            results.append(data)
        links = parse_link_header(response.headers.get("Link", ""))
        url = links.get("next")
        request_params = {}
    return results
