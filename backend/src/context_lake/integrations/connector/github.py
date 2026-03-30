"""GitHub connector syncing repos, teams, languages, CI workflows, and orgs.

Extends BaseConnector. Uses PAT authentication (D-09).
Produces multi-kind records tagged with __source_kind for dispatch.
Handles GitHub-specific: Link header pagination, X-GitHub-Api-Version header,
secondary rate limits (403 with Retry-After), workflows vs runs distinction.
"""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime
from typing import Any

import httpx

from context_lake.config import settings
from context_lake.integrations.connector.base import BaseConnector
from context_lake.integrations.connector.http_client import RateLimitedClient
from context_lake.integrations.connector.pagination import paginate_github
from context_lake.integrations.encryption import CredentialEncryptor

logger = logging.getLogger(__name__)

# Delay between per-repo API calls to avoid GitHub secondary rate limits (Pitfall 2)
_SECONDARY_RATE_LIMIT_DELAY = 0.15


class GitHubConnector(BaseConnector):
    """GitHub integration connector.

    Syncs repositories, teams, languages, CI workflows+runs, and organizations
    from the GitHub REST API. Supports org, user, and specific-repos scopes.

    Records are tagged with ``__source_kind`` for multi-blueprint dispatch:
    repository, team, language, pipeline, organization, repository_ext.
    """

    def __init__(self, config: Any, http_client: Any = None) -> None:
        super().__init__(config, http_client)
        self._authenticated_user: dict | None = None
        self._seen_languages: set[str] = set()

    # ------------------------------------------------------------------
    # Authentication
    # ------------------------------------------------------------------

    async def authenticate(self) -> None:
        """Authenticate with GitHub using a Personal Access Token.

        Decrypts stored credentials, creates an HTTP client with Bearer auth
        and the recommended API version header, then validates via GET /user.
        """
        encryptor = CredentialEncryptor(settings.fernet_key)
        creds = encryptor.decrypt(self.config.credentials_encrypted)

        token = creds["token"]
        base_url = creds.get("base_url", "https://api.github.com")

        self.http = RateLimitedClient(
            base_url=base_url,
            headers={
                "Authorization": f"Bearer {token}",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
            },
        )

        # Validate token
        response = await self.http.get("/user")
        # raise_for_status is called inside RateLimitedClient.get()
        self._authenticated_user = response.json()

    # ------------------------------------------------------------------
    # Fetching
    # ------------------------------------------------------------------

    async def fetch_all(self) -> list[dict[str, Any]]:
        """Fetch all resources from GitHub based on configured scope.

        Returns records tagged with __source_kind for multi-blueprint dispatch.
        Fetches: organizations, repositories, languages, workflows+runs, teams,
        and repository extension data.
        """
        records: list[dict[str, Any]] = []
        self._seen_languages = set()

        scope = (self.config.sync_state or {}).get("scope", {})

        # Fetch org info
        records.extend(await self._fetch_org(scope))

        # Fetch repos based on scope
        repos = await self._fetch_repos(scope)
        records.extend(repos)

        # Per-repo sub-resources
        for repo in repos:
            full_name = repo.get("full_name", "")
            if not full_name:
                continue

            # Repository extension data
            records.append({**repo, "__source_kind": "repository_ext"})

            # Languages
            try:
                lang_records = await self._fetch_repo_languages(full_name)
                records.extend(lang_records)
            except Exception as exc:
                self.record_error(
                    {"full_name": full_name, "resource": "languages"},
                    f"Failed to fetch languages: {exc}",
                )

            await asyncio.sleep(_SECONDARY_RATE_LIMIT_DELAY)

            # Workflows + runs
            try:
                wf_records = await self._fetch_repo_workflows(full_name)
                records.extend(wf_records)
            except Exception as exc:
                self.record_error(
                    {"full_name": full_name, "resource": "workflows"},
                    f"Failed to fetch workflows: {exc}",
                )

            await asyncio.sleep(_SECONDARY_RATE_LIMIT_DELAY)

        # Fetch teams (org scope only)
        records.extend(await self._fetch_teams(scope))

        return records

    async def fetch_changes(self, since: datetime) -> list[dict[str, Any]]:
        """Fetch records changed since the given timestamp.

        GitHub list-repos endpoints do NOT support a ``since`` parameter,
        so we fetch all repos then filter client-side on pushed_at/updated_at.
        Per-repo sub-resources are fetched fully for matching repos.
        """
        records: list[dict[str, Any]] = []
        self._seen_languages = set()

        scope = (self.config.sync_state or {}).get("scope", {})
        since_iso = since.isoformat()

        # Org info always included
        records.extend(await self._fetch_org(scope))

        # Fetch all repos then filter
        all_repos = await self._fetch_repos(scope)
        filtered_repos = [
            r
            for r in all_repos
            if r.get("pushed_at", r.get("updated_at", "")) >= since_iso
        ]
        records.extend(filtered_repos)

        # Per-repo sub-resources for matching repos
        for repo in filtered_repos:
            full_name = repo.get("full_name", "")
            if not full_name:
                continue

            records.append({**repo, "__source_kind": "repository_ext"})

            try:
                records.extend(await self._fetch_repo_languages(full_name))
            except Exception as exc:
                self.record_error(
                    {"full_name": full_name, "resource": "languages"},
                    f"Failed to fetch languages: {exc}",
                )

            await asyncio.sleep(_SECONDARY_RATE_LIMIT_DELAY)

            try:
                records.extend(await self._fetch_repo_workflows(full_name))
            except Exception as exc:
                self.record_error(
                    {"full_name": full_name, "resource": "workflows"},
                    f"Failed to fetch workflows: {exc}",
                )

            await asyncio.sleep(_SECONDARY_RATE_LIMIT_DELAY)

        # Teams
        records.extend(await self._fetch_teams(scope))

        return records

    def get_kind(self) -> str:
        """Return 'github' as the connector kind identifier."""
        return "github"

    # ------------------------------------------------------------------
    # Secondary rate limit handling
    # ------------------------------------------------------------------

    async def _handle_secondary_rate_limit(self, response: httpx.Response) -> bool:
        """Check for and handle GitHub secondary rate limits.

        Returns True if a secondary rate limit was detected (caller should retry).
        """
        if response.status_code == 403 and "Retry-After" in response.headers:
            wait = int(response.headers["Retry-After"])
            logger.warning("GitHub secondary rate limit hit, waiting %ds", wait)
            await asyncio.sleep(wait)
            return True

        if response.status_code == 403 and "rate limit" in response.text.lower():
            logger.warning("GitHub rate limit hit (no Retry-After), waiting 60s")
            await asyncio.sleep(60)
            return True

        return False

    # ------------------------------------------------------------------
    # Private fetch helpers
    # ------------------------------------------------------------------

    async def _fetch_repos(self, scope: dict) -> list[dict]:
        """Fetch repositories based on scope configuration.

        Tags each record with ``__source_kind: "repository"``.
        """
        scope_type = scope.get("type", "user")
        repos: list[dict] = []

        try:
            if scope_type == "org":
                org = scope["name"]
                repos = await paginate_github(
                    self.http,
                    f"/orgs/{org}/repos",
                    params={"sort": "pushed"},
                )
            elif scope_type == "repos":
                full_names = scope.get("repos", [])
                for fn in full_names:
                    try:
                        resp = await self.http.get(f"/repos/{fn}")
                        repos.append(resp.json())
                    except Exception as exc:
                        self.record_error(
                            {"full_name": fn, "resource": "repo"},
                            f"Failed to fetch repo: {exc}",
                        )
            else:
                # Default: user repos
                repos = await paginate_github(
                    self.http,
                    "/user/repos",
                    params={"sort": "pushed"},
                )
        except Exception as exc:
            self.record_error(
                {"scope": scope, "resource": "repos"},
                f"Failed to fetch repos: {exc}",
            )
            return []

        # Tag all repos
        for repo in repos:
            repo["__source_kind"] = "repository"

        return repos

    async def _fetch_org(self, scope: dict) -> list[dict]:
        """Fetch organization info. Returns empty list if no org scope."""
        if scope.get("type") != "org":
            return []

        org = scope["name"]
        try:
            response = await self.http.get(f"/orgs/{org}")
            data = response.json()
            data["__source_kind"] = "organization"
            return [data]
        except Exception as exc:
            self.record_error(
                {"org": org, "resource": "organization"},
                f"Failed to fetch org info: {exc}",
            )
            return []

    async def _fetch_teams(self, scope: dict) -> list[dict]:
        """Fetch teams for an org. Returns empty list if no org scope.

        Requires ``read:org`` PAT scope.
        """
        if scope.get("type") != "org":
            return []

        org = scope["name"]
        try:
            teams = await paginate_github(self.http, f"/orgs/{org}/teams")
            for team in teams:
                team["__source_kind"] = "team"
            return teams
        except Exception as exc:
            self.record_error(
                {"org": org, "resource": "teams"},
                f"Failed to fetch teams: {exc}",
            )
            return []

    async def _fetch_repo_languages(self, full_name: str) -> list[dict]:
        """Fetch languages for a repo, deduplicating across repos.

        Returns one record per unique language with ``__source_kind: "language"``.
        The language record value is just the language name string for JQ mapping.
        """
        response = await self.http.get(f"/repos/{full_name}/languages")
        lang_data = response.json()  # {lang: bytes}

        records: list[dict] = []
        for lang in lang_data:
            if lang not in self._seen_languages:
                self._seen_languages.add(lang)
                # The language mapping JQ expects a plain string input
                records.append({"__source_kind": "language", "__language_name": lang})
        return records

    async def _fetch_repo_workflows(self, full_name: str) -> list[dict]:
        """Fetch workflow definitions and recent runs for a repo.

        Creates one ``pipeline`` record per workflow, enriched with latest run data.
        Implements the workflows-vs-runs distinction (Pitfall 6).
        """
        response = await self.http.get(f"/repos/{full_name}/actions/workflows")
        wf_data = response.json()
        workflows = wf_data.get("workflows", [])

        records: list[dict] = []
        for wf in workflows:
            wf_id = wf["id"]

            # Fetch last 5 runs for this workflow
            recent_runs: list[dict] = []
            last_run_status = "unknown"
            trigger_type = None
            branch_filter = None
            try:
                runs_resp = await self.http.get(
                    f"/repos/{full_name}/actions/runs",
                    params={"per_page": 5, "workflow_id": wf_id},
                )
                runs_data = runs_resp.json()
                recent_runs = runs_data.get("workflow_runs", [])
                if recent_runs:
                    latest = recent_runs[0]
                    last_run_status = latest.get("conclusion") or latest.get("status", "unknown")
                    trigger_type = latest.get("event")
                    branch_filter = latest.get("head_branch")
            except Exception as exc:
                self.record_error(
                    {"full_name": full_name, "workflow_id": wf_id, "resource": "runs"},
                    f"Failed to fetch workflow runs: {exc}",
                )

            await asyncio.sleep(_SECONDARY_RATE_LIMIT_DELAY)

            # Enrich workflow with run data for JQ mapping
            record = {
                **wf,
                "__source_kind": "pipeline",
                "__repo_full_name": full_name,
                "__last_run_status": last_run_status,
                "__trigger_type": trigger_type,
                "__branch_filter": branch_filter,
                "__recent_runs": [
                    {
                        "id": r.get("id"),
                        "status": r.get("status"),
                        "conclusion": r.get("conclusion"),
                        "created_at": r.get("created_at"),
                        "event": r.get("event"),
                    }
                    for r in recent_runs
                ],
            }
            records.append(record)

        return records
