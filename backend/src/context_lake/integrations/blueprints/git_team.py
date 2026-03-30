"""Git Team blueprint definition (shared across GitHub and GitLab)."""

GIT_TEAM_BLUEPRINT = {
    "identifier": "git-team",
    "title": "Git Team",
    "description": "A team or group from GitHub or GitLab",
    "schema": {
        "properties": {
            "name": {"type": "string", "title": "Team Name"},
            "description": {"type": "string", "title": "Description"},
            "member_count": {"type": "number", "title": "Member Count"},
            "platform": {
                "type": "string",
                "title": "Platform",
                "enum": ["github", "gitlab"],
            },
        },
        "required": ["name", "platform"],
    },
    "relations": {
        "organization": {"target": "git-org", "title": "Organization", "on_delete": "SET_NULL"},
    },
}
