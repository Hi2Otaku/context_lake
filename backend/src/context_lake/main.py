from contextlib import asynccontextmanager

from fastapi import FastAPI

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

    from context_lake.blueprints.router import router as blueprint_router

    app.include_router(blueprint_router)

    return app


app = create_app()
