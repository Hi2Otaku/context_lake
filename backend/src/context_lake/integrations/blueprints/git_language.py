"""Programming Language blueprint definition (per D-04: standalone entity)."""

GIT_LANGUAGE_BLUEPRINT = {
    "identifier": "git-language",
    "title": "Programming Language",
    "description": "A programming language detected in repositories",
    "schema": {
        "properties": {
            "name": {"type": "string", "title": "Language Name"},
            "color": {"type": "string", "title": "Display Color"},
        },
        "required": ["name"],
    },
    "relations": {},
}
