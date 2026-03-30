"""Default JQ mapping expressions for the GitLab connector.

Each entry maps a source_kind to a JQ expression and target blueprint.
"""

GITLAB_MAPPINGS: dict[str, dict[str, str]] = {
    "repository": {
        "target_blueprint_id": "git-repository",
        "jq_expression": (
            "{"
            '  identifier: ("gitlab-" + (.path_with_namespace | gsub("/"; "-"))),'
            "  title: .name,"
            '  owner: ["system"],'
            "  properties: {"
            "    url: .web_url,"
            "    default_branch: .default_branch,"
            '    visibility: .visibility,'
            "    primary_language: (.__primary_language // null),"
            "    created_at: .created_at,"
            "    last_activity: .last_activity_at,"
            "    description: (.description // \"\"),"
            "    topics: (.topics // .tag_list // []),"
            "    star_count: .star_count,"
            "    fork_count: .forks_count,"
            "    open_issues_count: .open_issues_count,"
            "    contributor_count: (.__contributor_count // null),"
            "    size_kb: (.__size_kb // null),"
            "    last_pipeline_status: (.__last_pipeline_status // null),"
            "    coverage_pct: (.__coverage_pct // null),"
            "    build_frequency: (.__build_frequency // null),"
            '    platform: "gitlab"'
            "  }"
            "}"
        ),
    },
    "team": {
        "target_blueprint_id": "git-team",
        "jq_expression": (
            "{"
            '  identifier: ("gitlab-team-" + (.path // (.name | ascii_downcase | gsub(" "; "-")))),'
            "  title: .name,"
            '  owner: ["system"],'
            "  properties: {"
            "    name: .name,"
            "    description: (.description // \"\"),"
            "    member_count: (.__member_count // 0),"
            '    platform: "gitlab"'
            "  }"
            "}"
        ),
    },
    "language": {
        "target_blueprint_id": "git-language",
        "jq_expression": (
            "{"
            '  identifier: ("lang-" + (.name | ascii_downcase | gsub("[^a-z0-9]"; "-"))),'
            "  title: .name,"
            '  owner: ["system"],'
            "  properties: {"
            "    name: .name,"
            "    color: (.color // null)"
            "  }"
            "}"
        ),
    },
    "pipeline": {
        "target_blueprint_id": "ci-pipeline",
        "jq_expression": (
            "{"
            '  identifier: ("gitlab-pipeline-" + (.__project_path | gsub("/"; "-")) + "-" + (.ref // "default")),'
            "  title: (\"Pipeline #\" + (.id | tostring)),"
            '  owner: ["system"],'
            "  properties: {"
            "    name: (\"Pipeline #\" + (.id | tostring)),"
            "    status: .status,"
            "    trigger_type: (.source // null),"
            "    branch_filter: (.ref // null),"
            "    recent_runs: (.__recent_runs // []),"
            '    platform: "gitlab"'
            "  }"
            "}"
        ),
    },
    "organization": {
        "target_blueprint_id": "git-org",
        "jq_expression": (
            "{"
            '  identifier: ("gitlab-group-" + (.path // (.name | ascii_downcase | gsub(" "; "-")))),'
            "  title: .name,"
            '  owner: ["system"],'
            "  properties: {"
            "    name: .name,"
            "    url: .web_url,"
            "    description: (.description // \"\"),"
            '    platform: "gitlab"'
            "  }"
            "}"
        ),
    },
    "repository_ext": {
        "target_blueprint_id": "gitlab-repository-ext",
        "jq_expression": (
            "{"
            '  identifier: ("gitlab-ext-" + (.path_with_namespace | gsub("/"; "-"))),'
            '  title: ("GitLab Ext: " + .name),'
            '  owner: ["system"],'
            "  properties: {"
            "    merge_method: (.merge_method // null),"
            "    only_allow_merge_if_pipeline_succeeds: (.only_allow_merge_if_pipeline_succeeds // false),"
            "    only_allow_merge_if_all_discussions_resolved: (.only_allow_merge_if_all_discussions_are_resolved // false),"
            "    container_registry_enabled: (.container_registry_enabled // false),"
            "    packages_enabled: (.packages_enabled // false)"
            "  }"
            "}"
        ),
    },
}
