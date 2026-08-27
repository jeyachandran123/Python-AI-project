# ERP & POS AI Integration — Complete Project Guide

> **Historical guide:** This document includes prototype examples and is not
> the authoritative setup or API reference. Use `README.md`, `.env.example`,
> and the live `/docs` OpenAPI page for the current v2.1 application.

## Project Overview
- **Goal:** Add AI-powered suggestions to existing C# ASP.NET ERP & POS apps
- **AI Engine:** Ollama (runs locally on Windows server — free, private)
- **Middleware:** Python + FastAPI (you build this)
- **Database:** MSSQL (existing)
- **IDE:** VS Code

---

## Project Folder Structure

```
erp-pos-ai/
│
├── middleware/               ← You build this (Python FastAPI)
│   ├── main.py               ← App entry point
│   ├── requirements.txt      ← Python dependencies
│   ├── .env                  ← Config (DB connection, Ollama URL)
│   ├── config.py             ← Load environment variables
│   │
│   ├── database/
│   │   ├── __init__.py
│   │   └── connection.py     ← MSSQL connection
│   │
│   ├── routes/
│   │   ├── __init__.py
│   │   ├── pos.py            ← POS endpoints
│   │   └── erp.py            ← ERP endpoints
│   │
│   ├── services/
│   │   ├── __init__.py
│   │   ├── ollama.py         ← Ollama API calls
│   │   ├── anonymizer.py     ← Strip sensitive data
│   │   └── cache.py          ← Cache AI responses in MSSQL
│   │
│   └── prompts/
│       ├── pos_prompts.py    ← POS prompt templates
│       └── erp_prompts.py    ← ERP prompt templates
│
└── docs/
    └── COMPLETE_GUIDE.md     ← This file
```

---

## Phase 1 — Environment Setup

### Step 1: Install Python (if not installed)
1. Go to https://python.org/downloads
2. Download Python 3.11+
3. During install — CHECK "Add Python to PATH"
4. Verify: open terminal → `python --version`

### Step 2: Install VS Code Extensions
Open VS Code → Extensions (Ctrl+Shift+X) → install:
- **Python** (Microsoft)
- **Pylance** (Microsoft)
- **REST Client** (Huachao Mao) ← test your APIs easily

### Step 3: Install Ollama on Windows
```bash
# Option 1 — winget (recommended)
winget install Ollama.Ollama

# Option 2 — download installer
# Go to https://ollama.com → Download for Windows → run .exe
```

After install, Ollama runs as a Windows background service automatically.

### Step 4: Pull AI Model
Open terminal and run:
```bash
# Check your server RAM first:
# 8GB  RAM → use phi3     (2.3GB)
# 16GB RAM → use mistral  (4.1GB) ← recommended
# 32GB RAM → use llama3.2 (2.0GB)

ollama pull mistral
```

Wait for download to complete (one-time only).

### Step 5: Test Ollama is Working
```bash
ollama run mistral "You are an ERP assistant. Stock is 20 units, monthly sales 100 units. Should I reorder?"
```
You should see an AI response in the terminal. If yes — Ollama is working!

---

## Phase 2 — Build the Python FastAPI Middleware

### Step 1: Create Project & Virtual Environment
```bash
# Create project folder
mkdir erp-pos-ai
cd erp-pos-ai
mkdir middleware
cd middleware

# Create virtual environment (keeps dependencies isolated)
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate

# You should see (venv) in your terminal now
```

### Step 2: Install Dependencies
```bash
pip install fastapi uvicorn pyodbc python-dotenv httpx
```

What each does:
- `fastapi` — web framework (like Express for Python)
- `uvicorn` — server to run FastAPI (like nodemon)
- `pyodbc` — connect to MSSQL from Python
- `python-dotenv` — load .env config file
- `httpx` — make HTTP calls to Ollama

Save them:
```bash
pip freeze > requirements.txt
```

### Step 3: Create .env File
```env
# Ollama
OLLAMA_URL=http://localhost:11434
OLLAMA_MODEL=mistral

# MSSQL Database
DB_SERVER=YOUR_SERVER_NAME
DB_NAME=YOUR_DATABASE_NAME
DB_USER=YOUR_USERNAME
DB_PASSWORD=YOUR_PASSWORD

# App
APP_PORT=8000
```

---

## Phase 3 — Write the Code

### File: config.py
```python
from dotenv import load_dotenv
import os

load_dotenv()

OLLAMA_URL   = os.getenv("OLLAMA_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "mistral")
DB_SERVER    = os.getenv("DB_SERVER")
DB_NAME      = os.getenv("DB_NAME")
DB_USER      = os.getenv("DB_USER")
DB_PASSWORD  = os.getenv("DB_PASSWORD")
APP_PORT     = int(os.getenv("APP_PORT", 8000))
```

---

### File: database/connection.py
```python
import pyodbc
from config import DB_SERVER, DB_NAME, DB_USER, DB_PASSWORD

def get_connection():
    conn_str = (
        f"DRIVER={{ODBC Driver 17 for SQL Server}};"
        f"SERVER={DB_SERVER};"
        f"DATABASE={DB_NAME};"
        f"UID={DB_USER};"
        f"PWD={DB_PASSWORD}"
    )
    return pyodbc.connect(conn_str)

def fetch_data(query: str, params: tuple = ()):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(query, params)
    columns = [col[0] for col in cursor.description]
    rows = [dict(zip(columns, row)) for row in cursor.fetchall()]
    conn.close()
    return rows
```

---

### File: services/ollama.py
```python
import httpx
from config import OLLAMA_URL, OLLAMA_MODEL

async def ask_ollama(prompt: str) -> str:
    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.post(
            f"{OLLAMA_URL}/api/generate",
            json={
                "model": OLLAMA_MODEL,
                "prompt": prompt,
                "stream": False
            }
        )
        result = response.json()
        return result.get("response", "No response from AI")
```

---

### File: services/anonymizer.py
```python
# Strips sensitive data before building prompts
# Real names, IDs, phone numbers never go into prompts

def anonymize_customer(customer: dict) -> dict:
    return {
        "purchase_count":   customer.get("purchase_count", 0),
        "avg_order_value":  customer.get("avg_order_value", 0),
        "preferred_category": customer.get("preferred_category", ""),
        "last_purchase_days_ago": customer.get("last_purchase_days_ago", 0),
        # NO: name, phone, email, address, customer_id
    }

def anonymize_inventory(item: dict) -> dict:
    return {
        "category":       item.get("category", ""),
        "current_stock":  item.get("current_stock", 0),
        "monthly_sales":  item.get("monthly_sales", 0),
        "reorder_level":  item.get("reorder_level", 0),
        "last_reorder_days_ago": item.get("last_reorder_days_ago", 0),
        # NO: supplier name, purchase price, item code
    }
```

---

### File: prompts/pos_prompts.py
```python
def product_suggestion_prompt(customer_data: dict, current_cart: list) -> str:
    return f"""
You are a smart POS billing assistant for a retail business.

Customer profile (anonymous):
- Total purchases: {customer_data['purchase_count']}
- Average order value: ₹{customer_data['avg_order_value']}
- Preferred category: {customer_data['preferred_category']}
- Last visited: {customer_data['last_purchase_days_ago']} days ago

Current cart items: {', '.join(current_cart)}

Task: Suggest 3 complementary products this customer is likely to buy.
Format your response as JSON only:
{{
  "suggestions": [
    {{"product": "product name", "reason": "why they need it"}},
    {{"product": "product name", "reason": "why they need it"}},
    {{"product": "product name", "reason": "why they need it"}}
  ]
}}
"""

def invoice_generation_prompt(items: list, tax_rate: float, payment_terms: str) -> str:
    return f"""
You are an invoice assistant for a retail business.

Order details:
- Number of items: {len(items)}
- Item categories: {', '.join(set(i['category'] for i in items))}
- Total amount: ₹{sum(i['amount'] for i in items)}
- Tax rate: {tax_rate}%
- Payment terms: {payment_terms}

Task: Generate invoice summary text with payment details and any applicable discounts.
Keep it professional and concise. Plain text only, no JSON.
"""
```

---

### File: prompts/erp_prompts.py
```python
def inventory_reorder_prompt(item_data: dict) -> str:
    return f"""
You are a smart ERP inventory manager.

Item details (anonymous):
- Category: {item_data['category']}
- Current stock: {item_data['current_stock']} units
- Average monthly sales: {item_data['monthly_sales']} units
- Reorder level: {item_data['reorder_level']} units
- Last reordered: {item_data['last_reorder_days_ago']} days ago

Task: Analyze and respond with:
1. Should we reorder now? (Yes/No and urgency level)
2. Recommended reorder quantity
3. Reason in one sentence

Format as JSON only:
{{
  "should_reorder": true,
  "urgency": "high/medium/low",
  "quantity": 200,
  "reason": "Stock will run out in 6 days at current sales rate"
}}
"""

def autofill_prompt(form_type: str, partial_data: dict, past_patterns: list) -> str:
    return f"""
You are a smart form assistant for an ERP system.

Form type: {form_type}
Partially filled fields: {partial_data}
Common patterns from past entries: {past_patterns[:5]}

Task: Suggest values for the empty fields based on patterns.
Format as JSON only with field names and suggested values.
"""
```

---

### File: routes/pos.py
```python
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from database.connection import fetch_data
from services.ollama import ask_ollama
from services.anonymizer import anonymize_customer
from prompts.pos_prompts import product_suggestion_prompt, invoice_generation_prompt
import json

router = APIRouter(prefix="/api/pos", tags=["POS"])

# --- Request models ---
class ProductSuggestRequest(BaseModel):
    customer_id: int
    current_cart: list[str]

class InvoiceRequest(BaseModel):
    items: list[dict]
    tax_rate: float
    payment_terms: str

# --- Endpoints ---

@router.post("/suggest-products")
async def suggest_products(req: ProductSuggestRequest):
    try:
        # 1. Fetch customer data from MSSQL
        rows = fetch_data("""
            SELECT 
                COUNT(o.OrderID) as purchase_count,
                AVG(o.TotalAmount) as avg_order_value,
                MAX(c.PreferredCategory) as preferred_category,
                DATEDIFF(day, MAX(o.OrderDate), GETDATE()) as last_purchase_days_ago
            FROM Orders o
            JOIN Customers c ON o.CustomerID = c.CustomerID
            WHERE o.CustomerID = ?
            GROUP BY o.CustomerID
        """, (req.customer_id,))

        if not rows:
            raise HTTPException(status_code=404, detail="Customer not found")

        # 2. Anonymize — remove sensitive fields
        customer_data = anonymize_customer(rows[0])

        # 3. Build prompt and call Ollama
        prompt = product_suggestion_prompt(customer_data, req.current_cart)
        ai_response = await ask_ollama(prompt)

        # 4. Parse and return
        suggestions = json.loads(ai_response)
        return {"success": True, "data": suggestions}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/generate-invoice")
async def generate_invoice(req: InvoiceRequest):
    try:
        prompt = invoice_generation_prompt(req.items, req.tax_rate, req.payment_terms)
        ai_response = await ask_ollama(prompt)
        return {"success": True, "invoice_text": ai_response}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
```

---

### File: routes/erp.py
```python
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from database.connection import fetch_data
from services.ollama import ask_ollama
from services.anonymizer import anonymize_inventory
from prompts.erp_prompts import inventory_reorder_prompt, autofill_prompt
import json

router = APIRouter(prefix="/api/erp", tags=["ERP"])

class InventoryRequest(BaseModel):
    item_id: int

class AutofillRequest(BaseModel):
    form_type: str
    partial_data: dict

@router.post("/inventory-suggest")
async def inventory_suggest(req: InventoryRequest):
    try:
        # 1. Fetch from MSSQL
        rows = fetch_data("""
            SELECT 
                p.Category as category,
                i.CurrentStock as current_stock,
                AVG(s.QuantitySold) as monthly_sales,
                i.ReorderLevel as reorder_level,
                DATEDIFF(day, MAX(po.OrderDate), GETDATE()) as last_reorder_days_ago
            FROM Inventory i
            JOIN Products p ON i.ProductID = p.ProductID
            LEFT JOIN Sales s ON p.ProductID = s.ProductID
            LEFT JOIN PurchaseOrders po ON p.ProductID = po.ProductID
            WHERE i.ItemID = ?
            GROUP BY p.Category, i.CurrentStock, i.ReorderLevel
        """, (req.item_id,))

        if not rows:
            raise HTTPException(status_code=404, detail="Item not found")

        # 2. Anonymize
        item_data = anonymize_inventory(rows[0])

        # 3. Ask Ollama
        prompt = inventory_reorder_prompt(item_data)
        ai_response = await ask_ollama(prompt)

        result = json.loads(ai_response)
        return {"success": True, "data": result}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/autofill")
async def autofill(req: AutofillRequest):
    try:
        # Fetch past patterns for this form type from MSSQL
        rows = fetch_data("""
            SELECT TOP 10 FormData 
            FROM FormHistory 
            WHERE FormType = ? 
            ORDER BY CreatedAt DESC
        """, (req.form_type,))

        past_patterns = [r["FormData"] for r in rows]
        prompt = autofill_prompt(req.form_type, req.partial_data, past_patterns)
        ai_response = await ask_ollama(prompt)

        suggestions = json.loads(ai_response)
        return {"success": True, "suggestions": suggestions}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
```

---

### File: main.py
```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routes.pos import router as pos_router
from routes.erp import router as erp_router
from config import APP_PORT
import uvicorn

app = FastAPI(
    title="ERP & POS AI Middleware",
    description="AI-powered suggestions for ERP and POS applications",
    version="1.0.0"
)

# Allow ASP.NET apps to call this API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # restrict to your server IP in production
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routes
app.include_router(pos_router)
app.include_router(erp_router)

@app.get("/health")
async def health():
    return {"status": "ok", "message": "AI Middleware is running"}

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=APP_PORT, reload=True)
```

---

## Phase 4 — Run the Project

```bash
# Make sure venv is activated
venv\Scripts\activate

# Run the server
python main.py

# You should see:
# INFO: Uvicorn running on http://0.0.0.0:8000
```

Open browser → `http://localhost:8000/docs`
You'll see the **automatic Swagger UI** — FastAPI generates this for free!
You can test all your endpoints right there.

---

## Phase 5 — Call from ASP.NET (C#)

```csharp
// In their existing ASP.NET ERP app
public class AIService
{
    private readonly HttpClient _client;

    public AIService(HttpClient client)
    {
        _client = client;
        _client.BaseAddress = new Uri("http://localhost:8000");
    }

    // Inventory reorder suggestion
    public async Task<InventorySuggestion> GetInventorySuggestion(int itemId)
    {
        var response = await _client.PostAsJsonAsync(
            "/api/erp/inventory-suggest",
            new { item_id = itemId }
        );
        return await response.Content.ReadFromJsonAsync<InventorySuggestion>();
    }

    // POS product suggestion
    public async Task<ProductSuggestions> GetProductSuggestions(int customerId, List<string> cart)
    {
        var response = await _client.PostAsJsonAsync(
            "/api/pos/suggest-products",
            new { customer_id = customerId, current_cart = cart }
        );
        return await response.Content.ReadFromJsonAsync<ProductSuggestions>();
    }
}
```

---

## Phase 6 — Fine-tuning (After POC Approval)

### Step 1: Export Training Data from MSSQL
```python
# Run this script to generate training data
import pyodbc, json

conn = get_connection()
cursor = conn.cursor()

# Export past inventory decisions as Q&A pairs
cursor.execute("""
    SELECT 
        Category, CurrentStock, AvgMonthlySales,
        ReorderLevel, ReorderQuantity, ReorderReason
    FROM InventoryHistory
    WHERE ReorderQuantity IS NOT NULL
""")

training_data = []
for row in cursor.fetchall():
    training_data.append({
        "prompt": f"Category: {row.Category}, Stock: {row.CurrentStock}, Monthly sales: {row.AvgMonthlySales}. Should I reorder?",
        "response": f"Yes, reorder {row.ReorderQuantity} units. {row.ReorderReason}"
    })

with open("training_data.jsonl", "w") as f:
    for item in training_data:
        f.write(json.dumps(item) + "\n")

print(f"Generated {len(training_data)} training examples")
```

### Step 2: Create Modelfile for Fine-tuning
```dockerfile
# Modelfile
FROM mistral

SYSTEM """
You are an AI assistant specialized for ERP and POS systems.
You understand inventory management, sales patterns, and business operations.
Always respond in JSON format unless asked otherwise.
Be concise and business-focused.
"""
```

### Step 3: Create Their Custom Model
```bash
ollama create erp-pos-ai -f Modelfile
ollama run erp-pos-ai "Test: Stock 20, sales 100 monthly. Reorder?"
```

### Step 4: Switch Middleware to Use Custom Model
```env
# In .env — just change one line!
OLLAMA_MODEL=erp-pos-ai
```

---

## Quick Reference — All API Endpoints

| Method | Endpoint | What it does |
|--------|----------|-------------|
| GET | /health | Check if middleware is running |
| POST | /api/pos/suggest-products | Product suggestions while billing |
| POST | /api/pos/generate-invoice | Auto-generate invoice text |
| POST | /api/erp/inventory-suggest | Smart reorder suggestions |
| POST | /api/erp/autofill | Auto-fill form fields |

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| Ollama not responding | Run `ollama serve` in terminal |
| MSSQL connection failed | Check ODBC Driver 17 is installed |
| Model too slow | Switch to `phi3` (faster, smaller) |
| JSON parse error | Add retry logic + validate AI response |
| CORS error from ASP.NET | Check CORSMiddleware allows_origins |

---

## Tech Stack Summary

| Layer | Technology |
|-------|-----------|
| AI Engine | Ollama + Mistral (local, free) |
| Middleware | Python 3.11 + FastAPI |
| Database | MSSQL via pyodbc |
| Existing apps | C# ASP.NET (unchanged mostly) |
| API docs | Swagger UI (auto by FastAPI) |
| IDE | VS Code |
