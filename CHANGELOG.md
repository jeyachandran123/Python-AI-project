# Changelog

All notable changes to this project are documented here.

Format follows [Keep a Changelog](https://keepachangelog.com/en/1.0.0/).
Versions follow [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [Unreleased]

### Added
- Validated development/testing/production configuration profiles with secure
  production startup checks and namespaced `APP_DEBUG` handling.
- Structured global API errors with request IDs, dedicated liveness/readiness
  probes, database async wrappers, and regression tests for failure paths.
- Lifecycle-managed Ollama HTTP connection pooling with bounded timeouts.
- `requirements-dev.txt` separating CI tooling from runtime dependencies.

### Changed
- Database connections/cursors now close deterministically, writes roll back on
  failure, MSSQL encryption/timeouts are configurable, and internal DB details
  are no longer returned to API clients.
- Product-suggestion orchestration moved from its router into a focused service.
- Request schemas now constrain IDs, ranges, collection sizes, and text lengths.
- Removed unused future-phase dependencies (Redis, JWT, RAG/vector, background
  jobs, document processing) from the runtime installation.

---

## [2.1.0] — 2026-06-17

### Added
- **Rate limiting** (`app/rate_limit.py`) — AI endpoints capped at 10 req/min,
  data endpoints at 60 req/min per IP, using `slowapi`.
- **`Dockerfile`** — multi-stage build, non-root user, HEALTHCHECK, seeds
  sample DB at build time.
- **`docker-compose.yml`** — full local stack: API + Ollama sidecar, model
  volume, log mount.
- **`CONTRIBUTING.md`** — step-by-step guide for adding features, PR checklist.
- **`CHANGELOG.md`** — this file.
- **`pyproject.toml`** — unified config for pytest (80% coverage gate), ruff,
  black, mypy, bandit replacing separate `pytest.ini`.
- **Test coverage 82%** — added tests for chatbot, sales forecast,
  purchase orders, invoice, autofill, customer insights, shared models,
  secrets provider (was 19 tests / 70%, now 57 tests / 82%).
- **`app/db/queries.py`** — all SQL centralised; every route file now imports
  named constants instead of writing SQL inline.
- **`app/secrets.py`** — `SecretProvider` protocol + `EnvironmentSecretProvider`;
  swap in AWS/Azure Key Vault post-POC.
- **`app/observability.py`** — `X-Request-ID` propagation, Prometheus metrics
  at `/metrics`, structured per-request logging.
- API versioning: all routes registered under `/api/v1/...` and unversioned
  for backward compatibility.
- `SecretStr` for `db_password` and `api_key` — secrets never appear in logs.

### Fixed
- Exception chaining (`raise X from e`) across all route files (B904).
- `zip()` strict parameter in MSSQL query result mapping (B905).
- mypy errors in `ollama_client.py` (Any return) and `database.py` (rowcount).
- Removed dead duplicate code: `app/routers/`, `middleware/`, `index.py`.
- Fixed broken endpoint paths in `aspnet-integration/AIService.cs`.

### Changed
- CORS: open `*` replaced with `CORS_ORIGINS` env var (defaults to `*` only
  when `DEBUG=True`).
- `app/config.py` uses `ConfigDict` (pydantic v2) instead of deprecated
  `class Config`.

---

## [2.0.0] — 2026-06-15

### Added
- Complete rewrite of module structure: feature-per-folder (`app/erp/*/`,
  `app/pos/*/`) replacing monolithic `app/routers/`.
- `app/auth.py` — `APIKeyHeader` authentication on all `/pos` and `/erp`
  endpoints; Swagger "Authorize" button.
- `app/database.py` — dual-backend: SQLite (sample DB, zero setup) and
  MSSQL, with automatic SQL dialect translation (TOP, GETDATE, DATEDIFF,
  DATEADD, ISNULL, MONTH, YEAR).
- `sample_db/` — SQLite schema, seed script with realistic demo data,
  pre-seeded `sample.db`; every endpoint returns real data with no external
  DB required.
- `alembic/` — migration scaffold; `alembic upgrade head` creates all 7
  tables on a real MSSQL instance.
- `app/anonymizer.py` — PII stripping before any data reaches Ollama.
- `app/logging_config.py` — loguru structured logging, rotating file handler.
- `.github/workflows/ci.yml` — lint (ruff), format (black), type-check
  (mypy), security scan (bandit), dependency audit (pip-audit), tests on
  Python 3.11 and 3.12.
- `README.md` rewritten to match actual structure, endpoints, and auth flow.
- `setup.bat` updated to include sample DB seeding step.

### Removed
- `app/routers/` (old monolithic router — replaced by feature folders).
- `middleware/` (old standalone prototype — superseded by `app/`).
- `index.py` (stray scratch file).

---

## [1.0.0] — 2026-05-01

### Added
- Initial prototype: monolithic FastAPI app with MSSQL-only backend.
- Ollama integration for local AI inference.
- Basic ERP endpoints: inventory, invoice, sales forecast, purchase orders,
  chatbot.
- Basic POS endpoints: product suggestions, autofill, billing history,
  customer insights.
- `aspnet-integration/AIService.cs` — C# helper for calling the middleware.
- `scripts/export_training_data.py` — fine-tuning data export.

---

[Unreleased]: https://github.com/jeyachandran123/Python-AI-project/compare/v2.1.0...HEAD
[2.1.0]: https://github.com/jeyachandran123/Python-AI-project/compare/v2.0.0...v2.1.0
[2.0.0]: https://github.com/jeyachandran123/Python-AI-project/compare/v1.0.0...v2.0.0
[1.0.0]: https://github.com/jeyachandran123/Python-AI-project/releases/tag/v1.0.0
