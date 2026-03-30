"""Git Repository blueprint definition (shared across GitHub and GitLab).

Per D-02: core metadata + stats + CI, including contributor_count, coverage_pct,
and build_frequency.
"""

GIT_REPOSITORY_BLUEPRINT = {
    "identifier": "git-repository",
    "title": "Git Repository",
    "description": "A source code repository from GitHub or GitLab",
    "schema": {
        "properties": {
            "url": {"type": "string", "format": "url", "title": "Repository URL"},
            "default_branch": {"type": "string", "title": "Default Branch"},
            "visibility": {
                "type": "string",
                "title": "Visibility",
                "enum": ["public", "internal", "private"],
            },
            "primary_language": {"type": "string", "title": "Primary Language"},
            "created_at": {"type": "string", "format": "datetime", "title": "Created At"},
            "last_activity": {"type": "string", "format": "datetime", "title": "Last Activity"},
            "description": {"type": "string", "title": "Description"},
            "topics": {"type": "array", "title": "Topics/Tags"},
            "star_count": {"type": "number", "title": "Star Count"},
            "fork_count": {"type": "number", "title": "Fork Count"},
            "open_issues_count": {"type": "number", "title": "Open Issues Count"},
            "contributor_count": {"type": "number", "title": "Contributor Count"},
            "size_kb": {"type": "number", "title": "Size (KB)"},
            "last_pipeline_status": {
                "type": "string",
                "title": "Last Pipeline Status",
                "enum": ["success", "failure", "pending", "running", "cancelled", "unknown"],
            },
            "coverage_pct": {"type": "number", "title": "Test Coverage (%)"},
            "build_frequency": {"type": "number", "title": "Build Frequency (builds/week)"},
            "platform": {
                "type": "string",
                "title": "Platform",
                "enum": ["github", "gitlab"],
            },
        },
        "required": ["url", "platform"],
    },
    "relations": {
        "owner_team": {"target": "git-team", "title": "Owner Team", "on_delete": "SET_NULL"},
        "languages": {"target": "git-language", "many": True, "title": "Languages", "on_delete": "DETACH"},
        "pipelines": {"target": "ci-pipeline", "many": True, "title": "CI Pipelines", "on_delete": "CASCADE"},
        "organization": {"target": "git-org", "title": "Organization", "on_delete": "SET_NULL"},
    },
}
