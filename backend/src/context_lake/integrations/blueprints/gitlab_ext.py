"""GitLab Repository Extension blueprint (per D-07: platform extensions)."""

GITLAB_REPOSITORY_EXT_BLUEPRINT = {
    "identifier": "gitlab-repository-ext",
    "title": "GitLab Repository Extension",
    "description": "GitLab-specific repository properties",
    "schema": {
        "properties": {
            "merge_method": {"type": "string", "title": "Merge Method"},
            "only_allow_merge_if_pipeline_succeeds": {"type": "boolean", "title": "Require Pipeline Success"},
            "only_allow_merge_if_all_discussions_resolved": {"type": "boolean", "title": "Require Discussion Resolution"},
            "container_registry_enabled": {"type": "boolean", "title": "Container Registry Enabled"},
            "packages_enabled": {"type": "boolean", "title": "Packages Enabled"},
        },
        "required": [],
    },
    "relations": {
        "repository": {
            "target": "git-repository",
            "title": "Repository",
            "required": True,
            "on_delete": "CASCADE",
        },
    },
}
