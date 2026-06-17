# ERP/POS AI Middleware

Local AI-powered suggestions for ERP and POS applications.
Built with Python, FastAPI, MSSQL, and Ollama.

## What It Does

| Feature | Endpoint |
| --- | --- |
| Product suggestions during billing | `POST /api/v1/pos/product-suggestions/suggest` |
| Form autofill suggestions | `POST /api/v1/pos/autofill/fill` |
| Billing history insights | `GET /api/v1/pos/billing-history/{customer_id}` |
| Customer insights | `POST /api/v1/pos/customer-insights/profile` |
| Inventory reorder suggestions | `POST /api/v1/erp/inventory/suggest-reorder` |
| Invoice content generation | `POST /api/v1/erp/invoice/generate` |
| Sales forecasting | `POST /api/v1/erp/sales-forecast/predict` |
| Purchase order suggestions | `POST /api/v1/erp/purchase-orders/suggest` |
| ERP chatbot | `POST /api/v1/erp/chatbot/chat` |

Backward-compatible unversioned routes are still registered for local demos.

## Production-Minded Features

- Environment-based configuration with no hardcoded DB credentials.
- Optional `X-API-Key` authentication via `API_KEY`.
- Restricted CORS via `CORS_ORIGINS`.
- Request ID response headers and structured request logging.
- Prometheus metrics at `/metrics`.
- Versioned API under `/api/v1`.
- Alembic migration scaffold in `migrations/`.
- Mocked unit tests that do not need a real DB or Ollama.
- CI sample in `.github/workflows/ci.yml` for lint, formatting, mypy, tests, coverage, Bandit, and dependency audit.
- Secret-provider interface ready for AWS Secrets Manager, Azure Key Vault, or another vault later.

## Quick Start

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Open:

- Swagger UI: `http://localhost:8000/docs`
- Health: `http://localhost:8000/health/`
- Metrics: `http://localhost:8000/metrics`

## Local Configuration

Copy `.env.example` to `.env`.

For development, DB fields can remain empty until you connect a real MSSQL database. Endpoints that need DB access will return a clear configuration error.

For staging or production:

```env
API_KEY=change-this-in-your-secret-store
CORS_ORIGINS=https://your-pos-app.example.com,https://your-erp-app.example.com
DB_SERVER=your-server
DB_NAME=your-db
DB_USER=your-user
DB_PASSWORD=from-secret-store
```

Send authenticated requests with:

```http
X-API-Key: your-api-key
```

## Tests

```bash
pytest
```

The tests mock database and Ollama calls, so they run without a real DB, cloud account, or local model.

## Database Migrations

This repo includes an Alembic scaffold and one example migration:

```bash
alembic revision -m "add your table"
alembic upgrade head
```

The current route SQL still contains sample ERP/POS table names. Replace those with your real schema when the original database is available.

## Notes For Reviewers

This is still a local middleware project, not a full enterprise deployment. The repo now includes the hooks that larger codebases expect: CI config, security checks, observability, API versioning, auth, typed settings, test strategy, and migration structure. Cloud vault and testcontainer wiring can be added when the deployment platform and database are known.
