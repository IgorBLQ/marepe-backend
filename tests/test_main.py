def test_root_says_the_api_is_running(client):
    response = client.get("/")

    assert response.status_code == 200
    assert response.json() == {"msg": "API funcionando"}


def test_app_exposes_auth_and_vendedor_routes(client):
    paths = client.get("/openapi.json").json()["paths"]

    assert "/auth/login" in paths
    assert "/auth/signup" in paths
    assert "/vendedor/status" in paths
    assert "/vendedor/location" in paths
