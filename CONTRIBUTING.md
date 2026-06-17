# Contributing to ERP/POS AI Middleware

Thank you for contributing! This document explains how to add new features,
run the quality checks locally, and submit a pull request.

---

## Getting Started

```bash
git clone https://github.com/jeyachandran123/Python-AI-project.git
cd Python-AI-project
python -m venv venv
source venv/bin/activate          # macOS/Linux
venv\Scripts\activate             # Windows
pip install -r requirements.txt
python sample_db/seed.py          # seed sample SQLite database
```

---

## Running the API Locally

```bash
uvicorn app.main:app --reload
# API → http://localhost:8000
# Docs → http://localhost:8000/docs  (click Authorize, enter your API_KEY)
```

Or with Docker:

```bash
docker compose up --build
docker compose exec ollama ollama pull mistral   # first time only
```

---

## Adding a New Feature

Every feature lives in its own folder. Follow this pattern:

```
app/
  erp/                       ← ERP features
    my_new_feature/
      __init__.py            ← empty
      routes.py              ← FastAPI router + endpoint logic
  pos/                       ← POS features
    my_new_feature/
      routes.py
```

**Step 1 — Create the folder and router**

```python
# app/erp/my_new_feature/routes.py
from fastapi import APIRouter, Request
from app.rate_limit import limiter, AI_RATE_LIMIT

router = APIRouter(prefix="/my-feature", tags=["ERP — My Feature"])

@router.post("/suggest")
@limiter.limit(AI_RATE_LIMIT)
async def my_suggest(request: Request):
    ...
```

**Step 2 — Add SQL queries to `app/db/queries.py`**

Never write SQL inline in route files. Add a named constant to
`app/db/queries.py` with a `# SCHEMA:` comment documenting the
table/column names it references.

**Step 3 — Register the router**

```python
# app/erp/router.py  (or app/pos/router.py)
from app.erp.my_new_feature.routes import router as my_feature_router
erp_router.include_router(my_feature_router)
```

**Step 4 — Write tests**

Create `tests/erp/test_my_new_feature.py`. Use the `client` and
`mock_ollama` fixtures from `tests/conftest.py`. Assert actual
response content, not just status codes.

```python
@pytest.mark.asyncio
async def test_my_feature_returns_suggestion(client, mock_ollama):
    response = await client.post("/erp/my-feature/suggest", json={...})
    assert response.status_code == 200
    assert response.json()["suggestion"] == "MOCKED_AI_RESPONSE"
```

---

## Quality Checks

All of these must pass before a pull request can be merged:

```bash
# Run tests with coverage (must reach 80%)
pytest

# Linting
ruff check app tests

# Formatting
black app tests alembic

# Type checking
mypy app --ignore-missing-imports

# Security scan
bandit -r app -ll
```

The CI pipeline (`.github/workflows/ci.yml`) runs all of these
automatically on every push and pull request.

---

## Adapting SQL to Your Real Database

All SQL lives in `app/db/queries.py`. When you connect a real MSSQL
database (`DB_TYPE=mssql` in `.env`), search for `# SCHEMA:` comments
and update the table/column names to match your schema. No changes
are needed in any route file.

---

## AI Prompts

Prompts are defined inline in each route function, close to the logic
that builds them. Keep prompts:

- Under 250 words
- Anonymized (use `app/anonymizer.py` helpers before including any data)
- Ending with a word count instruction (e.g. "Under 100 words.")

---

## Pull Request Checklist

- [ ] New feature follows the folder-per-feature structure
- [ ] SQL is in `app/db/queries.py`, not inline
- [ ] Rate limiting applied to AI endpoints
- [ ] Tests written and `pytest` passes at ≥ 80% coverage
- [ ] `ruff`, `black`, `mypy`, `bandit` all pass
- [ ] `CHANGELOG.md` updated under `[Unreleased]`
