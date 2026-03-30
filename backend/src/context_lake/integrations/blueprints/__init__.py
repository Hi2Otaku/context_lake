"""Blueprint definitions for Git connectors and seed function."""

from context_lake.integrations.blueprints.ci_pipeline import CI_PIPELINE_BLUEPRINT
from context_lake.integrations.blueprints.git_language import GIT_LANGUAGE_BLUEPRINT
from context_lake.integrations.blueprints.git_org import GIT_ORG_BLUEPRINT
from context_lake.integrations.blueprints.git_repository import GIT_REPOSITORY_BLUEPRINT
from context_lake.integrations.blueprints.git_team import GIT_TEAM_BLUEPRINT
from context_lake.integrations.blueprints.github_ext import GITHUB_REPOSITORY_EXT_BLUEPRINT
from context_lake.integrations.blueprints.gitlab_ext import GITLAB_REPOSITORY_EXT_BLUEPRINT

# Ordered so that blueprints with no dependencies come first, then those that
# reference them.  This matters for seed_blueprints which creates them in order
# and for relation-target validation.
ALL_BLUEPRINTS = [
    GIT_LANGUAGE_BLUEPRINT,              # No deps on other blueprints
    GIT_ORG_BLUEPRINT,                   # No deps
    GIT_TEAM_BLUEPRINT,                  # Relates to git-org
    GIT_REPOSITORY_BLUEPRINT,            # Relates to git-team, git-language, ci-pipeline, git-org
    CI_PIPELINE_BLUEPRINT,               # Relates to git-repository
    GITHUB_REPOSITORY_EXT_BLUEPRINT,     # Relates to git-repository
    GITLAB_REPOSITORY_EXT_BLUEPRINT,     # Relates to git-repository
]


async def seed_blueprints(blueprint_service) -> list[str]:
    """Create all Git connector blueprints if they don't exist.

    Args:
        blueprint_service: BlueprintService instance.

    Returns:
        List of created blueprint identifiers.

    Skips blueprints that already exist (idempotent).
    """
    created = []
    for bp_dict in ALL_BLUEPRINTS:
        try:
            await blueprint_service.get(bp_dict["identifier"])
        except Exception:
            # Blueprint doesn't exist, create it
            from context_lake.blueprints.schemas import BlueprintCreate

            bp_data = BlueprintCreate(**bp_dict)
            await blueprint_service.create(bp_data)
            created.append(bp_dict["identifier"])
    return created
