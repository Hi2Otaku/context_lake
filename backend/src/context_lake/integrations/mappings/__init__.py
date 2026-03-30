"""Default JQ mapping seeder for Git connectors."""

from context_lake.integrations.mappings.github_mappings import GITHUB_MAPPINGS
from context_lake.integrations.mappings.gitlab_mappings import GITLAB_MAPPINGS


async def seed_mappings(repo) -> int:
    """Seed default MappingConfig rows for github and gitlab connector types.

    Args:
        repo: IntegrationRepository instance.

    Returns:
        Number of mappings created.

    Skips if default mappings already exist for a connector_type (idempotent).
    """
    count = 0
    for connector_type, mapping_dict in [("github", GITHUB_MAPPINGS), ("gitlab", GITLAB_MAPPINGS)]:
        existing = await repo.get_default_mappings(connector_type)
        if existing:
            continue
        for source_kind, config in mapping_dict.items():
            await repo.create_mapping(
                connector_type=connector_type,
                source_kind=source_kind,
                jq_expression=config["jq_expression"],
                target_blueprint_id=config["target_blueprint_id"],
            )
            count += 1
    return count
