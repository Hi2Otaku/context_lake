"""Tests verifying GitLab JQ mappings produce valid entity shapes from fixture data."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from context_lake.integrations.mapping_engine import MappingEngine
from context_lake.integrations.mappings.gitlab_mappings import GITLAB_MAPPINGS

FIXTURES = Path(__file__).parent / "fixtures"

engine = MappingEngine()


def _load_fixture(name: str):
    return json.loads((FIXTURES / name).read_text())


class TestRepositoryMapping:
    """Test the 'repository' JQ mapping against fixture project data."""

    def test_repository_identifier_format(self):
        """Identifier matches pattern gitlab-{path} with slashes replaced by dashes."""
        repos = _load_fixture("gitlab_repos.json")
        expr = GITLAB_MAPPINGS["repository"]["jq_expression"]
        result = engine.transform(expr, repos[0])
        assert len(result) == 1
        entity = result[0]
        assert entity["identifier"] == "gitlab-testgroup-backend-api"

    def test_repository_has_platform_gitlab(self):
        """properties.platform is 'gitlab'."""
        repos = _load_fixture("gitlab_repos.json")
        expr = GITLAB_MAPPINGS["repository"]["jq_expression"]
        entity = engine.transform(expr, repos[0])[0]
        assert entity["properties"]["platform"] == "gitlab"

    def test_repository_has_required_fields(self):
        """Mapped repository has url, visibility, default_branch."""
        repos = _load_fixture("gitlab_repos.json")
        expr = GITLAB_MAPPINGS["repository"]["jq_expression"]
        entity = engine.transform(expr, repos[0])[0]
        props = entity["properties"]
        assert props["url"] == "https://gitlab.com/testgroup/backend-api"
        assert props["visibility"] == "private"
        assert props["default_branch"] == "main"

    def test_second_repo_identifier(self):
        """Second project produces a different identifier."""
        repos = _load_fixture("gitlab_repos.json")
        expr = GITLAB_MAPPINGS["repository"]["jq_expression"]
        entity = engine.transform(expr, repos[1])[0]
        assert entity["identifier"] == "gitlab-testgroup-frontend-app"


class TestOrganizationMapping:
    """Test the 'organization' JQ mapping against fixture group data."""

    def test_organization_identifier(self):
        group = _load_fixture("gitlab_group.json")
        expr = GITLAB_MAPPINGS["organization"]["jq_expression"]
        entity = engine.transform(expr, group)[0]
        assert entity["identifier"] == "gitlab-group-testgroup"

    def test_organization_has_platform_gitlab(self):
        group = _load_fixture("gitlab_group.json")
        expr = GITLAB_MAPPINGS["organization"]["jq_expression"]
        entity = engine.transform(expr, group)[0]
        assert entity["properties"]["platform"] == "gitlab"

    def test_organization_has_name_and_url(self):
        group = _load_fixture("gitlab_group.json")
        expr = GITLAB_MAPPINGS["organization"]["jq_expression"]
        entity = engine.transform(expr, group)[0]
        assert entity["properties"]["name"] == "testgroup"
        assert entity["properties"]["url"] == "https://gitlab.com/groups/testgroup"


class TestPipelineMapping:
    """Test the 'pipeline' JQ mapping against fixture pipeline data."""

    def test_pipeline_has_status(self):
        pipelines = _load_fixture("gitlab_pipelines.json")
        # Simulate the record shape the connector produces (latest run with extras)
        record = dict(pipelines[0])
        record["__project_path"] = "testgroup/backend-api"
        record["__recent_runs"] = pipelines
        expr = GITLAB_MAPPINGS["pipeline"]["jq_expression"]
        entity = engine.transform(expr, record)[0]
        assert entity["properties"]["status"] == "success"

    def test_pipeline_has_recent_runs(self):
        pipelines = _load_fixture("gitlab_pipelines.json")
        record = dict(pipelines[0])
        record["__project_path"] = "testgroup/backend-api"
        record["__recent_runs"] = pipelines
        expr = GITLAB_MAPPINGS["pipeline"]["jq_expression"]
        entity = engine.transform(expr, record)[0]
        assert isinstance(entity["properties"]["recent_runs"], list)
        assert len(entity["properties"]["recent_runs"]) == 3

    def test_pipeline_identifier_includes_project_and_ref(self):
        pipelines = _load_fixture("gitlab_pipelines.json")
        record = dict(pipelines[0])
        record["__project_path"] = "testgroup/backend-api"
        record["__recent_runs"] = pipelines
        expr = GITLAB_MAPPINGS["pipeline"]["jq_expression"]
        entity = engine.transform(expr, record)[0]
        assert entity["identifier"] == "gitlab-pipeline-testgroup-backend-api-main"

    def test_pipeline_has_platform(self):
        pipelines = _load_fixture("gitlab_pipelines.json")
        record = dict(pipelines[0])
        record["__project_path"] = "testgroup/backend-api"
        record["__recent_runs"] = pipelines
        expr = GITLAB_MAPPINGS["pipeline"]["jq_expression"]
        entity = engine.transform(expr, record)[0]
        assert entity["properties"]["platform"] == "gitlab"


class TestTeamMapping:
    """Test the 'team' JQ mapping against fixture member data."""

    def test_team_member_mapping(self):
        members = _load_fixture("gitlab_members.json")
        expr = GITLAB_MAPPINGS["team"]["jq_expression"]
        entity = engine.transform(expr, members[0])[0]
        assert entity["properties"]["platform"] == "gitlab"
        assert "identifier" in entity


class TestLanguageMapping:
    """Test the 'language' JQ mapping."""

    def test_language_identifier(self):
        expr = GITLAB_MAPPINGS["language"]["jq_expression"]
        entity = engine.transform(expr, {"name": "Python", "color": "#3572A5"})[0]
        assert entity["identifier"] == "lang-python"
        assert entity["properties"]["name"] == "Python"
