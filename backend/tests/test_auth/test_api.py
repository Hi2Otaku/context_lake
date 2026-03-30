"""Tests for JWT authentication endpoints and token validation."""

from datetime import datetime, timedelta, timezone

import httpx
import jwt
import pytest

from context_lake.config import settings


class TestRegister:
    """Tests for POST /api/v1/auth/register."""

    async def test_register_user(self, client: httpx.AsyncClient):
        """Register a new user returns 201 with user data."""
        response = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "newuser@example.com",
                "password": "securepassword123",
                "full_name": "New User",
            },
        )
        assert response.status_code == 201
        data = response.json()
        assert data["email"] == "newuser@example.com"
        assert data["full_name"] == "New User"
        assert data["is_active"] is True
        assert "id" in data
        assert "created_at" in data
        # Password should never appear in response
        assert "password" not in data
        assert "hashed_password" not in data

    async def test_register_duplicate_email(self, client: httpx.AsyncClient):
        """Registering with an existing email returns 409 Conflict."""
        user_data = {
            "email": "duplicate@example.com",
            "password": "securepassword123",
            "full_name": "First User",
        }
        # Register first time
        resp1 = await client.post("/api/v1/auth/register", json=user_data)
        assert resp1.status_code == 201

        # Register again with same email
        resp2 = await client.post("/api/v1/auth/register", json=user_data)
        assert resp2.status_code == 409


class TestLogin:
    """Tests for POST /api/v1/auth/token."""

    async def test_login_valid_credentials(self, client: httpx.AsyncClient):
        """Login with valid credentials returns access token."""
        # First register a user
        await client.post(
            "/api/v1/auth/register",
            json={
                "email": "loginuser@example.com",
                "password": "testpassword123",
            },
        )

        # Login with OAuth2 form data
        response = await client.post(
            "/api/v1/auth/token",
            data={
                "username": "loginuser@example.com",
                "password": "testpassword123",
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"

        # Verify the token is a valid JWT
        payload = jwt.decode(
            data["access_token"],
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
        )
        assert payload["sub"] == "loginuser@example.com"

    async def test_login_invalid_password(self, client: httpx.AsyncClient):
        """Login with wrong password returns 401."""
        # Register a user
        await client.post(
            "/api/v1/auth/register",
            json={
                "email": "wrongpw@example.com",
                "password": "correctpassword",
            },
        )

        response = await client.post(
            "/api/v1/auth/token",
            data={
                "username": "wrongpw@example.com",
                "password": "wrongpassword!",
            },
        )
        assert response.status_code == 401

    async def test_login_nonexistent_user(self, client: httpx.AsyncClient):
        """Login with unknown email returns 401."""
        response = await client.post(
            "/api/v1/auth/token",
            data={
                "username": "nobody@example.com",
                "password": "somepassword",
            },
        )
        assert response.status_code == 401


class TestProtectedEndpoints:
    """Tests for JWT token validation on protected endpoints."""

    async def test_protected_endpoint_no_token(self, client: httpx.AsyncClient):
        """Accessing a protected endpoint without a token returns 401."""
        response = await client.get("/api/v1/blueprints")
        assert response.status_code == 401

    async def test_protected_endpoint_valid_token(
        self, authenticated_client: httpx.AsyncClient
    ):
        """Accessing a protected endpoint with a valid token succeeds."""
        response = await authenticated_client.get("/api/v1/blueprints")
        assert response.status_code == 200

    async def test_protected_endpoint_expired_token(
        self, client: httpx.AsyncClient
    ):
        """Accessing a protected endpoint with an expired token returns 401."""
        # Create a token that expired 1 hour ago
        expired_payload = {
            "sub": "test@example.com",
            "exp": datetime.now(timezone.utc) - timedelta(hours=1),
        }
        expired_token = jwt.encode(
            expired_payload,
            settings.jwt_secret_key,
            algorithm=settings.jwt_algorithm,
        )

        response = await client.get(
            "/api/v1/blueprints",
            headers={"Authorization": f"Bearer {expired_token}"},
        )
        assert response.status_code == 401

    async def test_protected_endpoint_malformed_token(
        self, client: httpx.AsyncClient
    ):
        """Accessing a protected endpoint with a malformed token returns 401."""
        response = await client.get(
            "/api/v1/blueprints",
            headers={"Authorization": "Bearer not-a-valid-jwt-token"},
        )
        assert response.status_code == 401

    async def test_protected_endpoint_no_sub_claim(
        self, client: httpx.AsyncClient
    ):
        """Token without 'sub' claim returns 401."""
        token_no_sub = jwt.encode(
            {"exp": datetime.now(timezone.utc) + timedelta(hours=1)},
            settings.jwt_secret_key,
            algorithm=settings.jwt_algorithm,
        )
        response = await client.get(
            "/api/v1/blueprints",
            headers={"Authorization": f"Bearer {token_no_sub}"},
        )
        assert response.status_code == 401
