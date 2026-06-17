"""
Secret provider abstraction.

Today, all secrets (API_KEY, DB_PASSWORD, etc.) come from environment
variables / .env via pydantic-settings (see app/config.py). This module
defines the interface a future managed secret store would implement,
so swapping in AWS Secrets Manager, Azure Key Vault, or HashiCorp Vault
later is a drop-in change rather than a rewrite.

Usage once a real provider exists:

    from app.secrets import get_secret_provider

    provider = get_secret_provider()
    db_password = provider.get_secret("DB_PASSWORD")

For now, get_secret_provider() returns EnvironmentSecretProvider, which
simply reads os.environ — equivalent to what pydantic-settings already
does for app/config.py's Settings fields.
"""

from __future__ import annotations

import os
from functools import lru_cache
from typing import Protocol


class SecretProvider(Protocol):
    """Interface for retrieving secrets by name.

    Future implementations (AwsSecretsManagerProvider,
    AzureKeyVaultProvider, VaultSecretProvider, ...) should implement
    this same `get_secret` signature so calling code never needs to
    change when the backing store changes.
    """

    def get_secret(self, name: str) -> str | None: ...


class EnvironmentSecretProvider:
    """Default provider — reads secrets from environment variables.

    This is what's used in local development, CI, and any deployment
    that injects secrets via env vars (Docker secrets, Kubernetes
    secrets mounted as env vars, etc.).
    """

    def get_secret(self, name: str) -> str | None:
        return os.getenv(name)


@lru_cache
def get_secret_provider() -> SecretProvider:
    """Return the configured secret provider.

    Swap this to return an AWS/Azure/Vault-backed provider in
    production by checking a SECRET_PROVIDER env var, e.g.:

        provider_name = os.getenv("SECRET_PROVIDER", "env")
        if provider_name == "aws":
            return AwsSecretsManagerProvider()
        if provider_name == "azure":
            return AzureKeyVaultProvider()
        return EnvironmentSecretProvider()
    """
    return EnvironmentSecretProvider()
