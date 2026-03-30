"""Default JQ mapping expressions for the GitHub connector.

Each entry maps a source_kind to a JQ expression and target blueprint.
The connector tags every raw record with __source_kind before passing
to execute_sync.
"""

GITHUB_MAPPINGS: dict[str, dict[str, str]] = {
    "repository": {
        "target_blueprint_id": "git-repository",
        "jq_expression": (
            "{"
            '  identifier: ("github-" + (.full_name | gsub("/"; "-"))),'
            '  title: .name,'
            '  owner: ["system"],'
            "  properties: {"
            "    url: .html_url,"
            "    default_branch: .default_branch,"
            '    visibility: (if .private then "private" elif .visibility then .visibility else "public" end),'
            "    primary_language: .language,"
            "    created_at: .created_at,"
            "    last_activity: .pushed_at,"
            "    description: (.description // \"\"),"
            "    topics: (.topics // []),"
            "    star_count: .stargazers_count,"
            "    fork_count: .forks_count,"
            "    open_issues_count: .open_issues_count,"
            "    contributor_count: (.__contributor_count // null),"
            "    size_kb: .size,"
            "    last_pipeline_status: (.__last_pipeline_status // null),"
            "    coverage_pct: null,"
            "    build_frequency: (.__build_frequency // null),"
            '    platform: "github"'
            "  }"
            "}"
        ),
    },
    "team": {
        "target_blueprint_id": "git-team",
        "jq_expression": (
            "{"
            '  identifier: ("github-team-" + (.slug // (.name | ascii_downcase | gsub(" "; "-")))),'
            "  title: .name,"
            '  owner: ["system"],'
            "  properties: {"
            "    name: .name,"
            "    description: (.description // \"\"),"
            "    member_count: (.members_count // 0),"
            '    platform: "github"'
            "  }"
            "}"
        ),
    },
    "language": {
        "target_blueprint_id": "git-language",
        "jq_expression": (
            "{"
            '  identifier: ("lang-" + (. | ascii_downcase | gsub("[^a-z0-9]"; "-"))),'
            "  title: .,"
            '  owner: ["system"],'
            "  properties: {"
            "    name: .,"
            "    color: null"
            "  }"
            "}"
        ),
    },
    "pipeline": {
        "target_blueprint_id": "ci-pipeline",
        "jq_expression": (
            "{"
            '  identifier: ("github-wf-" + (.__repo_full_name | gsub("/"; "-")) + "-" + (.name | ascii_downcase | gsub("[^a-z0-9]"; "-"))),'
            "  title: .name,"
            '  owner: ["system"],'
            "  properties: {"
            "    name: .name,"
            "    status: (.__last_run_status // \"unknown\"),"
            "    trigger_type: (.__trigger_type // null),"
            "    branch_filter: (.__branch_filter // null),"
            "    recent_runs: (.__recent_runs // []),"
            '    platform: "github"'
            "  }"
            "}"
        ),
    },
    "organization": {
        "target_blueprint_id": "git-org",
        "jq_expression": (
            "{"
            '  identifier: ("github-org-" + .login),'
            "  title: (.name // .login),"
            '  owner: ["system"],'
            "  properties: {"
            "    name: (.name // .login),"
            "    url: .html_url,"
            "    description: (.description // \"\"),"
            '    platform: "github"'
            "  }"
            "}"
        ),
    },
    "repository_ext": {
        "target_blueprint_id": "github-repository-ext",
        "jq_expression": (
            "{"
            '  identifier: ("github-ext-" + (.full_name | gsub("/"; "-"))),'
            '  title: ("GitHub Ext: " + .name),'
            '  owner: ["system"],'
            "  properties: {"
            "    has_wiki: .has_wiki,"
            "    has_projects: .has_projects,"
            "    archived: .archived,"
            "    allow_forking: .allow_forking,"
            "    default_branch_protection: (.__default_branch_protection // false)"
            "  }"
            "}"
        ),
    },
}
