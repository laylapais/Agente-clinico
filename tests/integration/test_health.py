from unittest.mock import AsyncMock, patch

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


class TestHealthEndpoint:
    async def test_health_returns_200(self) -> None:
        with (
            patch("app.api.v1.endpoints.health.get_engine") as mock_engine,
            patch("app.api.v1.endpoints.health.get_redis_client") as mock_redis,
        ):
            mock_conn = AsyncMock()
            mock_conn.__aenter__ = AsyncMock(return_value=mock_conn)
            mock_conn.__aexit__ = AsyncMock(return_value=False)
            mock_conn.execute = AsyncMock()
            mock_engine.return_value.connect.return_value = mock_conn
            mock_redis.return_value.ping = AsyncMock()

            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
                response = await client.get("/api/v1/health")

        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert "version" in data

    async def test_health_degraded_when_db_down(self) -> None:
        with (
            patch("app.api.v1.endpoints.health.get_engine") as mock_engine,
            patch("app.api.v1.endpoints.health.get_redis_client") as mock_redis,
        ):
            mock_engine.return_value.connect.side_effect = Exception("DB connection failed")
            mock_redis.return_value.ping = AsyncMock()

            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
                response = await client.get("/api/v1/health")

        assert response.status_code == 200
        data = response.json()
        assert data["database"] == "unavailable"

    async def test_health_has_version_field(self) -> None:
        with (
            patch("app.api.v1.endpoints.health.get_engine") as mock_engine,
            patch("app.api.v1.endpoints.health.get_redis_client") as mock_redis,
        ):
            mock_conn = AsyncMock()
            mock_conn.__aenter__ = AsyncMock(return_value=mock_conn)
            mock_conn.__aexit__ = AsyncMock(return_value=False)
            mock_conn.execute = AsyncMock()
            mock_engine.return_value.connect.return_value = mock_conn
            mock_redis.return_value.ping = AsyncMock()

            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
                response = await client.get("/api/v1/health")

        assert response.json()["version"] is not None
