"""Tests for GitLabConnector with mocked HTTP responses."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest

from context_lake.integrations.connector.base import BaseConnector
from context_lake.integrations.connector.gitlab import GitLabConnector

FIXTURES = Path(__file__).parent / "fixtures"


def _load_fixture(name: str):
    return json.loads((FIXTURES / name).read_text())


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_config(scope: dict | None = None, credentials_encrypted: str = "enc-tok"):
    """Build a fake IntegrationConfig-like object."""
    return SimpleNamespace(
        credentials_encrypted=credentials_encrypted,
        sync_state={"scope": scope} if scope else {},
    )


def _make_response(data, status_code: int = 200, headers: dict | None = None):
    """Build a fake httpx.Response."""
    resp = MagicMock(spec=httpx.Response)
    resp.status_code = status_code
    resp.json.return_value = data
    resp.headers = headers or {}
    return resp


def _make_error_response(status_code: int):
    """Build an httpx.Response that raises on raise_for_status."""
    request = httpx.Request("GET", "http://test/api/v4/user")
    resp = httpx.Response(status_code=status_code, request=request)
    return resp


class _MockHTTP:
    """Mock RateLimitedClient that dispatches based on URL path."""

    def __init__(self, repos=None, group=None, members=None, languages=None, pipelines=None, user=None):
        self.repos = repos or _load_fixture("gitlab_repos.json")
        self.group = group or _load_fixture("gitlab_group.json")
        self.members = members or _load_fixture("gitlab_members.json")
        self.languages = languages or _load_fixture("gitlab_languages.json")
        self.pipelines = pipelines or _load_fixture("gitlab_pipelines.json")
        self.user = user or {"id": 99, "username": "testuser"}
        self._call_log: list[str] = []

    async def get(self, path: str, **kwargs) -> MagicMock:
        self._call_log.append(path)
        if path == "/user":
            return _make_response(self.user)
        if "/projects" in path and "/languages" in path:
            return _make_response(self.languages)
        if "/projects" in path and "/pipelines" in path:
            return _make_response(self.pipelines)
        if "/groups/" in path and "/members" in path:
            return _make_response(self.members, headers={"Link": ""})
        if "/groups/" in path and "/projects" in path:
            return _make_response(self.repos, headers={"Link": ""})
        if "/groups/" in path:
            return _make_response(self.group)
        if "/projects" in path:
            return _make_response(self.repos, headers={"Link": ""})
        return _make_response({})


class _ErrorHTTP(_MockHTTP):
    """Mock HTTP that returns 500 for a specific sub-path."""

    def __init__(self, error_path_contains: str, **kwargs):
        super().__init__(**kwargs)
        self._error_path = error_path_contains

    async def get(self, path: str, **kwargs):
        if self._error_path in path:
            raise httpx.HTTPStatusError(
                "Internal Server Error",
                request=httpx.Request("GET", f"http://test{path}"),
                response=httpx.Response(500, request=httpx.Request("GET", f"http://test{path}")),
            )
        return await super().get(path, **kwargs)


# ---------------------------------------------------------------------------
# Test classes
# ---------------------------------------------------------------------------


class TestAuthenticate:
    """Tests for GitLabConnector.authenticate()."""

    @pytest.mark.asyncio
    async def test_authenticate_success(self):
        """authenticate() sets _authenticated_user on successful /user response."""
        config = _make_config(scope={"type": "group", "value": 50})
        connector = GitLabConnector(config)

        with patch("context_lake.integrations.connector.gitlab.CredentialEncryptor") as MockEnc:
            MockEnc.return_value.decrypt.return_value = {"token": "glpat-abc123"}
            with patch("context_lake.integrations.connector.gitlab.RateLimitedClient") as MockClient:
                mock_http = AsyncMock()
                mock_http.get.return_value = _make_response({"id": 99, "username": "testuser"})
                MockClient.return_value = mock_http
                await connector.authenticate()

        assert connector._authenticated_user == {"id": 99, "username": "testuser"}
        assert connector.http is not None

    @pytest.mark.asyncio
    async def test_authenticate_invalid_token(self):
        """authenticate() raises when /user returns 401."""
        config = _make_config()
        connector = GitLabConnector(config)

        with patch("context_lake.integrations.connector.gitlab.CredentialEncryptor") as MockEnc:
            MockEnc.return_value.decrypt.return_value = {"token": "bad-token"}
            with patch("context_lake.integrations.connector.gitlab.RateLimitedClient") as MockClient:
                mock_http = AsyncMock()
                mock_http.get.side_effect = httpx.HTTPStatusError(
                    "Unauthorized",
                    request=httpx.Request("GET", "http://test/api/v4/user"),
                    response=httpx.Response(401, request=httpx.Request("GET", "http://test/api/v4/user")),
                )
                MockClient.return_value = mock_http
                with pytest.raises(httpx.HTTPStatusError):
                    await connector.authenticate()

    @pytest.mark.asyncio
    async def test_authenticate_sets_private_token_header(self):
        """authenticate() creates RateLimitedClient with PRIVATE-TOKEN header."""
        config = _make_config()
        connector = GitLabConnector(config)

        with patch("context_lake.integrations.connector.gitlab.CredentialEncryptor") as MockEnc:
            MockEnc.return_value.decrypt.return_value = {"token": "glpat-xyz", "base_url": "https://gl.example.com"}
            with patch("context_lake.integrations.connector.gitlab.RateLimitedClient") as MockClient:
                mock_http = AsyncMock()
                mock_http.get.return_value = _make_response({"id": 1, "username": "u"})
                MockClient.return_value = mock_http
                await connector.authenticate()

                MockClient.assert_called_once_with(
                    base_url="https://gl.example.com/api/v4",
                    headers={"PRIVATE-TOKEN": "glpat-xyz"},
                )


class TestFetchRepos:
    """Tests for fetch_all() and fetch_changes()."""

    @pytest.fixture
    def connector(self):
        """GitLabConnector with a group scope and mock HTTP."""
        config = _make_config(scope={"type": "group", "value": 50})
        c = GitLabConnector(config)
        c.http = _MockHTTP()
        return c

    @pytest.mark.asyncio
    async def test_fetch_all_returns_tagged_records(self, connector):
        """fetch_all() returns records with various __source_kind values."""
        records = await connector.fetch_all()
        kinds = {r.get("__source_kind") for r in records}
        assert "repository" in kinds
        assert "language" in kinds
        assert "pipeline" in kinds
        assert "organization" in kinds
        assert "repository_ext" in kinds

    @pytest.mark.asyncio
    async def test_fetch_all_repository_record_shape(self, connector):
        """Repository records carry raw GitLab fields + __source_kind."""
        records = await connector.fetch_all()
        repos = [r for r in records if r.get("__source_kind") == "repository"]
        assert len(repos) == 2
        for r in repos:
            assert "id" in r
            assert "path_with_namespace" in r
            assert "web_url" in r

    @pytest.mark.asyncio
    async def test_fetch_all_deduplicates_languages(self, connector):
        """Languages are deduplicated across projects (both share same languages fixture)."""
        records = await connector.fetch_all()
        langs = [r for r in records if r.get("__source_kind") == "language"]
        lang_names = [l["name"] for l in langs]
        # Both projects return same 3 languages, should be deduplicated
        assert len(lang_names) == 3
        assert set(lang_names) == {"Python", "Shell", "Dockerfile"}

    @pytest.mark.asyncio
    async def test_fetch_changes_uses_updated_after(self):
        """fetch_changes() passes updated_after to project listing."""
        config = _make_config(scope={"type": "group", "value": 50})
        c = GitLabConnector(config)

        call_params: list[dict] = []
        original_http = _MockHTTP()

        async def tracking_get(path, **kwargs):
            call_params.append({"path": path, "kwargs": kwargs})
            return await original_http.get(path, **kwargs)

        mock_http = MagicMock()
        mock_http.get = tracking_get
        c.http = mock_http

        since = datetime(2026, 3, 1, tzinfo=timezone.utc)
        await c.fetch_changes(since)

        # Check that /groups/50/projects was called with updated_after param
        project_calls = [c for c in call_params if "/projects" in c["path"] and "groups" in c["path"]]
        assert len(project_calls) >= 1
        params = project_calls[0]["kwargs"].get("params", {})
        assert "updated_after" in params


class TestAuthFailure:
    """Tests for authentication failure scenarios."""

    @pytest.mark.asyncio
    async def test_auth_failure_401_raises(self):
        """401 from /user raises HTTPStatusError."""
        config = _make_config()
        connector = GitLabConnector(config)

        with patch("context_lake.integrations.connector.gitlab.CredentialEncryptor") as MockEnc:
            MockEnc.return_value.decrypt.return_value = {"token": "bad"}
            with patch("context_lake.integrations.connector.gitlab.RateLimitedClient") as MockClient:
                mock_http = AsyncMock()
                mock_http.get.side_effect = httpx.HTTPStatusError(
                    "Unauthorized",
                    request=httpx.Request("GET", "http://test/user"),
                    response=httpx.Response(401, request=httpx.Request("GET", "http://test/user")),
                )
                MockClient.return_value = mock_http
                with pytest.raises(httpx.HTTPStatusError):
                    await connector.authenticate()

    @pytest.mark.asyncio
    async def test_auth_failure_403_raises(self):
        """403 from /user raises HTTPStatusError."""
        config = _make_config()
        connector = GitLabConnector(config)

        with patch("context_lake.integrations.connector.gitlab.CredentialEncryptor") as MockEnc:
            MockEnc.return_value.decrypt.return_value = {"token": "forbidden"}
            with patch("context_lake.integrations.connector.gitlab.RateLimitedClient") as MockClient:
                mock_http = AsyncMock()
                mock_http.get.side_effect = httpx.HTTPStatusError(
                    "Forbidden",
                    request=httpx.Request("GET", "http://test/user"),
                    response=httpx.Response(403, request=httpx.Request("GET", "http://test/user")),
                )
                MockClient.return_value = mock_http
                with pytest.raises(httpx.HTTPStatusError):
                    await connector.authenticate()


class TestErrorHandling:
    """Tests for per-resource error resilience."""

    @pytest.mark.asyncio
    async def test_project_language_fetch_failure_recorded(self):
        """When language endpoint fails, error is recorded and other records still returned."""
        config = _make_config(scope={"type": "group", "value": 50})
        c = GitLabConnector(config)
        c.http = _ErrorHTTP(error_path_contains="/languages")

        records = await c.fetch_all()
        # Should still have repos, group, pipelines, etc.
        kinds = {r.get("__source_kind") for r in records}
        assert "repository" in kinds
        assert "organization" in kinds
        # Languages failed so none should be present
        assert "language" not in kinds
        # Errors should be recorded (one per project)
        assert len(c.errors) >= 1
        assert "languages" in c.errors[0]["error"].lower()

    @pytest.mark.asyncio
    async def test_pipeline_fetch_failure_recorded(self):
        """When pipeline endpoint fails, error is recorded and other records still returned."""
        config = _make_config(scope={"type": "group", "value": 50})
        c = GitLabConnector(config)
        c.http = _ErrorHTTP(error_path_contains="/pipelines")

        records = await c.fetch_all()
        kinds = {r.get("__source_kind") for r in records}
        assert "repository" in kinds
        assert "language" in kinds
        assert "pipeline" not in kinds
        assert len(c.errors) >= 1
        assert "pipelines" in c.errors[0]["error"].lower()


class TestConnectorBasics:
    """Basic connector contract tests."""

    def test_extends_base_connector(self):
        config = _make_config()
        connector = GitLabConnector(config)
        assert isinstance(connector, BaseConnector)

    def test_get_kind_returns_gitlab(self):
        config = _make_config()
        connector = GitLabConnector(config)
        assert connector.get_kind() == "gitlab"
