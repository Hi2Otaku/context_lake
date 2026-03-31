"""Tests for blueprint definitions, seed functions, and JQ mapping expressions."""

from __future__ import annotations

from unittest.mock import AsyncMock

import jq
import pytest

from context_lake.integrations.blueprints import ALL_BLUEPRINTS, seed_blueprints
from context_lake.integrations.blueprints.git_repository import GIT_REPOSITORY_BLUEPRINT
from context_lake.integrations.mappings.github_mappings import GITHUB_MAPPINGS
from context_lake.integrations.mappings.gitlab_mappings import GITLAB_MAPPINGS


class TestAllBlueprints:
    """Tests for ALL_BLUEPRINTS list."""

    def test_contains_seventeen_entries(self):
        assert len(ALL_BLUEPRINTS) == 17

    def test_each_has_required_keys(self):
        for bp in ALL_BLUEPRINTS:
            assert "identifier" in bp, f"Missing 'identifier' in {bp.get('title', 'unknown')}"
            assert "title" in bp
            assert "schema" in bp

    def test_identifiers_are_unique(self):
        ids = [bp["identifier"] for bp in ALL_BLUEPRINTS]
        assert len(ids) == len(set(ids))

    def test_expected_identifiers(self):
        ids = {bp["identifier"] for bp in ALL_BLUEPRINTS}
        expected = {
            "git-repository",
            "git-team",
            "ci-pipeline",
            "git-language",
            "git-org",
            "github-repository-ext",
            "gitlab-repository-ext",
            "k8s-namespace",
            "k8s-node",
            "k8s-deployment",
            "k8s-replicaset",
            "k8s-pod",
            "k8s-service",
            "k8s-statefulset",
            "k8s-daemonset",
            "k8s-job",
            "k8s-cronjob",
        }
        assert ids == expected


class TestGitRepositoryBlueprint:
    """Tests for git-repository blueprint including D-02 fields."""

    def test_has_d02_fields(self):
        props = GIT_REPOSITORY_BLUEPRINT["schema"]["properties"]
        assert "contributor_count" in props
        assert "coverage_pct" in props
        assert "build_frequency" in props

    def test_d02_fields_are_number_type(self):
        props = GIT_REPOSITORY_BLUEPRINT["schema"]["properties"]
        assert props["contributor_count"]["type"] == "number"
        assert props["coverage_pct"]["type"] == "number"
        assert props["build_frequency"]["type"] == "number"

    def test_required_fields(self):
        required = GIT_REPOSITORY_BLUEPRINT["schema"]["required"]
        assert "url" in required
        assert "platform" in required

    def test_has_relations(self):
        relations = GIT_REPOSITORY_BLUEPRINT["relations"]
        assert "owner_team" in relations
        assert "languages" in relations
        assert "pipelines" in relations
        assert "organization" in relations


class TestSeedBlueprints:
    """Tests for seed_blueprints function."""

    async def test_creates_all_blueprints(self):
        mock_service = AsyncMock()
        mock_service.get.side_effect = Exception("Not found")

        result = await seed_blueprints(mock_service)

        assert len(result) == 17
        assert mock_service.create.call_count == 17

    async def test_skips_existing_blueprints(self):
        mock_service = AsyncMock()
        # get() succeeds for all -- blueprints already exist
        mock_service.get.return_value = True

        result = await seed_blueprints(mock_service)

        assert result == []
        mock_service.create.assert_not_called()


class TestGitHubMappingsCompile:
    """Tests that GitHub JQ mapping expressions compile without error."""

    @pytest.mark.parametrize("source_kind", list(GITHUB_MAPPINGS.keys()))
    def test_jq_compiles(self, source_kind):
        expr = GITHUB_MAPPINGS[source_kind]["jq_expression"]
        # Should not raise
        compiled = jq.compile(expr)
        assert compiled is not None

    def test_repo_transform_produces_valid_shape(self):
        expr = GITHUB_MAPPINGS["repository"]["jq_expression"]
        sample = {
            "full_name": "octocat/hello-world",
            "name": "hello-world",
            "html_url": "https://github.com/octocat/hello-world",
            "default_branch": "main",
            "private": False,
            "language": "Python",
            "created_at": "2024-01-01T00:00:00Z",
            "pushed_at": "2024-06-01T00:00:00Z",
            "description": "A test repo",
            "topics": ["test"],
            "stargazers_count": 10,
            "forks_count": 2,
            "open_issues_count": 1,
            "size": 1024,
        }
        results = jq.compile(expr).input(sample).all()
        assert len(results) == 1
        entity = results[0]
        assert "identifier" in entity
        assert "title" in entity
        assert "owner" in entity
        assert "properties" in entity
        assert entity["identifier"] == "github-octocat-hello-world"
        assert entity["properties"]["platform"] == "github"


class TestGitLabMappingsCompile:
    """Tests that GitLab JQ mapping expressions compile without error."""

    @pytest.mark.parametrize("source_kind", list(GITLAB_MAPPINGS.keys()))
    def test_jq_compiles(self, source_kind):
        expr = GITLAB_MAPPINGS[source_kind]["jq_expression"]
        compiled = jq.compile(expr)
        assert compiled is not None

    def test_repo_transform_produces_valid_shape(self):
        expr = GITLAB_MAPPINGS["repository"]["jq_expression"]
        sample = {
            "path_with_namespace": "group/project",
            "name": "project",
            "web_url": "https://gitlab.com/group/project",
            "default_branch": "main",
            "visibility": "private",
            "created_at": "2024-01-01T00:00:00Z",
            "last_activity_at": "2024-06-01T00:00:00Z",
            "description": "A test project",
            "topics": ["test"],
            "star_count": 5,
            "forks_count": 1,
            "open_issues_count": 3,
        }
        results = jq.compile(expr).input(sample).all()
        assert len(results) == 1
        entity = results[0]
        assert "identifier" in entity
        assert "title" in entity
        assert "owner" in entity
        assert "properties" in entity
        assert entity["identifier"] == "gitlab-group-project"
        assert entity["properties"]["platform"] == "gitlab"
