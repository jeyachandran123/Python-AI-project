# Architecture Notes

## Boundaries

- `app/main.py` wires the FastAPI application, middleware, metrics, and routers.
- `app/pos/` contains POS-focused features.
- `app/erp/` contains ERP-focused features.
- `app/database.py` owns MSSQL access.
- `app/ollama_client.py` owns local AI calls.
- `app/anonymizer.py` strips sensitive business data before AI prompts.

## Current Production Hooks

- Secrets: environment variables today, `SecretProvider` interface for a future vault.
- Auth: optional API key middleware. Set `API_KEY` outside local development.
- Observability: request logging, request IDs, and Prometheus metrics.
- Schema: Alembic scaffold with an example migration.
- Tests: mocked DB and Ollama calls.
- CI: GitHub Actions sample for lint/type/test/security checks.

## Next Step When Real DB Is Available

Replace sample SQL table and column names with the real schema, then add integration tests using a disposable test database.
