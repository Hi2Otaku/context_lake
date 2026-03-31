"""Blueprint definitions for Git and Kubernetes connectors and seed function."""

from context_lake.integrations.blueprints.ci_pipeline import CI_PIPELINE_BLUEPRINT
from context_lake.integrations.blueprints.git_language import GIT_LANGUAGE_BLUEPRINT
from context_lake.integrations.blueprints.git_org import GIT_ORG_BLUEPRINT
from context_lake.integrations.blueprints.git_repository import GIT_REPOSITORY_BLUEPRINT
from context_lake.integrations.blueprints.git_team import GIT_TEAM_BLUEPRINT
from context_lake.integrations.blueprints.github_ext import GITHUB_REPOSITORY_EXT_BLUEPRINT
from context_lake.integrations.blueprints.gitlab_ext import GITLAB_REPOSITORY_EXT_BLUEPRINT
from context_lake.integrations.blueprints.k8s_cronjob import K8S_CRONJOB_BLUEPRINT
from context_lake.integrations.blueprints.k8s_daemonset import K8S_DAEMONSET_BLUEPRINT
from context_lake.integrations.blueprints.k8s_deployment import K8S_DEPLOYMENT_BLUEPRINT
from context_lake.integrations.blueprints.k8s_job import K8S_JOB_BLUEPRINT
from context_lake.integrations.blueprints.k8s_namespace import K8S_NAMESPACE_BLUEPRINT
from context_lake.integrations.blueprints.k8s_node import K8S_NODE_BLUEPRINT
from context_lake.integrations.blueprints.k8s_pod import K8S_POD_BLUEPRINT
from context_lake.integrations.blueprints.k8s_replicaset import K8S_REPLICASET_BLUEPRINT
from context_lake.integrations.blueprints.k8s_service import K8S_SERVICE_BLUEPRINT
from context_lake.integrations.blueprints.k8s_statefulset import K8S_STATEFULSET_BLUEPRINT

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
    # Kubernetes blueprints -- dependency order
    K8S_NAMESPACE_BLUEPRINT,             # No deps (top-level)
    K8S_NODE_BLUEPRINT,                  # No deps (cluster-scoped)
    K8S_DEPLOYMENT_BLUEPRINT,            # Relates to k8s-namespace
    K8S_STATEFULSET_BLUEPRINT,           # Relates to k8s-namespace
    K8S_DAEMONSET_BLUEPRINT,             # Relates to k8s-namespace
    K8S_SERVICE_BLUEPRINT,               # Relates to k8s-namespace
    K8S_JOB_BLUEPRINT,                   # Relates to k8s-namespace
    K8S_CRONJOB_BLUEPRINT,              # Relates to k8s-namespace
    K8S_REPLICASET_BLUEPRINT,            # Relates to k8s-namespace + k8s-deployment
    K8S_POD_BLUEPRINT,                   # Relates to k8s-namespace + k8s-replicaset + k8s-node
]


async def seed_blueprints(blueprint_service) -> list[str]:
    """Create all connector blueprints if they don't exist.

    Uses two passes to handle circular relations (e.g. git-repository
    <-> ci-pipeline):
      1. Create blueprints without relations (skips already-existing ones).
      2. Update each blueprint to add its relations.

    Args:
        blueprint_service: BlueprintService instance.

    Returns:
        List of created blueprint identifiers.
    """
    from context_lake.blueprints.schemas import BlueprintCreate

    created = []

    # Pass 1: create blueprints without relations
    for bp_dict in ALL_BLUEPRINTS:
        try:
            await blueprint_service.get(bp_dict["identifier"])
        except Exception:
            bp_no_rels = {**bp_dict, "relations": {}}
            await blueprint_service.create(BlueprintCreate(**bp_no_rels))
            created.append(bp_dict["identifier"])

    # Pass 2: update with relations (now all targets exist)
    for bp_dict in ALL_BLUEPRINTS:
        if bp_dict.get("relations"):
            await blueprint_service.update(
                bp_dict["identifier"],
                BlueprintCreate(**bp_dict),
            )

    return created
