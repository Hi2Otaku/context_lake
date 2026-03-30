"""Tests for GitHubConnector with mocked HTTP responses."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest

from context_lake.integrations.connector.base import BaseConnector
from context_lake.integrations.connector.github import GitHubConnector

FIXTURES = Path(__file__).parent / "fixtures"


def _load_fixture(name: str):
    return json.loads((FIXTURES / name).read_text())


def _mock_response(data, status_code=200, headers=None):
    """Create a mock httpx.Response."""
    resp = MagicMock()
    resp.json.return_value = data
    resp.status_code = status_code
    resp.headers = headers or {}
    resp.text = json.dumps(data) if isinstance(data, (dict, list)) else str(data)
    resp.raise_for_status = MagicMock()
    if status_code >= 400:
        resp.raise_for_status.side_effect = httpx.HTTPStatusError(
            f"HTTP {status_code}",
            request=MagicMock(),
            response=resp,
        )
    return resp


def _make_config(scope=None, credentials_encrypted="fake-encrypted"):
    """Create a mock IntegrationConfig."""
    return SimpleNamespace(
        credentials_encrypted=credentials_encrypted,
        sync_state={"scope": scope} if scope else {},
    )


def _make_mock_http(repos=None, org=None, teams=None, languages=None,
                    workflows=None, runs=None, user=None):
    """Build a mock RateLimitedClient that routes by URL path."""
    if repos is None:
        repos = _load_fixture("github_repos.json")
    if org is None:
        org = _load_fixture("github_org.json")
    if teams is None:
        teams = _load_fixture("github_teams.json")
    if languages is None:
        languages = _load_fixture("github_languages.json")
    if workflows is None:
        workflows = _load_fixture("github_workflows.json")
    if runs is None:
        runs = _load_fixture("github_workflow_runs.json")
    if user is None:
        user = {"login": "testuser", "id": 1}

    client = AsyncMock()

    def route_get(path, **kwargs):
        if path == "/user":
            return _mock_response(user)
        if "/actions/runs" in path:
            return _mock_response(runs)
        if "/actions/workflows" in path:
            return _mock_response(workflows)
        if "/languages" in path:
            return _mock_response(languages)
        if path.startswith("/orgs/") and "/teams" in path:
            return _mock_response(teams, headers={"Link": ""})
        if path.startswith("/orgs/") and "/repos" in path:
            return _mock_response(repos, headers={"Link": ""})
        if path.startswith("/orgs/"):
            return _mock_response(org)
        if "/repos" in path or path == "/user/repos":
            return _mock_response(repos, headers={"Link": ""})
        return _mock_response({})

    client.get = AsyncMock(side_effect=route_get)
    return client


class TestAuthenticate:
    """Tests for GitHub PAT authentication."""

    @pytest.mark.asyncio
    async def test_authenticate_success(self):
        """Successful auth sets _authenticated_user and http client."""
        config = _make_config()
        connector = GitHubConnector(config=config)

        mock_creds = {"token": "ghp_testtoken123"}
        with patch("context_lake.integrations.connector.github.CredentialEncryptor") as mock_enc_cls, \
             patch("context_lake.integrations.connector.github.RateLimitedClient") as mock_client_cls:
            mock_enc = MagicMock()
            mock_enc.decrypt.return_value = mock_creds
            mock_enc_cls.return_value = mock_enc

            mock_client = AsyncMock()
            mock_client.get.return_value = _mock_response({"login": "testuser", "id": 1})
            mock_client_cls.return_value = mock_client

            await connector.authenticate()

            assert connector._authenticated_user == {"login": "testuser", "id": 1}
            # Verify headers include Bearer token and API version
            call_kwargs = mock_client_cls.call_args
            headers = call_kwargs.kwargs.get("headers", call_kwargs[1].get("headers", {}))
            assert headers["Authorization"] == "Bearer ghp_testtoken123"
            assert headers["X-GitHub-Api-Version"] == "2022-11-28"
            assert headers["Accept"] == "application/vnd.github+json"

    @pytest.mark.asyncio
    async def test_authenticate_invalid_token(self):
        """Auth with invalid token raises HTTPStatusError."""
        config = _make_config()
        connector = GitHubConnector(config=config)

        with patch("context_lake.integrations.connector.github.CredentialEncryptor") as mock_enc_cls, \
             patch("context_lake.integrations.connector.github.RateLimitedClient") as mock_client_cls:
            mock_enc = MagicMock()
            mock_enc.decrypt.return_value = {"token": "bad-token"}
            mock_enc_cls.return_value = mock_enc

            mock_client = AsyncMock()
            error_resp = _mock_response({"message": "Bad credentials"}, status_code=401)
            mock_client.get.return_value = error_resp
            mock_client.get.side_effect = httpx.HTTPStatusError(
                "401 Unauthorized", request=MagicMock(), response=error_resp
            )
            mock_client_cls.return_value = mock_client

            with pytest.raises(httpx.HTTPStatusError):
                await connector.authenticate()

    @pytest.mark.asyncio
    async def test_authenticate_uses_custom_base_url(self):
        """Auth with custom base_url for GitHub Enterprise."""
        config = _make_config()
        connector = GitHubConnector(config=config)

        custom_url = "https://github.example.com/api/v3"
        mock_creds = {"token": "ghp_test", "base_url": custom_url}

        with patch("context_lake.integrations.connector.github.CredentialEncryptor") as mock_enc_cls, \
             patch("context_lake.integrations.connector.github.RateLimitedClient") as mock_client_cls:
            mock_enc = MagicMock()
            mock_enc.decrypt.return_value = mock_creds
            mock_enc_cls.return_value = mock_enc

            mock_client = AsyncMock()
            mock_client.get.return_value = _mock_response({"login": "ghe-user"})
            mock_client_cls.return_value = mock_client

            await connector.authenticate()

            call_kwargs = mock_client_cls.call_args
            assert call_kwargs.kwargs.get("base_url", call_kwargs[1].get("base_url")) == custom_url


class TestFetchRepos:
    """Tests for fetch_all and fetch_changes."""

    @pytest.mark.asyncio
    async def test_fetch_all_returns_tagged_records(self):
        """fetch_all returns records with __source_kind for all resource types."""
        scope = {"type": "org", "name": "testorg"}
        config = _make_config(scope=scope)
        connector = GitHubConnector(config=config)
        connector.http = _make_mock_http()

        records = await connector.fetch_all()

        kinds = {r.get("__source_kind") for r in records}
        assert "repository" in kinds
        assert "organization" in kinds
        assert "team" in kinds
        assert "language" in kinds
        assert "pipeline" in kinds
        assert "repository_ext" in kinds

    @pytest.mark.asyncio
    async def test_fetch_all_repository_record_shape(self):
        """Repository records contain expected GitHub API fields."""
        scope = {"type": "org", "name": "testorg"}
        config = _make_config(scope=scope)
        connector = GitHubConnector(config=config)
        connector.http = _make_mock_http()

        records = await connector.fetch_all()
        repo_records = [r for r in records if r.get("__source_kind") == "repository"]

        assert len(repo_records) >= 1
        repo = repo_records[0]
        assert "full_name" in repo
        assert "html_url" in repo
        assert "default_branch" in repo
        assert "pushed_at" in repo

    @pytest.mark.asyncio
    async def test_fetch_all_deduplicates_languages(self):
        """Two repos sharing the same language yield one language record."""
        # Both repos return the same languages
        scope = {"type": "org", "name": "testorg"}
        config = _make_config(scope=scope)
        connector = GitHubConnector(config=config)
        connector.http = _make_mock_http()

        records = await connector.fetch_all()
        lang_records = [r for r in records if r.get("__source_kind") == "language"]

        # We have 3 unique languages in the fixture (Python, Shell, Dockerfile)
        # Both repos return the same set, so dedup should give exactly 3
        lang_names = [r["__language_name"] for r in lang_records]
        assert len(lang_names) == len(set(lang_names)), "Language records should be deduplicated"
        assert len(lang_records) == 3

    @pytest.mark.asyncio
    async def test_fetch_changes_filters_by_pushed_at(self):
        """fetch_changes only includes repos with pushed_at >= since."""
        scope = {"type": "org", "name": "testorg"}
        config = _make_config(scope=scope)
        connector = GitHubConnector(config=config)
        connector.http = _make_mock_http()

        # Since date between the two repos' pushed_at dates
        since = datetime(2026, 3, 25, tzinfo=timezone.utc)
        records = await connector.fetch_changes(since)

        repo_records = [r for r in records if r.get("__source_kind") == "repository"]
        # Only backend-api (pushed_at 2026-03-28) should match, not frontend-app (2026-03-20)
        assert len(repo_records) == 1
        assert repo_records[0]["full_name"] == "testorg/backend-api"

    @pytest.mark.asyncio
    async def test_fetch_all_user_scope(self):
        """Default user scope fetches from /user/repos."""
        config = _make_config()  # No scope = user default
        connector = GitHubConnector(config=config)
        connector.http = _make_mock_http()

        records = await connector.fetch_all()
        repo_records = [r for r in records if r.get("__source_kind") == "repository"]
        assert len(repo_records) >= 1


class TestAuthFailure:
    """Tests for authentication failure scenarios."""

    @pytest.mark.asyncio
    async def test_auth_failure_401(self):
        """401 response raises HTTPStatusError."""
        config = _make_config()
        connector = GitHubConnector(config=config)

        with patch("context_lake.integrations.connector.github.CredentialEncryptor") as mock_enc_cls, \
             patch("context_lake.integrations.connector.github.RateLimitedClient") as mock_client_cls:
            mock_enc = MagicMock()
            mock_enc.decrypt.return_value = {"token": "bad"}
            mock_enc_cls.return_value = mock_enc

            mock_client = AsyncMock()
            resp_401 = _mock_response({"message": "Bad credentials"}, status_code=401)
            mock_client.get.side_effect = httpx.HTTPStatusError(
                "401", request=MagicMock(), response=resp_401
            )
            mock_client_cls.return_value = mock_client

            with pytest.raises(httpx.HTTPStatusError):
                await connector.authenticate()

    @pytest.mark.asyncio
    async def test_auth_failure_403(self):
        """403 response raises HTTPStatusError."""
        config = _make_config()
        connector = GitHubConnector(config=config)

        with patch("context_lake.integrations.connector.github.CredentialEncryptor") as mock_enc_cls, \
             patch("context_lake.integrations.connector.github.RateLimitedClient") as mock_client_cls:
            mock_enc = MagicMock()
            mock_enc.decrypt.return_value = {"token": "forbidden"}
            mock_enc_cls.return_value = mock_enc

            mock_client = AsyncMock()
            resp_403 = _mock_response({"message": "Forbidden"}, status_code=403)
            mock_client.get.side_effect = httpx.HTTPStatusError(
                "403", request=MagicMock(), response=resp_403
            )
            mock_client_cls.return_value = mock_client

            with pytest.raises(httpx.HTTPStatusError):
                await connector.authenticate()


class TestErrorHandling:
    """Tests for per-resource error handling."""

    @pytest.mark.asyncio
    async def test_language_fetch_failure_recorded(self):
        """Language endpoint 500 is recorded as error, other records still returned."""
        scope = {"type": "org", "name": "testorg"}
        config = _make_config(scope=scope)
        connector = GitHubConnector(config=config)

        # Build custom mock where languages endpoint raises
        mock_http = _make_mock_http()
        original_get = mock_http.get.side_effect

        call_count = {"lang": 0}

        async def patched_get(path, **kwargs):
            if "/languages" in path:
                call_count["lang"] += 1
                raise httpx.HTTPStatusError(
                    "500", request=MagicMock(),
                    response=_mock_response({"message": "Internal Server Error"}, 500),
                )
            return original_get(path, **kwargs)

        mock_http.get = AsyncMock(side_effect=patched_get)
        connector.http = mock_http

        records = await connector.fetch_all()

        # Language errors should be recorded
        assert len(connector.errors) >= 1
        assert any("languages" in str(e) for e in connector.errors)

        # Other records still returned (repos, org, teams, etc.)
        kinds = {r.get("__source_kind") for r in records}
        assert "repository" in kinds

    @pytest.mark.asyncio
    async def test_workflow_fetch_failure_recorded(self):
        """Workflow endpoint 500 is recorded as error."""
        scope = {"type": "org", "name": "testorg"}
        config = _make_config(scope=scope)
        connector = GitHubConnector(config=config)

        mock_http = _make_mock_http()
        original_get = mock_http.get.side_effect

        async def patched_get(path, **kwargs):
            if "/actions/workflows" in path:
                raise httpx.HTTPStatusError(
                    "500", request=MagicMock(),
                    response=_mock_response({"message": "Server Error"}, 500),
                )
            return original_get(path, **kwargs)

        mock_http.get = AsyncMock(side_effect=patched_get)
        connector.http = mock_http

        records = await connector.fetch_all()

        assert len(connector.errors) >= 1
        assert any("workflows" in str(e) for e in connector.errors)

    @pytest.mark.asyncio
    async def test_secondary_rate_limit_handled(self):
        """403 with Retry-After triggers rate limit handling."""
        connector = GitHubConnector(config=_make_config())

        resp_403 = MagicMock()
        resp_403.status_code = 403
        resp_403.headers = {"Retry-After": "1"}
        resp_403.text = "secondary rate limit"

        with patch("context_lake.integrations.connector.github.asyncio.sleep", new_callable=AsyncMock) as mock_sleep:
            result = await connector._handle_secondary_rate_limit(resp_403)
            assert result is True
            mock_sleep.assert_called_once_with(1)

    @pytest.mark.asyncio
    async def test_secondary_rate_limit_fallback(self):
        """403 with 'rate limit' text but no Retry-After waits 60s."""
        connector = GitHubConnector(config=_make_config())

        resp_403 = MagicMock()
        resp_403.status_code = 403
        resp_403.headers = {}
        resp_403.text = "API rate limit exceeded"

        with patch("context_lake.integrations.connector.github.asyncio.sleep", new_callable=AsyncMock) as mock_sleep:
            result = await connector._handle_secondary_rate_limit(resp_403)
            assert result is True
            mock_sleep.assert_called_once_with(60)

    @pytest.mark.asyncio
    async def test_non_rate_limit_403_not_handled(self):
        """403 without rate limit indicators returns False."""
        connector = GitHubConnector(config=_make_config())

        resp_403 = MagicMock()
        resp_403.status_code = 403
        resp_403.headers = {}
        resp_403.text = "Resource not accessible by integration"

        result = await connector._handle_secondary_rate_limit(resp_403)
        assert result is False


class TestGetKind:
    """Tests for get_kind method."""

    def test_returns_github(self):
        connector = GitHubConnector(config=_make_config())
        assert connector.get_kind() == "github"

    def test_is_instance_of_base_connector(self):
        connector = GitHubConnector(config=_make_config())
        assert isinstance(connector, BaseConnector)
