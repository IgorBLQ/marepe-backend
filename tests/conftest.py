"""Shared fixtures.

The tests never talk to a real Supabase project: every route receives a
MagicMock in place of the Supabase client, through FastAPI's dependency
overrides. Each test configures the mock with the answers it needs and then
checks the calls the API made.
"""

from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app.core.supabase_client import get_supabase_client
from app.main import create_app

USER_ID = "00000000-0000-0000-0000-000000000001"


@pytest.fixture
def supabase():
    """Mock of the Supabase client used by the routes."""
    return MagicMock(name="supabase")


@pytest.fixture
def client(supabase):
    """Test client for a fresh app whose routes use the mocked Supabase client."""
    app = create_app()
    app.dependency_overrides[get_supabase_client] = lambda: supabase
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def auth_headers(supabase):
    """Headers of a request made by a logged-in user whose id is USER_ID."""
    supabase.auth.get_user.return_value = SimpleNamespace(user=SimpleNamespace(id=USER_ID))
    return {"Authorization": "Bearer valid-token"}
