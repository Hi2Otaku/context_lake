"""GitHub Repository Extension blueprint (per D-07: platform extensions)."""

GITHUB_REPOSITORY_EXT_BLUEPRINT = {
    "identifier": "github-repository-ext",
    "title": "GitHub Repository Extension",
    "description": "GitHub-specific repository properties",
    "schema": {
        "properties": {
            "has_wiki": {"type": "boolean", "title": "Has Wiki"},
            "has_projects": {"type": "boolean", "title": "Has Projects"},
            "archived": {"type": "boolean", "title": "Archived"},
            "allow_forking": {"type": "boolean", "title": "Allow Forking"},
            "default_branch_protection": {"type": "boolean", "title": "Default Branch Protected"},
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
