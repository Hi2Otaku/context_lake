"""Tests verifying GitHub JQ mappings produce valid entity shapes."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from context_lake.integrations.mapping_engine import MappingEngine
from context_lake.integrations.mappings.github_mappings import GITHUB_MAPPINGS

FIXTURES = Path(__file__).parent / "fixtures"


def _load_fixture(name: str):
    return json.loads((FIXTURES / name).read_text())


@pytest.fixture
def engine():
    return MappingEngine()


class TestRepositoryMapping:
    """Tests for the repository JQ mapping."""

    def test_repo_identifier_format(self, engine):
        """Repository identifier follows github-{org}-{repo} pattern."""
        repos = _load_fixture("github_repos.json")
        expr = GITHUB_MAPPINGS["repository"]["jq_expression"]
        result = engine.transform(expr, repos[0])
        assert len(result) == 1
        entity = result[0]
        assert entity["identifier"] == "github-testorg-backend-api"

    def test_repo_url_property(self, engine):
        """Repository URL is preserved."""
        repos = _load_fixture("github_repos.json")
        expr = GITHUB_MAPPINGS["repository"]["jq_expression"]
        entity = engine.transform(expr, repos[0])[0]
        assert entity["properties"]["url"] == "https://github.com/testorg/backend-api"

    def test_repo_platform_github(self, engine):
        """Repository platform is set to github."""
        repos = _load_fixture("github_repos.json")
        expr = GITHUB_MAPPINGS["repository"]["jq_expression"]
        entity = engine.transform(expr, repos[0])[0]
        assert entity["properties"]["platform"] == "github"

    def test_repo_star_count(self, engine):
        """Star count is mapped correctly."""
        repos = _load_fixture("github_repos.json")
        expr = GITHUB_MAPPINGS["repository"]["jq_expression"]
        entity = engine.transform(expr, repos[0])[0]
        assert entity["properties"]["star_count"] == 10

    def test_repo_visibility_private(self, engine):
        """Private repo visibility is mapped correctly."""
        repos = _load_fixture("github_repos.json")
        expr = GITHUB_MAPPINGS["repository"]["jq_expression"]
        entity = engine.transform(expr, repos[0])[0]
        assert entity["properties"]["visibility"] == "private"

    def test_repo_visibility_public(self, engine):
        """Public repo visibility is mapped correctly."""
        repos = _load_fixture("github_repos.json")
        expr = GITHUB_MAPPINGS["repository"]["jq_expression"]
        entity = engine.transform(expr, repos[1])[0]
        assert entity["properties"]["visibility"] == "public"


class TestOrganizationMapping:
    """Tests for the organization JQ mapping."""

    def test_org_identifier(self, engine):
        """Org identifier follows github-org-{login} pattern."""
        org = _load_fixture("github_org.json")
        expr = GITHUB_MAPPINGS["organization"]["jq_expression"]
        entity = engine.transform(expr, org)[0]
        assert entity["identifier"] == "github-org-testorg"

    def test_org_platform(self, engine):
        """Org platform is github."""
        org = _load_fixture("github_org.json")
        expr = GITHUB_MAPPINGS["organization"]["jq_expression"]
        entity = engine.transform(expr, org)[0]
        assert entity["properties"]["platform"] == "github"

    def test_org_url(self, engine):
        """Org URL is preserved."""
        org = _load_fixture("github_org.json")
        expr = GITHUB_MAPPINGS["organization"]["jq_expression"]
        entity = engine.transform(expr, org)[0]
        assert entity["properties"]["url"] == "https://github.com/testorg"


class TestTeamMapping:
    """Tests for the team JQ mapping."""

    def test_team_identifier_contains_slug(self, engine):
        """Team identifier contains the team slug."""
        teams = _load_fixture("github_teams.json")
        expr = GITHUB_MAPPINGS["team"]["jq_expression"]
        entity = engine.transform(expr, teams[0])[0]
        assert "backend-team" in entity["identifier"]

    def test_team_platform(self, engine):
        """Team platform is github."""
        teams = _load_fixture("github_teams.json")
        expr = GITHUB_MAPPINGS["team"]["jq_expression"]
        entity = engine.transform(expr, teams[0])[0]
        assert entity["properties"]["platform"] == "github"

    def test_team_member_count(self, engine):
        """Team member count is mapped."""
        teams = _load_fixture("github_teams.json")
        expr = GITHUB_MAPPINGS["team"]["jq_expression"]
        entity = engine.transform(expr, teams[0])[0]
        assert entity["properties"]["member_count"] == 5


class TestPipelineMapping:
    """Tests for the pipeline (workflow) JQ mapping."""

    def test_pipeline_has_name(self, engine):
        """Pipeline has a name property."""
        workflows = _load_fixture("github_workflows.json")
        wf = workflows["workflows"][0]
        wf["__repo_full_name"] = "testorg/backend-api"
        wf["__last_run_status"] = "success"
        wf["__trigger_type"] = "push"
        wf["__branch_filter"] = "main"
        wf["__recent_runs"] = []

        expr = GITHUB_MAPPINGS["pipeline"]["jq_expression"]
        entity = engine.transform(expr, wf)[0]
        assert entity["properties"]["name"] == "CI"

    def test_pipeline_platform(self, engine):
        """Pipeline platform is github."""
        workflows = _load_fixture("github_workflows.json")
        wf = workflows["workflows"][0]
        wf["__repo_full_name"] = "testorg/backend-api"
        wf["__last_run_status"] = "success"
        wf["__trigger_type"] = None
        wf["__branch_filter"] = None
        wf["__recent_runs"] = []

        expr = GITHUB_MAPPINGS["pipeline"]["jq_expression"]
        entity = engine.transform(expr, wf)[0]
        assert entity["properties"]["platform"] == "github"

    def test_pipeline_identifier_format(self, engine):
        """Pipeline identifier follows expected pattern."""
        workflows = _load_fixture("github_workflows.json")
        wf = workflows["workflows"][0]
        wf["__repo_full_name"] = "testorg/backend-api"
        wf["__last_run_status"] = "success"
        wf["__trigger_type"] = None
        wf["__branch_filter"] = None
        wf["__recent_runs"] = []

        expr = GITHUB_MAPPINGS["pipeline"]["jq_expression"]
        entity = engine.transform(expr, wf)[0]
        assert entity["identifier"].startswith("github-wf-")
        assert "testorg-backend-api" in entity["identifier"]


class TestLanguageMapping:
    """Tests for the language JQ mapping."""

    def test_language_identifier(self, engine):
        """Language identifier is lowercase with dashes."""
        expr = GITHUB_MAPPINGS["language"]["jq_expression"]
        entity = engine.transform(expr, "Python")[0]
        assert entity["identifier"] == "lang-python"

    def test_language_title(self, engine):
        """Language title is the original name."""
        expr = GITHUB_MAPPINGS["language"]["jq_expression"]
        entity = engine.transform(expr, "Python")[0]
        assert entity["title"] == "Python"
