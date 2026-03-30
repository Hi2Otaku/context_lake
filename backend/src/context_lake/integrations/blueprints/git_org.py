"""Git Organization blueprint definition."""

GIT_ORG_BLUEPRINT = {
    "identifier": "git-org",
    "title": "Git Organization",
    "description": "A GitHub organization or GitLab group",
    "schema": {
        "properties": {
            "name": {"type": "string", "title": "Organization Name"},
            "url": {"type": "string", "format": "url", "title": "Organization URL"},
            "description": {"type": "string", "title": "Description"},
            "platform": {
                "type": "string",
                "title": "Platform",
                "enum": ["github", "gitlab"],
            },
        },
        "required": ["name", "url", "platform"],
    },
    "relations": {},
}
