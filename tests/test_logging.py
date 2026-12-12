"""The server log must not collect users' personal data."""

import logging
from types import SimpleNamespace

import app.main  # noqa: F401  (configures logging)


def test_check_email_does_not_log_the_email(client, supabase, caplog):
    query = supabase.table.return_value.select.return_value.eq.return_value.limit.return_value
    query.execute.return_value = SimpleNamespace(data=[{"id": "secret-user-id"}])
    caplog.set_level(logging.DEBUG)

    client.post("/auth/check-email", json={"email": "ana@example.com"})

    assert "ana@example.com" not in caplog.text
    assert "secret-user-id" not in caplog.text


def test_http_client_does_not_log_request_urls():
    # httpx logs every request URL at INFO. PostgREST filters travel in the
    # query string (e.g. users?email=eq.ana@example.com), so those lines
    # would put e-mails and ids in the log.
    assert logging.getLogger("httpx").getEffectiveLevel() >= logging.WARNING
