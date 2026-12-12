from types import SimpleNamespace

import pytest

from app.services import vendedor_service
from tests.conftest import USER_ID

# --- PUT /vendedor/status -------------------------------------------------------


@pytest.mark.parametrize("status", ["online", "offline", "paused"])
def test_update_status_saves_presence(client, supabase, auth_headers, status):
    update = supabase.table.return_value.update
    update.return_value.eq.return_value.execute.return_value = SimpleNamespace(
        data=[{"vendor_id": USER_ID}]
    )

    response = client.put("/vendedor/status", json={"status": status}, headers=auth_headers)

    assert response.status_code == 200
    assert response.json()["user_id"] == USER_ID
    assert response.json()["status"] == status
    supabase.table.assert_called_once_with("vendor_presence")
    saved = update.call_args.args[0]
    assert saved["status"] == status
    assert "last_seen_at" in saved
    update.return_value.eq.assert_called_once_with("vendor_id", USER_ID)


def test_update_status_returns_the_saved_last_seen_at(client, supabase, auth_headers, monkeypatch):
    clock = iter(["2026-12-01T12:00:00+00:00", "2026-12-01T12:00:01+00:00"])
    monkeypatch.setattr(vendedor_service, "now_utc", lambda: next(clock))
    update = supabase.table.return_value.update
    update.return_value.eq.return_value.execute.return_value = SimpleNamespace(
        data=[{"vendor_id": USER_ID}]
    )

    response = client.put("/vendedor/status", json={"status": "online"}, headers=auth_headers)

    saved = update.call_args.args[0]
    assert response.json()["last_seen_at"] == saved["last_seen_at"]


def test_update_status_rejects_unknown_status(client, supabase, auth_headers):
    response = client.put("/vendedor/status", json={"status": "busy"}, headers=auth_headers)

    assert response.status_code == 422
    supabase.table.assert_not_called()


def test_update_status_of_unknown_vendor_returns_404(client, supabase, auth_headers):
    update = supabase.table.return_value.update
    update.return_value.eq.return_value.execute.return_value = SimpleNamespace(data=[])

    response = client.put("/vendedor/status", json={"status": "online"}, headers=auth_headers)

    assert response.status_code == 404
    assert response.json() == {"detail": "Vendedor não encontrado"}


# --- POST /vendedor/location ----------------------------------------------------

LOCATION = {"latitude": -8.0476, "longitude": -34.877, "accuracy": 10.5}


def test_save_location_stores_point_and_marks_vendor_online(client, supabase, auth_headers):
    table = supabase.table.return_value
    table.insert.return_value.execute.return_value = SimpleNamespace(data=[{"id": 1}])

    response = client.post("/vendedor/location", json=LOCATION, headers=auth_headers)

    assert response.status_code == 200
    assert response.json() == {**LOCATION, "user_id": USER_ID, "message": "Localização salva com sucesso"}
    supabase.table.assert_any_call("vendor_locations")
    supabase.table.assert_any_call("vendor_presence")
    table.insert.assert_called_once_with({
        "vendor_id": USER_ID,
        "location": "SRID=4326;POINT(-34.877 -8.0476)",
        "accuracy": 10.5,
        "latitude": -8.0476,
        "longitude": -34.877,
    })
    presence = table.upsert.call_args.args[0]
    assert presence["vendor_id"] == USER_ID
    assert presence["status"] == "online"


@pytest.mark.parametrize("missing", ["latitude", "longitude", "accuracy"])
def test_save_location_requires_all_fields(client, supabase, auth_headers, missing):
    body = {k: v for k, v in LOCATION.items() if k != missing}

    response = client.post("/vendedor/location", json=body, headers=auth_headers)

    assert response.status_code == 422
    supabase.table.assert_not_called()


def test_save_location_requires_login(client, supabase):
    response = client.post("/vendedor/location", json=LOCATION)

    assert response.status_code == 401
    supabase.table.assert_not_called()


# --- GET /vendedor/vendedor-location --------------------------------------------


def test_nearby_vendors_calls_rpc_with_default_radius(client, supabase):
    supabase.rpc.return_value.execute.return_value = SimpleNamespace(data=[])

    response = client.get("/vendedor/vendedor-location", params={"lat": -8.05, "lng": -34.88})

    assert response.status_code == 200
    assert response.json() == []
    supabase.rpc.assert_called_once_with(
        "nearby_vendors", {"lat": -8.05, "lng": -34.88, "radius": 1000}
    )


def test_nearby_vendors_converts_geojson_points(client, supabase):
    supabase.rpc.return_value.execute.return_value = SimpleNamespace(data=[
        {
            "vendor_id": "v1",
            "status": "online",
            "location": {"type": "Point", "coordinates": [-34.88, -8.05]},
            "last_seen_at": "2026-12-01T12:00:00+00:00",
            "created_at": None,
        },
        {"vendor_id": "v2", "status": "online", "location": None},
    ])

    response = client.get(
        "/vendedor/vendedor-location", params={"lat": -8.05, "lng": -34.88, "radius": 500}
    )

    assert response.status_code == 200
    vendors = response.json()
    assert [v["vendor_id"] for v in vendors] == ["v1"]
    assert vendors[0]["latitude"] == -8.05
    assert vendors[0]["longitude"] == -34.88


@pytest.mark.parametrize("params", [
    {"lat": 91, "lng": 0},
    {"lat": 0, "lng": -181},
    {"lat": 0, "lng": 0, "radius": 0},
    {"lng": 0},
])
def test_nearby_vendors_validates_query(client, supabase, params):
    response = client.get("/vendedor/vendedor-location", params=params)

    assert response.status_code == 422
    supabase.rpc.assert_not_called()
