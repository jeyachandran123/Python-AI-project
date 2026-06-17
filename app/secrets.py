from typing import Protocol


class SecretProvider(Protocol):
    """Interface for future vault integrations."""

    def get_secret(self, name: str) -> str | None:
        ...


class EnvironmentSecretProvider:
    """Local/default provider.

    Production deployments can replace this with AWS Secrets Manager,
    Azure Key Vault, HashiCorp Vault, or another managed secret store.
    """

    def get_secret(self, name: str) -> str | None:
        import os

        return os.getenv(name)
