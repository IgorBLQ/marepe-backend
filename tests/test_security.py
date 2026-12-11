from types import SimpleNamespace

import pytest

from app.core import supabase_client as supabase_client_module

PROTECTED_ROUTE = "/vendedor/status"
BODY = {"status": "online"}


def test_request_without_token_is_rejected(client, supabase):
    response = client.put(PROTECTED_ROUTE, json=BODY)

    assert response.status_code == 401
    supabase.auth.get_user.assert_not_called()


def test_token_is_checked_with_supabase(client, supabase, auth_headers):
    client.put(PROTECTED_ROUTE, json=BODY, headers=auth_headers)

    supabase.auth.get_user.assert_called_once_with("valid-token")


def test_token_without_user_is_rejected(client, supabase):
    supabase.auth.get_user.return_value = SimpleNamespace(user=None)

    response = client.put(PROTECTED_ROUTE, json=BODY, headers={"Authorization": "Bearer x"})

    assert response.status_code == 401


def test_token_refused_by_supabase_is_rejected(client, supabase):
    supabase.auth.get_user.side_effect = Exception("invalid JWT")

    response = client.put(PROTECTED_ROUTE, json=BODY, headers={"Authorization": "Bearer x"})

    assert response.status_code == 401
    assert response.json() == {"detail": "Falha na autenticação"}


@pytest.mark.parametrize("url, key", [(None, "key"), ("https://x.supabase.co", None), (None, None)])
def test_client_factory_requires_url_and_key(monkeypatch, url, key):
    monkeypatch.setattr(supabase_client_module, "url", url)
    monkeypatch.setattr(supabase_client_module, "key", key)

    with pytest.raises(ValueError):
        supabase_client_module.get_supabase_client()


def test_client_factory_uses_url_and_key_from_environment(monkeypatch):
    calls = []
    monkeypatch.setattr(supabase_client_module, "url", "https://x.supabase.co")
    monkeypatch.setattr(supabase_client_module, "key", "the-key")
    monkeypatch.setattr(
        supabase_client_module, "create_client", lambda *args: calls.append(args) or "client"
    )

    assert supabase_client_module.get_supabase_client() == "client"
    assert calls == [("https://x.supabase.co", "the-key")]
