"""Neo4j async client singleton managing driver lifecycle and schema initialization."""

from __future__ import annotations

import logging

from neo4j import AsyncGraphDatabase, AsyncDriver

logger = logging.getLogger(__name__)


class Neo4jClient:
    """Singleton-style Neo4j async driver manager.

    All methods are classmethods — no instantiation needed.
    """

    _driver: AsyncDriver | None = None

    @classmethod
    async def connect(cls, uri: str, user: str, password: str) -> None:
        """Create the async driver, verify connectivity, and initialize schema."""
        cls._driver = AsyncGraphDatabase.driver(
            uri, auth=(user, password), max_connection_pool_size=50
        )
        await cls._driver.verify_connectivity()
        await cls._init_schema()
        logger.info("Neo4j driver connected to %s", uri)

    @classmethod
    async def close(cls) -> None:
        """Close the driver and release resources."""
        if cls._driver is not None:
            await cls._driver.close()
            cls._driver = None
            logger.info("Neo4j driver closed")

    @classmethod
    def is_connected(cls) -> bool:
        """Return True if the driver is initialized."""
        return cls._driver is not None

    @classmethod
    def get_driver(cls) -> AsyncDriver | None:
        """Return the current driver instance (may be None)."""
        return cls._driver

    @classmethod
    async def _init_schema(cls) -> None:
        """Create uniqueness constraints and indexes if they do not exist."""
        assert cls._driver is not None
        async with cls._driver.session() as session:
            await session.run(
                "CREATE CONSTRAINT entity_pg_id IF NOT EXISTS "
                "FOR (e:Entity) REQUIRE e.pg_id IS UNIQUE"
            )
            await session.run(
                "CREATE INDEX entity_identifier IF NOT EXISTS "
                "FOR (e:Entity) ON (e.identifier)"
            )
            await session.run(
                "CREATE INDEX entity_blueprint_id IF NOT EXISTS "
                "FOR (e:Entity) ON (e.blueprint_id)"
            )
        logger.info("Neo4j schema constraints and indexes ensured")
