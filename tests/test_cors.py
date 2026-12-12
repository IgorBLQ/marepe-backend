from fastapi.testclient import TestClient

from app.main import create_app


def preflight(client, origin):
    return client.options("/auth/login", headers={
        "Origin": origin,
        "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "content-type",
    })


def test_credentials_are_not_shared_with_other_sites(client):
    # The API authenticates with a bearer token, not cookies, so browsers
    # never need to send credentials across origins.
    response = preflight(client, "https://evil.example")

    assert response.headers.get("access-control-allow-credentials") != "true"


def test_any_origin_is_allowed_when_cors_origins_is_not_set(monkeypatch):
    monkeypatch.delenv("CORS_ORIGINS", raising=False)
    client = TestClient(create_app())

    response = preflight(client, "http://localhost:8081")

    assert response.headers["access-control-allow-origin"] == "*"


def test_only_configured_origins_are_allowed(monkeypatch):
    monkeypatch.setenv("CORS_ORIGINS", "https://app.example, http://localhost:8081")
    client = TestClient(create_app())

    allowed = preflight(client, "http://localhost:8081")
    refused = preflight(client, "https://evil.example")

    assert allowed.headers["access-control-allow-origin"] == "http://localhost:8081"
    assert "access-control-allow-origin" not in refused.headers
