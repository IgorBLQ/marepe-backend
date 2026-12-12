"""Errors raised by Supabase must not reach the client.

Their messages can contain table names, constraints, SQL or other
internal details. The API answers with a generic message and keeps the
details in the server log.
"""

from types import SimpleNamespace

import pytest

from tests.conftest import USER_ID
from tests.test_auth_routes import AMBULANTE, PNG_BYTES

INTERNAL_DETAIL = 'duplicate key value violates unique constraint "vendedores_cpf_key"'


def failing(mock):
    mock.side_effect = Exception(INTERNAL_DETAIL)


def signup_ok(supabase):
    supabase.auth.sign_up.return_value = SimpleNamespace(user=SimpleNamespace(id=USER_ID))


def make_vendedor_insert_fail(supabase):
    signup_ok(supabase)
    failing(supabase.table.return_value.insert.return_value.execute)


def make_photo_upload_fail(supabase):
    signup_ok(supabase)
    failing(supabase.storage.from_.return_value.upload)


CASES = {
    "signup database error": (
        make_vendedor_insert_fail,
        lambda c, h: c.post("/auth/signup", data=AMBULANTE),
    ),
    "signup upload error": (
        make_photo_upload_fail,
        lambda c, h: c.post(
            "/auth/signup", data=AMBULANTE, files={"foto": ("me.png", PNG_BYTES, "image/png")}
        ),
    ),
    "forgot password": (
        lambda s: failing(s.auth.reset_password_for_email),
        lambda c, h: c.post("/auth/forgot-password", json={"email": "ana@example.com"}),
    ),
    "reset password": (
        lambda s: failing(s.auth.update_user),
        lambda c, h: c.post("/auth/reset-password", json={
            "access_token": "a", "refresh_token": "r", "new_password": "nova-senha-123",
        }),
    ),
    "resend signup": (
        lambda s: failing(s.auth.resend),
        lambda c, h: c.post("/auth/resend-signup", json={"email": "ana@example.com"}),
    ),
    "update status": (
        lambda s: failing(s.table.return_value.update.return_value.eq.return_value.execute),
        lambda c, h: c.put("/vendedor/status", json={"status": "online"}, headers=h),
    ),
    "save location": (
        lambda s: failing(s.table.return_value.insert.return_value.execute),
        lambda c, h: c.post(
            "/vendedor/location",
            json={"latitude": -8.0, "longitude": -34.9, "accuracy": 5},
            headers=h,
        ),
    ),
}


@pytest.mark.parametrize("arrange, request_", CASES.values(), ids=CASES.keys())
def test_supabase_error_details_are_not_returned(client, supabase, auth_headers, arrange, request_):
    arrange(supabase)

    response = request_(client, auth_headers)

    assert response.status_code >= 400
    assert "vendedores_cpf_key" not in response.text


@pytest.mark.parametrize("arrange, request_", CASES.values(), ids=CASES.keys())
def test_supabase_error_details_are_logged(
    client, supabase, auth_headers, caplog, arrange, request_
):
    arrange(supabase)

    request_(client, auth_headers)

    assert "vendedores_cpf_key" in caplog.text
