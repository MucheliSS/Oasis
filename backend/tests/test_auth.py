"""
Tests for authentication — JWT creation, verification, login endpoint.

Uses the in-memory test fixtures from conftest. No external services needed.
"""

import time

import pytest
from httpx import AsyncClient

from app.auth import create_token, verify_token
from app.config import settings


# ── JWT Token Unit Tests ──────────────────────────────────────────

class TestJWT:
    def test_create_token(self):
        token = create_token("testuser")
        assert isinstance(token, str)
        assert len(token) > 20

    def test_verify_valid_token(self):
        token = create_token("testuser")
        payload = verify_token(token)
        assert payload is not None
        assert payload["sub"] == "testuser"

    def test_verify_invalid_token(self):
        payload = verify_token("not.a.valid.token")
        assert payload is None

    def test_verify_empty_token(self):
        payload = verify_token("")
        assert payload is None

    def test_websocket_ticket_has_a_separate_purpose(self):
        token = create_token("admin", expires_seconds=60, purpose="websocket")

        assert verify_token(token, expected_purpose="websocket") is not None
        assert verify_token(token, expected_purpose="session") is None

    def test_token_contains_exp(self):
        token = create_token("admin")
        payload = verify_token(token)
        assert "exp" in payload
        assert payload["exp"] > time.time()

    def test_token_contains_iat(self):
        token = create_token("admin")
        payload = verify_token(token)
        assert "iat" in payload
        assert payload["iat"] <= time.time()


# ── Login Endpoint Tests ──────────────────────────────────────────

class TestLoginEndpoint:
    async def test_login_auth_disabled(self, client: AsyncClient):
        """When auth is disabled, any credentials should work."""
        resp = await client.post(
            "/api/auth/login",
            json={"username": "anybody", "password": "anything"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert "token" in data
        assert data["username"] == "anybody"

    async def test_login_returns_valid_token(self, client: AsyncClient):
        resp = await client.post(
            "/api/auth/login",
            json={"username": "admin", "password": "admin"},
        )
        token = resp.json()["token"]
        payload = verify_token(token)
        assert payload is not None
        assert payload["sub"] == "admin"

    async def test_websocket_ticket_is_short_lived(self, auth_client: AsyncClient):
        resp = await auth_client.post("/api/auth/ws-ticket")

        assert resp.status_code == 200
        data = resp.json()
        payload = verify_token(data["token"], expected_purpose="websocket")
        assert payload is not None
        assert data["expires_in"] == 60
        assert payload["exp"] - payload["iat"] == 60

    async def test_websocket_ticket_cannot_authenticate_rest_requests(
        self,
        auth_client: AsyncClient,
        monkeypatch: pytest.MonkeyPatch,
    ):
        """A short-lived WebSocket ticket is not a dashboard session token."""
        # The auth_client fixture obtains its session token while authentication
        # is disabled. Enable enforcement before exercising the purpose boundary.
        monkeypatch.setattr(settings, "auth_enabled", True)
        ticket_response = await auth_client.post("/api/auth/ws-ticket")
        websocket_ticket = ticket_response.json()["token"]

        status_response = await auth_client.get(
            "/api/auth/status",
            headers={"Authorization": f"Bearer {websocket_ticket}"},
        )

        assert status_response.status_code == 200
        assert status_response.json()["authenticated"] is False


# ── Auth Status Endpoint Tests ────────────────────────────────────

class TestAuthStatus:
    async def test_auth_status_unauthenticated(self, client: AsyncClient):
        """Auth status should return when auth is disabled."""
        resp = await client.get("/api/auth/status")
        assert resp.status_code == 200
        data = resp.json()
        assert "auth_enabled" in data

    async def test_auth_status_authenticated(self, auth_client: AsyncClient):
        resp = await auth_client.get("/api/auth/status")
        assert resp.status_code == 200
        data = resp.json()
        assert "auth_enabled" in data
