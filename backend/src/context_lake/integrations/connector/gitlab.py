"""GitLab connector syncing repos, teams, languages, CI pipelines, and groups.

Extends BaseConnector. Uses PAT authentication (D-09).
Produces multi-kind records tagged with __source_kind for dispatch.
"""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime
from typing import Any

from context_lake.config import settings
from context_lake.integrations.connector.base import BaseConnector
from context_lake.integrations.connector.http_client import RateLimitedClient
from context_lake.integrations.connector.pagination import paginate_gitlab
from context_lake.integrations.encryption import CredentialEncryptor

logger = logging.getLogger(__name__)


class GitLabConnector(BaseConnector):
    """Connector that syncs repositories, teams, languages, CI pipelines, and groups from GitLab.

    Supports configurable scope (group, user, or specific repos) via
    ``config.sync_state["scope"]``.  All fetched records are tagged with
    ``__source_kind`` for multi-blueprint dispatch.
    """

    def __init__(self, config: Any, http_client: Any = None) -> None:
        super().__init__(config, http_client)
        self._authenticated_user: dict | None = None
        # Scope determines which projects / groups to sync
        sync_state = getattr(config, "sync_state", None) or {}
        self._scope: dict = sync_state.get("scope", {})

    # ------------------------------------------------------------------
    # Authentication
    # ------------------------------------------------------------------

    async def authenticate(self) -> None:
        """Authenticate with GitLab using a Personal Access Token.

        Decrypts stored credentials, creates a ``RateLimitedClient`` pointing
        at the GitLab API, and validates the token via ``GET /user``.
        """
        encryptor = CredentialEncryptor(settings.fernet_key)
        creds = encryptor.decrypt(self.config.credentials_encrypted)
        token = creds["token"]
        base_url = creds.get("base_url", "https://gitlab.com")

        self.http = RateLimitedClient(
            base_url=f"{base_url}/api/v4",
            headers={"PRIVATE-TOKEN": token},
        )

        # Validate token -- raises on 401/403
        response = await self.http.get("/user")
        self._authenticated_user = response.json()

    # ------------------------------------------------------------------
    # Fetching
    # ------------------------------------------------------------------

    async def fetch_all(self) -> list[dict[str, Any]]:
        """Fetch all resources (repos, teams, languages, pipelines, groups).

        Returns a list of raw dicts, each tagged with ``__source_kind``.
        """
        records: list[dict[str, Any]] = []

        # Group / org info
        records.extend(await self._fetch_group_or_org())

        # Projects
        projects = await self._fetch_projects()
        records.extend(projects)

        # Per-project sub-resources
        seen_languages: set[str] = set()
        for project in projects:
            project_id = project["id"]
            project_path = project.get("path_with_namespace", str(project_id))

            # Languages
            langs = await self._fetch_project_languages(project_id)
            for lang_record in langs:
                lang_name = lang_record["name"]
                if lang_name not in seen_languages:
                    seen_languages.add(lang_name)
                    records.append(lang_record)

            # Pipelines
            pipelines = await self._fetch_project_pipelines(project_id, project_path)
            records.extend(pipelines)

            # Repository extension data (merge settings, container registry, etc.)
            ext_record = dict(project)
            ext_record["__source_kind"] = "repository_ext"
            records.append(ext_record)

            # Rate-limit courtesy delay between per-project API calls
            await asyncio.sleep(0.1)

        # Group members -> teams
        records.extend(await self._fetch_members())

        return records

    async def fetch_changes(self, since: datetime) -> list[dict[str, Any]]:
        """Fetch only projects updated since *since*, plus their sub-resources.

        Uses GitLab's ``updated_after`` query parameter for incremental sync.
        """
        records: list[dict[str, Any]] = []

        records.extend(await self._fetch_group_or_org())

        projects = await self._fetch_projects(updated_after=since)
        records.extend(projects)

        seen_languages: set[str] = set()
        for project in projects:
            project_id = project["id"]
            project_path = project.get("path_with_namespace", str(project_id))

            langs = await self._fetch_project_languages(project_id)
            for lang_record in langs:
                lang_name = lang_record["name"]
                if lang_name not in seen_languages:
                    seen_languages.add(lang_name)
                    records.append(lang_record)

            pipelines = await self._fetch_project_pipelines(project_id, project_path)
            records.extend(pipelines)

            ext_record = dict(project)
            ext_record["__source_kind"] = "repository_ext"
            records.append(ext_record)

            await asyncio.sleep(0.1)

        records.extend(await self._fetch_members())

        return records

    # ------------------------------------------------------------------
    # Kind identifier
    # ------------------------------------------------------------------

    def get_kind(self) -> str:
        """Return ``'gitlab'`` as the connector kind."""
        return "gitlab"

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    async def _fetch_projects(
        self, updated_after: datetime | None = None
    ) -> list[dict[str, Any]]:
        """Fetch projects according to configured scope, tagged as ``repository``."""
        params: dict[str, Any] = {}
        if updated_after is not None:
            params["updated_after"] = updated_after.isoformat()

        scope_type = self._scope.get("type")
        scope_value = self._scope.get("value")

        if scope_type == "group" and scope_value:
            path = f"/groups/{scope_value}/projects"
        elif scope_type == "user" and scope_value:
            path = f"/users/{scope_value}/projects"
        elif scope_type == "repos" and scope_value:
            # Fetch specific project IDs individually
            projects: list[dict[str, Any]] = []
            for pid in scope_value:
                try:
                    resp = await self.http.get(f"/projects/{pid}", params=params)
                    project = resp.json()
                    project["__source_kind"] = "repository"
                    projects.append(project)
                except Exception as exc:
                    self.record_error({"project_id": pid}, f"Failed to fetch project: {exc}")
            return projects
        else:
            # Default: authenticated user's projects
            path = "/projects"
            params["membership"] = "true"

        try:
            raw_projects = await paginate_gitlab(self.http, path, params=params)
        except Exception as exc:
            self.record_error({"path": path}, f"Failed to fetch projects: {exc}")
            return []

        for p in raw_projects:
            p["__source_kind"] = "repository"
        return raw_projects

    async def _fetch_group_or_org(self) -> list[dict[str, Any]]:
        """Fetch group info if scope is ``group``, tagged as ``organization``."""
        if self._scope.get("type") != "group":
            return []

        group_id = self._scope.get("value")
        if not group_id:
            return []

        try:
            resp = await self.http.get(f"/groups/{group_id}")
            group = resp.json()
            group["__source_kind"] = "organization"
            return [group]
        except Exception as exc:
            self.record_error({"group_id": group_id}, f"Failed to fetch group: {exc}")
            return []

    async def _fetch_members(self) -> list[dict[str, Any]]:
        """Fetch group members, tagged as ``team``."""
        if self._scope.get("type") != "group":
            return []

        group_id = self._scope.get("value")
        if not group_id:
            return []

        try:
            raw_members = await paginate_gitlab(
                self.http, f"/groups/{group_id}/members"
            )
            for m in raw_members:
                m["__source_kind"] = "team"
            return raw_members
        except Exception as exc:
            self.record_error(
                {"group_id": group_id}, f"Failed to fetch members: {exc}"
            )
            return []

    async def _fetch_project_languages(self, project_id: int) -> list[dict[str, Any]]:
        """Fetch language breakdown for a project.

        Returns one record per language with ``__source_kind: "language"``.
        """
        try:
            resp = await self.http.get(f"/projects/{project_id}/languages")
            lang_data: dict[str, float] = resp.json()
            return [
                {"__source_kind": "language", "name": name, "percentage": pct}
                for name, pct in lang_data.items()
            ]
        except Exception as exc:
            self.record_error(
                {"project_id": project_id},
                f"Failed to fetch languages: {exc}",
            )
            return []

    async def _fetch_project_pipelines(
        self, project_id: int, project_path: str
    ) -> list[dict[str, Any]]:
        """Fetch recent pipelines for a project, tagged as ``pipeline``.

        Fetches the last 5 pipeline runs and attaches them as
        ``__recent_runs`` and ``__project_path`` for the JQ mapping.
        """
        try:
            resp = await self.http.get(
                f"/projects/{project_id}/pipelines",
                params={"per_page": 5},
            )
            runs: list[dict] = resp.json()
            if not runs:
                return []

            # Build a single pipeline record from the most recent run
            latest = dict(runs[0])
            latest["__source_kind"] = "pipeline"
            latest["__project_path"] = project_path
            latest["__recent_runs"] = runs
            return [latest]
        except Exception as exc:
            self.record_error(
                {"project_id": project_id},
                f"Failed to fetch pipelines: {exc}",
            )
            return []
