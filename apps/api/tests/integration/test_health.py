import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from echopath import main
from echopath.core.config import get_settings


async def test_health_reports_database_and_redis(client: AsyncClient) -> None:
    response = await client.get("/api/v1/health")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["database"] == "ok"
    assert body["redis"] == "ok"
    assert response.headers["x-request-id"]


async def test_unknown_route_uses_error_format(client: AsyncClient) -> None:
    response = await client.get("/api/v1/does-not-exist")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


def _client(app: FastAPI) -> AsyncClient:
    transport = ASGITransport(app=app, raise_app_exceptions=False)
    return AsyncClient(transport=transport, base_url="http://test")


async def test_unexpected_errors_use_the_error_format() -> None:
    app = main.create_app()

    @app.get("/api/v1/boom")
    async def boom() -> None:
        raise RuntimeError("database exploded")

    async with _client(app) as http:
        response = await http.get("/api/v1/boom", headers={"x-request-id": "req-42"})

    assert response.status_code == 500
    error = response.json()["error"]
    assert error["code"] == "internal_error"
    assert "exploded" not in error["message"]
    assert error["details"] == {"request_id": "req-42"}
    assert response.headers["x-request-id"] == "req-42"


@pytest.mark.parametrize("sent", ["", "has spaces", "x" * 65, "line\nbreak"])
async def test_malformed_request_ids_are_replaced(client: AsyncClient, sent: str) -> None:
    response = await client.get("/api/v1/health", headers={"x-request-id": sent})

    assert response.headers["x-request-id"] != sent
    assert len(response.headers["x-request-id"]) == 32


async def test_api_docs_are_hidden_in_production(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(get_settings(), "app_env", "production")
    app = main.create_app()

    async with _client(app) as http:
        docs = await http.get("/api/v1/docs")
        schema = await http.get("/api/v1/openapi.json")

    assert (docs.status_code, schema.status_code) == (404, 404)
    assert app.openapi()["info"]["title"] == "EchoPath API"  # `echopath openapi` still works
