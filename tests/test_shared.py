"""Tests for app/shared/models.py and app/secrets.py."""

from app.secrets import EnvironmentSecretProvider, get_secret_provider
from app.shared.models import AIResponse, DateRangeRequest, PaginationRequest

# ── shared/models ─────────────────────────────────────────────


def test_ai_response_defaults():
    r = AIResponse()
    assert r.source == "local-ai"
    assert r.model == "ollama"


def test_date_range_request_optional_fields():
    r = DateRangeRequest()
    assert r.start_date is None
    assert r.end_date is None

    r2 = DateRangeRequest(start_date="2026-01-01", end_date="2026-06-30")
    assert r2.start_date == "2026-01-01"
    assert r2.end_date == "2026-06-30"


def test_pagination_request_defaults():
    r = PaginationRequest()
    assert r.page == 1
    assert r.page_size == 20

    r2 = PaginationRequest(page=3, page_size=50)
    assert r2.page == 3
    assert r2.page_size == 50


# ── secrets ───────────────────────────────────────────────────


def test_environment_secret_provider_reads_env(monkeypatch):
    monkeypatch.setenv("TEST_SECRET_KEY", "super-secret-value")
    provider = EnvironmentSecretProvider()
    assert provider.get_secret("TEST_SECRET_KEY") == "super-secret-value"


def test_environment_secret_provider_returns_none_for_missing():
    provider = EnvironmentSecretProvider()
    assert provider.get_secret("DEFINITELY_NOT_SET_XYZ_ABC") is None


def test_get_secret_provider_returns_environment_provider():
    provider = get_secret_provider()
    assert isinstance(provider, EnvironmentSecretProvider)


def test_secret_provider_protocol_compliance():
    """EnvironmentSecretProvider satisfies the SecretProvider Protocol."""
    provider = EnvironmentSecretProvider()
    assert hasattr(provider, "get_secret")
    assert callable(provider.get_secret)
