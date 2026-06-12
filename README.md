# ERP/POS AI Middleware

Local AI-powered suggestions for ERP and POS applications.
Built with **Python + FastAPI + Ollama** — runs 100% on-premise.

---

## ✅ Features

| Feature | Endpoint | App |
|---------|----------|-----|
| Smart product suggestions during billing | `POST /pos/suggest-products` | POS |
| Auto-fill form fields from past patterns | `POST /pos/autofill` | POS |
| Inventory reorder suggestions | `POST /erp/inventory-suggest` | ERP |
| Invoice content auto-generation | `POST /erp/generate-invoice` | ERP |
| Sales forecasting | `POST /erp/sales-forecast` | ERP |

---

## 🔒 Privacy

- All AI processing happens **locally** using Ollama
- Business data is **anonymized** before any AI processing
- Customer names, phone numbers, invoice IDs, exact amounts are **never sent to AI**
- No data ever leaves your server
- Works fully **offline** after initial model download

---

## 🚀 Quick Start

### 1. First Time Setup

```bash
# Double-click setup.bat OR run manually:
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

### 2. Install Ollama

Download from https://ollama.com and install.

Then pull a model:
```bash
ollama pull mistral       # 16GB RAM server (recommended)
ollama pull phi3          # 8GB RAM server (lightweight)
ollama pull llama3.2      # 32GB RAM server (best quality)
```

### 3. Configure Database

Edit `.env` with your MSSQL settings:
```env
DB_SERVER=YOUR_SERVER_NAME
DB_NAME=YOUR_DATABASE_NAME
DB_USER=YOUR_DB_USERNAME
DB_PASSWORD=YOUR_DB_PASSWORD
```

### 4. Start the Server

```bash
# Double-click start.bat OR:
venv\Scripts\activate
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### 5. Test It

Open browser → http://localhost:8000/docs

You'll see the Swagger UI — test all endpoints right there!

---

## 📁 Project Structure

```
erp-pos-ai/
├── app/
│   ├── main.py              ← FastAPI entry point
│   ├── config.py            ← Settings from .env
│   ├── database.py          ← MSSQL connection
│   ├── ollama_client.py     ← Local AI wrapper
│   ├── anonymizer.py        ← Data privacy layer
│   ├── routers/
│   │   ├── pos.py           ← POS endpoints
│   │   ├── erp.py           ← ERP endpoints
│   │   └── health.py        ← Health check
│   └── prompts/             ← AI prompt templates
├── tests/                   ← Unit tests
├── scripts/
│   └── export_training_data.py  ← Fine-tuning prep
├── aspnet-integration/
│   └── AIService.cs         ← Drop into your C# app
├── .env.example             ← Copy to .env
├── requirements.txt         ← Python dependencies
├── setup.bat                ← First time setup
└── start.bat                ← Start the server
```

---

## 🔗 ASP.NET Integration

Copy `aspnet-integration/AIService.cs` into your C# project.

Register in `Program.cs`:
```csharp
builder.Services.AddHttpClient<AIService>();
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

## ⚙️ TODO — Update for Your Schema

Search for `# TODO` comments in:
- `app/routers/pos.py` — update SQL table/column names
- `app/routers/erp.py` — update SQL table/column names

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
# Start server
uvicorn app.main:app --reload

# Run tests
pytest tests/ -v

# Check Ollama models
ollama list

# Test Ollama manually
ollama run mistral "Suggest reorder for low stock items"

# API docs
http://localhost:8000/docs

# Health check
http://localhost:8000/health
```

---

## 📋 System Requirements

| Component | Minimum | Recommended |
|-----------|---------|-------------|
| RAM | 8GB | 16GB |
| Storage | 10GB free | 20GB free |
| OS | Windows 10/11 | Windows Server 2019+ |
| Python | 3.11+ | 3.11+ |
| MSSQL ODBC | Driver 17 | Driver 17 |

---

*Built for Windows Server · Python 3.11 · FastAPI · Ollama · MSSQL*
