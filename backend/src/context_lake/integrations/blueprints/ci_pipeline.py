"""CI Pipeline blueprint definition (unified for GitHub Actions and GitLab CI).

Per D-03 and D-08: unified type covering pipeline definition + recent runs.
"""

CI_PIPELINE_BLUEPRINT = {
    "identifier": "ci-pipeline",
    "title": "CI Pipeline",
    "description": "A CI/CD pipeline or workflow (GitHub Actions or GitLab CI)",
    "schema": {
        "properties": {
            "name": {"type": "string", "title": "Pipeline Name"},
            "status": {
                "type": "string",
                "title": "Last Run Status",
                "enum": ["success", "failure", "pending", "running", "cancelled", "unknown"],
            },
            "trigger_type": {"type": "string", "title": "Trigger Type"},
            "branch_filter": {"type": "string", "title": "Branch Filter"},
            "recent_runs": {"type": "array", "title": "Recent Runs"},
            "platform": {
                "type": "string",
                "title": "Platform",
                "enum": ["github", "gitlab"],
            },
        },
        "required": ["name", "platform"],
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
