# ERP/POS AI Middleware

Local AI-powered suggestions for ERP and POS applications.
Built with **Python + FastAPI + Ollama** — runs 100% on-premise.

---

## ✅ Features

| Feature | Endpoint | App |
|---------|----------|-----|
| Smart product suggestions during billing | `POST /pos/product-suggestions/suggest` | POS |
| Auto-fill form fields from past patterns | `POST /pos/autofill/fill` | POS |
| Billing history | `GET /pos/billing-history/{customer_id}` | POS |
| Billing history AI summary | `POST /pos/billing-history/summarise` | POS |
| Customer profile / segment analysis | `POST /pos/customer-insights/profile`, `/segment-analysis` | POS |
| Low stock items | `GET /erp/inventory/low-stock` | ERP |
| Inventory reorder suggestions | `POST /erp/inventory/suggest-reorder` | ERP |
| Invoice content generation | `POST /erp/invoice/generate` | ERP |
| Invoice payment terms suggestion | `POST /erp/invoice/suggest-terms` | ERP |
| Sales forecasting | `POST /erp/sales-forecast/predict` | ERP |
| Sales trends | `GET /erp/sales-forecast/trends` | ERP |
| Purchase order suggestions | `GET /erp/purchase-orders/`, `POST /erp/purchase-orders/suggest` | ERP |
| ERP chatbot | `POST /erp/chatbot/chat` | ERP |

Full interactive list with request/response schemas: http://localhost:8000/docs

---

## 🔑 Authentication

Every `/pos/*` and `/erp/*` endpoint requires an `X-API-Key` header
matching the `API_KEY` value in `.env`:

```bash
curl http://localhost:8000/erp/inventory/low-stock \
  -H "X-API-Key: change-me-dev-key"
```

`/health/*` and `/` remain public for load balancer / uptime checks.
Set `AUTH_ENABLED=False` in `.env` to disable this during local
development only.

---

## 🔒 Privacy & Security

- All AI processing happens **locally** using Ollama
- Business data is **anonymized** before any AI processing
- Customer names, phone numbers, invoice IDs, exact amounts are **never sent to AI**
- No data ever leaves your server
- Works fully **offline** after initial model download
- All `/pos` and `/erp` endpoints require an `X-API-Key` header (see "Authentication" section below)

---

## 🚀 Quick Start

### 1. First Time Setup

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
source .venv/bin/activate       # macOS/Linux
pip install -r requirements-dev.txt
copy .env.example .env          # Windows
cp .env.example .env            # macOS/Linux
```

Use `requirements.txt` instead for a runtime-only production installation.
`requirements-dev.txt` includes the test, lint, type-check, security, and audit
tools used by CI.

The defaults in `.env.example` work out of the box — no database setup
required (see step 3).

### 2. Install Ollama

Download from https://ollama.com and install.

Then pull a model:
```bash
ollama pull mistral       # 16GB RAM server (recommended)
ollama pull phi3          # 8GB RAM server (lightweight)
ollama pull llama3.2      # 32GB RAM server (best quality)
```

The API and its tests run fine without Ollama installed — only the
`/suggest`, `/summarise`, etc. AI endpoints require it at runtime.

### 3. Database — Sample DB or Your Own MSSQL

**Option A — Sample database (default, zero setup):**

```bash
python sample_db/seed.py
```

This creates `sample_db/sample.db`, a small SQLite database pre-loaded
with demo customers, products, inventory, orders, and purchase orders —
enough for every endpoint to return real data immediately. `DB_TYPE=sqlite`
is the default in `.env.example`, so no further configuration is needed.

**Option B — Your own MSSQL database:**

1. Set `DB_TYPE=mssql` in `.env` and fill in `DB_SERVER`, `DB_NAME`,
   `DB_USER`, `DB_PASSWORD`.
2. Create the schema (matches `sample_db/schema.sql`) by running:
   ```bash
   alembic upgrade head
   ```
3. Update the SQL in `app/erp/*/routes.py` and `app/pos/*/routes.py` if
   your table/column names differ (`# TODO` comments mark these spots).

### 4. Configure Authentication

`.env.example` ships with a placeholder `API_KEY=change-me-dev-key`.
Generate a real one for anything beyond local testing:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Put the result in `.env` as `API_KEY=...`, then send it on every request
to `/pos/*` and `/erp/*` as the `X-API-Key` header. Set `AUTH_ENABLED=False`
to disable this during local development.

### 5. Start the Server

Configuration profiles are selected with `APP_ENV=development`, `testing`, or
`production`. `APP_DEBUG` controls local debug behavior without colliding with
generic system `DEBUG` variables. Production startup fails fast unless auth is
enabled, the API key is at least 32 characters, CORS origins are explicit, and
complete MSSQL credentials are supplied. Ollama and database connection
timeouts can be tuned with the values documented in `.env.example`.

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### 6. Test It

Open browser → http://localhost:8000/docs

You'll see the Swagger UI. Click **Authorize** and enter your API key to
test the protected endpoints.

---

## 📁 Project Structure

```
erp-pos-ai/
├── app/
│   ├── main.py              ← FastAPI entry point
│   ├── config.py            ← Settings from .env
│   ├── database.py          ← DB layer (sqlite sample DB or MSSQL)
│   ├── auth.py               ← API key authentication
│   ├── logging_config.py     ← loguru setup
│   ├── ollama_client.py      ← Local AI wrapper
│   ├── anonymizer.py         ← Data privacy layer
│   ├── pos/                  ← POS feature routers (product suggestions,
│   │                            autofill, billing history, customer insights)
│   ├── erp/                  ← ERP feature routers (inventory, invoice,
│   │                            sales forecast, purchase orders, chatbot)
│   ├── health/                ← Health check endpoints
│   ├── shared/                ← Shared response/exception helpers
│   └── prompts/               ← AI prompt templates
├── sample_db/
│   ├── schema.sql            ← Sample database schema (SQLite)
│   ├── seed.py                ← Populates sample_db/sample.db with demo data
│   └── sample.db              ← Ready-to-use sample database
├── alembic/                   ← Database migrations (for MSSQL production setup)
├── tests/                      ← Unit tests (mocked AI, sample DB)
├── .github/workflows/ci.yml    ← Lint, type-check, test, security scan on every push
├── scripts/
│   └── export_training_data.py  ← Fine-tuning prep
├── aspnet-integration/
│   └── AIService.cs           ← Drop into your C# app
├── .env.example                ← Copy to .env
├── requirements.txt             ← Runtime dependencies
├── requirements-dev.txt         ← Test and quality tooling
├── pytest.ini                   ← Test configuration
└── alembic.ini                  ← Migration configuration
```

---

## 🔗 ASP.NET Integration

Copy `aspnet-integration/AIService.cs` into your C# project.

Register in `Program.cs`, passing the same API key configured in this
middleware's `.env` (`API_KEY=...`):
```csharp
builder.Services.AddHttpClient<AIService>();
builder.Services.AddScoped<AIService>(sp =>
    new AIService(
        sp.GetRequiredService<HttpClient>(),
        apiKey: builder.Configuration["AIMiddleware:ApiKey"],
        baseUrl: builder.Configuration["AIMiddleware:BaseUrl"] ?? "http://localhost:8000"));
```

Use in controllers:
```csharp
// POS — suggest products
var suggestions = await _ai.GetProductSuggestions(customerId, cartItems);

// ERP — inventory reorder
var reorders = await _ai.GetInventorySuggestions(threshold: 20);

// ERP — generate invoice
var invoiceContent = await _ai.GenerateInvoiceContent(orderId);
```

---

## ⚙️ Adapting to Your Own Schema

The sample SQLite database (`sample_db/`) lets every endpoint run
out of the box. To point this at your real MSSQL database:

1. Set `DB_TYPE=mssql` in `.env` and fill in the connection settings.
2. Run `alembic upgrade head` to create the schema (or adapt the
   migration in `alembic/versions/` to match your existing tables).
3. If your table/column names differ from `sample_db/schema.sql`,
   search for `# TODO` comments in:
   - `app/erp/*/routes.py`
   - `app/pos/*/routes.py`

   and update the SQL accordingly. The query/execute helpers in
   `app/database.py` work identically against SQLite and MSSQL, so no
   other code changes are needed.

---

## 🧠 Fine-Tuning (After POC Approval)

After your POC is approved, create a custom AI model trained on your business data:

```bash
# Export training data from your MSSQL
python scripts/export_training_data.py

# Build your custom model
ollama create company-erp-ai -f ./Modelfile

# Update .env to use your model
OLLAMA_MODEL=company-erp-ai
```

---

## 🔑 Key Commands

```bash
# Seed / reset the sample database
python sample_db/seed.py

# Start server
uvicorn app.main:app --reload

# Run tests
pytest -v

# Lint, format, type-check
ruff check app tests
black --check app tests alembic
mypy app

# Security scan
bandit -r app -ll

# Run database migrations (MSSQL production setup)
alembic upgrade head

# Check Ollama models
ollama list

# Test Ollama manually
ollama run mistral "Suggest reorder for low stock items"

# API docs
http://localhost:8000/docs

# Dependency health summary (always returns a report)
curl http://localhost:8000/health/

# Load-balancer style probes
curl http://localhost:8000/health/live
curl http://localhost:8000/health/ready

# Example authenticated request
curl http://localhost:8000/erp/inventory/low-stock?threshold=20 \
  -H "X-API-Key: change-me-dev-key"
```

---

## 📋 System Requirements

| Component | Minimum | Recommended |
|-----------|---------|-------------|
| RAM | 8GB | 16GB |
| Storage | 10GB free | 20GB free |
| OS | Windows / macOS / Linux | Windows Server 2019+ |
| Python | 3.11+ | 3.12 |
| MSSQL ODBC | Not required (sample DB uses SQLite) | Driver 17 — only if `DB_TYPE=mssql` |

---

*Built with Python · FastAPI · Ollama · SQLite (sample) / MSSQL (production)*
