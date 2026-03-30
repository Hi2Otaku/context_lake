"""Tests for pagination helpers (GitHub Link header, GitLab keyset)."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest

from context_lake.integrations.connector.pagination import (
    paginate_github,
    paginate_gitlab,
    parse_link_header,
)


class TestParseLinkHeader:
    """Tests for parse_link_header."""

    def test_empty_string_returns_empty_dict(self):
        assert parse_link_header("") == {}

    def test_single_rel(self):
        header = '<https://api.github.com/repos?page=2>; rel="next"'
        result = parse_link_header(header)
        assert result == {"next": "https://api.github.com/repos?page=2"}

    def test_multiple_rels(self):
        header = (
            '<https://api.github.com/repos?page=2>; rel="next", '
            '<https://api.github.com/repos?page=5>; rel="last"'
        )
        result = parse_link_header(header)
        assert result == {
            "next": "https://api.github.com/repos?page=2",
            "last": "https://api.github.com/repos?page=5",
        }


def _mock_response(data, link_header=""):
    """Create a mock httpx.Response."""
    resp = MagicMock()
    resp.json.return_value = data
    resp.headers = {"Link": link_header} if link_header else {}
    return resp


class TestPaginateGithub:
    """Tests for paginate_github."""

    async def test_single_page_no_link(self):
        client = AsyncMock()
        client.get.return_value = _mock_response([{"id": 1}, {"id": 2}])

        results = await paginate_github(client, "/repos")
        assert len(results) == 2
        assert results[0]["id"] == 1
        client.get.assert_called_once()

    async def test_multi_page(self):
        page1_resp = _mock_response(
            [{"id": 1}],
            '<https://api.github.com/repos?page=2&per_page=1>; rel="next"',
        )
        page2_resp = _mock_response([{"id": 2}])

        client = AsyncMock()
        client.get.side_effect = [page1_resp, page2_resp]

        results = await paginate_github(client, "/repos", per_page=1)
        assert len(results) == 2
        assert results[0]["id"] == 1
        assert results[1]["id"] == 2
        assert client.get.call_count == 2

    async def test_empty_response(self):
        client = AsyncMock()
        client.get.return_value = _mock_response([])

        results = await paginate_github(client, "/repos")
        assert results == []


class TestPaginateGitlab:
    """Tests for paginate_gitlab."""

    async def test_includes_keyset_params(self):
        client = AsyncMock()
        client.get.return_value = _mock_response([{"id": 1}])

        await paginate_gitlab(client, "/projects")

        call_args = client.get.call_args
        params = call_args.kwargs.get("params", call_args[1].get("params", {}))
        assert params["pagination"] == "keyset"
        assert params["order_by"] == "id"
        assert params["sort"] == "asc"

    async def test_single_page(self):
        client = AsyncMock()
        client.get.return_value = _mock_response([{"id": 1}, {"id": 2}])

        results = await paginate_gitlab(client, "/projects")
        assert len(results) == 2
