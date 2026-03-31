import logging
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI

from context_lake.exceptions import ProblemDetail, problem_detail_handler

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan: manage startup and shutdown resources."""
    from context_lake.database import async_session_factory, engine  # noqa: F401

    # Seed Git connector blueprints and default mappings on startup
    try:
        async with async_session_factory() as session:
            async with session.begin():
                from context_lake.blueprints.repository import BlueprintRepository
                from context_lake.blueprints.service import BlueprintService
                from context_lake.integrations.blueprints import seed_blueprints
                from context_lake.integrations.mappings import seed_mappings
                from context_lake.integrations.repository import IntegrationRepository

                bp_repo = BlueprintRepository(session)
                bp_service = BlueprintService(bp_repo)
                created_bps = await seed_blueprints(bp_service)
                if created_bps:
                    logger.info("Seeded blueprints: %s", created_bps)

                intg_repo = IntegrationRepository(session)
                count = await seed_mappings(intg_repo)
                if count:
                    logger.info("Seeded %d default mappings", count)
    except Exception:
        logger.warning("Blueprint/mapping seeding failed on startup", exc_info=True)

    # Connect Neo4j if enabled (per D-11: optional, app works without it)
    from context_lake.config import settings
    from context_lake.graph.client import Neo4jClient

    if settings.neo4j_enabled:
        try:
            await Neo4jClient.connect(
                settings.neo4j_uri, settings.neo4j_user, settings.neo4j_password
            )
            logger.info("Neo4j connected at %s", settings.neo4j_uri)
        except Exception:
            logger.warning("Neo4j unavailable -- graph features disabled", exc_info=True)

    # Load embedding model if enabled (same optional pattern as Neo4j)
    if settings.embedding_enabled:
        try:
            from context_lake.embeddings.client import EmbeddingClient

            EmbeddingClient.load(settings.embedding_model)
            logger.info("Embedding model loaded: %s", settings.embedding_model)
        except Exception:
            logger.warning(
                "Embedding model unavailable -- semantic search disabled", exc_info=True
            )

    yield

    # Unload embedding model
    try:
        from context_lake.embeddings.client import EmbeddingClient as _ec

        _ec.unload()
    except Exception:
        pass

    # Close Neo4j before engine disposal
    await Neo4jClient.close()
    # Dispose engine on shutdown
    await engine.dispose()


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(
        title="Context Lake API",
        version="0.1.0",
        description="Internal Developer Portal - Dynamic Software Catalog with Knowledge Graph",
        lifespan=lifespan,
    )
    app.add_exception_handler(ProblemDetail, problem_detail_handler)

    from context_lake.auth.dependencies import get_current_user
    from context_lake.auth.router import router as auth_router
    from context_lake.blueprints.router import router as blueprint_router
    from context_lake.entities.router import router as entity_router
    from context_lake.graph.router import router as graph_router
    from context_lake.integrations.router import router as integration_router
    from context_lake.relations.router import router as relation_router
    from context_lake.search.router import router as search_router
    from context_lake.provenance.router import router as provenance_router
    from context_lake.search.semantic_router import router as semantic_router

    # Auth endpoints are public (token + register)
    app.include_router(auth_router)
    # Protected routes require JWT authentication (APUI-02)
    app.include_router(blueprint_router, dependencies=[Depends(get_current_user)])
    app.include_router(entity_router, dependencies=[Depends(get_current_user)])
    app.include_router(search_router, dependencies=[Depends(get_current_user)])
    app.include_router(semantic_router, dependencies=[Depends(get_current_user)])
    app.include_router(relation_router, dependencies=[Depends(get_current_user)])
    app.include_router(integration_router, dependencies=[Depends(get_current_user)])
    app.include_router(graph_router, dependencies=[Depends(get_current_user)])
    app.include_router(provenance_router, dependencies=[Depends(get_current_user)])

    return app


app = create_app()
