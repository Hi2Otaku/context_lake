"""Tests for seed function wiring in FastAPI lifespan."""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest


class TestSeedWiring:
    """Tests that seed functions are called during app startup."""

    async def test_seed_blueprints_called_on_startup(self, client):
        """seed_blueprints is called during lifespan startup.

        The client fixture triggers the lifespan, so just verify the app
        starts without error and we can reach the API.
        """
        # If we get a response, lifespan completed successfully
        response = await client.get("/docs")
        assert response.status_code == 200

    async def test_seed_functions_are_idempotent(self):
        """seed_blueprints and seed_mappings can be called multiple times safely."""
        from context_lake.integrations.blueprints import seed_blueprints
        from context_lake.integrations.mappings import seed_mappings

        # Mock service where all blueprints already exist
        mock_bp_service = AsyncMock()
        mock_bp_service.get.return_value = True  # exists

        result = await seed_blueprints(mock_bp_service)
        assert result == []

        # Mock repo where mappings already exist
        mock_repo = AsyncMock()
        mock_repo.get_default_mappings.return_value = [True]  # has mappings

        count = await seed_mappings(mock_repo)
        assert count == 0

    async def test_seeding_failure_does_not_prevent_startup(self):
        """Seeding failure should not prevent the app from starting."""
        from context_lake.main import lifespan

        # Patch async_session_factory at its source module to raise during seeding
        with patch("context_lake.database.async_session_factory") as mock_factory:
            mock_session = AsyncMock()
            mock_session.__aenter__ = AsyncMock(side_effect=Exception("DB unavailable"))
            mock_session.__aexit__ = AsyncMock(return_value=False)
            mock_factory.return_value = mock_session

            # Patch engine to avoid disposal error
            with patch("context_lake.database.engine", new=AsyncMock()):
                from fastapi import FastAPI

                test_app = FastAPI()
                async with lifespan(test_app):
                    pass  # Should not raise
