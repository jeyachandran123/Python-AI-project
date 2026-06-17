# Complete Guide

## 1. Install

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

## 2. Configure

Local development can start with empty DB settings. Add real MSSQL values when the database is available.

Set `API_KEY` in staging or production. Clients must send the same value in the `X-API-Key` header.

## 3. Run

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Open `http://localhost:8000/docs`.

## 4. Main Endpoints

- `GET /api/v1/health/`
- `POST /api/v1/pos/product-suggestions/suggest`
- `POST /api/v1/pos/autofill/fill`
- `POST /api/v1/erp/inventory/suggest-reorder`
- `POST /api/v1/erp/invoice/generate`
- `POST /api/v1/erp/sales-forecast/predict`
- `POST /api/v1/erp/chatbot/chat`

## 5. Quality Checks

```bash
ruff check app tests
black --check app tests
mypy app
pytest
bandit -r app
pip-audit
```

The sample CI workflow runs these commands on every pull request.

## 6. Database

The SQL in route files uses sample table names. Replace those names when the real ERP/POS schema is available.

Use Alembic for new schema changes:

```bash
alembic revision -m "describe change"
alembic upgrade head
```

## 7. Observability

- Request logs include method, path, status, duration, and request ID.
- Responses include `X-Request-ID`.
- Prometheus metrics are exposed at `/metrics`.
