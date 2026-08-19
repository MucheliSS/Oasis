"""
Tests for the health endpoint and basic server responses.
"""

from unittest.mock import AsyncMock

from httpx import AsyncClient


class TestHealth:
    async def test_liveness_endpoint(self, client: AsyncClient):
        resp = await client.get("/api/live")
        assert resp.status_code == 200
        assert resp.json()["live"] is True

    async def test_health_endpoint(self, client: AsyncClient):
        resp = await client.get("/api/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["healthy"] is True
        assert data["services"] == {
            "api": "ok",
            "database": "ok",
            "redis": "ok",
        }

    async def test_readiness_returns_503_when_redis_is_unavailable(
        self,
        client: AsyncClient,
        fake_redis,
        monkeypatch,
    ):
        monkeypatch.setattr(
            fake_redis,
            "ping",
            AsyncMock(side_effect=ConnectionError("Redis unavailable")),
        )

        resp = await client.get("/api/health")

        assert resp.status_code == 503
        assert resp.json() == {
            "healthy": False,
            "services": {"api": "ok", "database": "ok", "redis": "error"},
        }

    async def test_unknown_route_returns_not_found(self, client: AsyncClient):
        resp = await client.get("/api/nonexistent-endpoint-xyz")
        assert resp.status_code in (404, 405)

    async def test_json_content_type(self, client: AsyncClient):
        resp = await client.get("/api/studies")
        assert "application/json" in resp.headers.get("content-type", "")

    async def test_widget_endpoint_accessible(self, client: AsyncClient):
        """Public widget endpoint should not require auth."""
        resp = await client.get("/api/widget/any-key-here")
        assert resp.status_code == 404  # Not found, but not 401/403

    async def test_health_no_auth_required(self, client: AsyncClient):
        """Health check should work without auth."""
        resp = await client.get("/api/health")
        assert resp.status_code == 200
