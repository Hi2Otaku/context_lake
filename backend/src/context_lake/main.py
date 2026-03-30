from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI

from context_lake.exceptions import ProblemDetail, problem_detail_handler


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan: manage startup and shutdown resources."""
    # Import engine to ensure it is created on startup
    from context_lake.database import engine  # noqa: F401

    yield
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
    from context_lake.integrations.router import router as integration_router
    from context_lake.relations.router import router as relation_router
    from context_lake.search.router import router as search_router

    # Auth endpoints are public (token + register)
    app.include_router(auth_router)
    # Protected routes require JWT authentication (APUI-02)
    app.include_router(blueprint_router, dependencies=[Depends(get_current_user)])
    app.include_router(entity_router, dependencies=[Depends(get_current_user)])
    app.include_router(search_router, dependencies=[Depends(get_current_user)])
    app.include_router(relation_router, dependencies=[Depends(get_current_user)])
    app.include_router(integration_router, dependencies=[Depends(get_current_user)])

    return app


app = create_app()
