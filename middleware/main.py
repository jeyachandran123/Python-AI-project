from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv
import httpx, pyodbc, os, json, uvicorn

load_dotenv()

# ── Config ──────────────────────────────────────────────
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "mistral")
DB_SERVER = os.getenv("DB_SERVER", "YOUR_SERVER")
DB_NAME = os.getenv("DB_NAME", "YOUR_DB")
DB_USER = os.getenv("DB_USER", "YOUR_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD", "YOUR_PASSWORD")
APP_PORT = int(os.getenv("APP_PORT", 8000))

# ── App ──────────────────────────────────────────────────
app = FastAPI(
    title="ERP & POS AI Middleware",
    description="AI-powered suggestions running locally via Ollama",
    version="1.0.0",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Database ─────────────────────────────────────────────
def get_connection():
    conn_str = (
        f"DRIVER={{ODBC Driver 17 for SQL Server}};"
        f"SERVER={DB_SERVER};DATABASE={DB_NAME};"
        f"UID={DB_USER};PWD={DB_PASSWORD}"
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


# ── Ollama ───────────────────────────────────────────────
async def ask_ollama(prompt: str) -> str:
    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.post(
            f"{OLLAMA_URL}/api/generate",
            json={"model": OLLAMA_MODEL, "prompt": prompt, "stream": False},
        )
        return response.json().get("response", "")


# ── Anonymizer ───────────────────────────────────────────
def anonymize_customer(c: dict) -> dict:
    return {
        "purchase_count": c.get("purchase_count", 0),
        "avg_order_value": c.get("avg_order_value", 0),
        "preferred_category": c.get("preferred_category", ""),
        "last_purchase_days_ago": c.get("last_purchase_days_ago", 0),
    }


def anonymize_inventory(i: dict) -> dict:
    return {
        "category": i.get("category", ""),
        "current_stock": i.get("current_stock", 0),
        "monthly_sales": i.get("monthly_sales", 0),
        "reorder_level": i.get("reorder_level", 0),
        "last_reorder_days_ago": i.get("last_reorder_days_ago", 0),
    }


# ── Request Models ───────────────────────────────────────
class ProductSuggestRequest(BaseModel):
    customer_id: int
    current_cart: list[str]


class InvoiceRequest(BaseModel):
    items: list[dict]
    tax_rate: float
    payment_terms: str


class InventoryRequest(BaseModel):
    item_id: int


class AutofillRequest(BaseModel):
    form_type: str
    partial_data: dict


# ── Health ───────────────────────────────────────────────
@app.get("/health")
async def health():
    return {"status": "ok", "message": "AI Middleware is running"}


# ── POS: Product Suggestions ─────────────────────────────
@app.post("/api/pos/suggest-products")
async def suggest_products(req: ProductSuggestRequest):
    try:
        rows = fetch_data(
            """
            SELECT
                COUNT(o.OrderID)                              AS purchase_count,
                AVG(o.TotalAmount)                            AS avg_order_value,
                MAX(c.PreferredCategory)                      AS preferred_category,
                DATEDIFF(day, MAX(o.OrderDate), GETDATE())    AS last_purchase_days_ago
            FROM Orders o
            JOIN Customers c ON o.CustomerID = c.CustomerID
            WHERE o.CustomerID = ?
            GROUP BY o.CustomerID
        """,
            (req.customer_id,),
        )

        if not rows:
            raise HTTPException(status_code=404, detail="Customer not found")

        data = anonymize_customer(rows[0])
        prompt = f"""
You are a smart POS billing assistant for a retail business.

Customer profile (anonymous):
- Total purchases: {data['purchase_count']}
- Average order value: {data['avg_order_value']}
- Preferred category: {data['preferred_category']}
- Last visited: {data['last_purchase_days_ago']} days ago

Current cart: {', '.join(req.current_cart)}

Suggest 3 complementary products. Respond in JSON only:
{{
  "suggestions": [
    {{"product": "name", "reason": "why"}},
    {{"product": "name", "reason": "why"}},
    {{"product": "name", "reason": "why"}}
  ]
}}"""

        ai_response = await ask_ollama(prompt)
        return {"success": True, "data": json.loads(ai_response)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── POS: Invoice Generation ──────────────────────────────
@app.post("/api/pos/generate-invoice")
async def generate_invoice(req: InvoiceRequest):
    try:
        prompt = f"""
You are an invoice assistant for a retail business.

Order:
- Items: {len(req.items)}
- Categories: {', '.join(set(i.get('category','') for i in req.items))}
- Total: {sum(i.get('amount', 0) for i in req.items)}
- Tax: {req.tax_rate}%
- Payment terms: {req.payment_terms}

Write a professional invoice summary with payment details. Plain text only."""

        ai_response = await ask_ollama(prompt)
        return {"success": True, "invoice_text": ai_response}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── ERP: Inventory Reorder Suggestion ────────────────────
@app.post("/api/erp/inventory-suggest")
async def inventory_suggest(req: InventoryRequest):
    try:
        rows = fetch_data(
            """
            SELECT
                p.Category                                        AS category,
                i.CurrentStock                                    AS current_stock,
                AVG(s.QuantitySold)                               AS monthly_sales,
                i.ReorderLevel                                    AS reorder_level,
                DATEDIFF(day, MAX(po.OrderDate), GETDATE())       AS last_reorder_days_ago
            FROM Inventory i
            JOIN Products p       ON i.ProductID  = p.ProductID
            LEFT JOIN Sales s     ON p.ProductID  = s.ProductID
            LEFT JOIN PurchaseOrders po ON p.ProductID = po.ProductID
            WHERE i.ItemID = ?
            GROUP BY p.Category, i.CurrentStock, i.ReorderLevel
        """,
            (req.item_id,),
        )

        if not rows:
            raise HTTPException(status_code=404, detail="Item not found")

        data = anonymize_inventory(rows[0])
        prompt = f"""
You are a smart ERP inventory manager.

Item (anonymous):
- Category: {data['category']}
- Current stock: {data['current_stock']} units
- Monthly sales: {data['monthly_sales']} units
- Reorder level: {data['reorder_level']} units
- Last reordered: {data['last_reorder_days_ago']} days ago

Respond in JSON only:
{{
  "should_reorder": true,
  "urgency": "high/medium/low",
  "quantity": 200,
  "reason": "one sentence reason"
}}"""

        ai_response = await ask_ollama(prompt)
        return {"success": True, "data": json.loads(ai_response)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── ERP: Auto-fill Forms ─────────────────────────────────
@app.post("/api/erp/autofill")
async def autofill(req: AutofillRequest):
    try:
        rows = fetch_data(
            """
            SELECT TOP 10 FormData
            FROM FormHistory
            WHERE FormType = ?
            ORDER BY CreatedAt DESC
        """,
            (req.form_type,),
        )

        past_patterns = [r["FormData"] for r in rows]
        prompt = f"""
You are a smart form assistant for an ERP system.

Form type: {req.form_type}
Partial data: {req.partial_data}
Past patterns: {past_patterns[:5]}

Suggest values for empty fields. Respond in JSON only with field names and values."""

        ai_response = await ask_ollama(prompt)
        return {"success": True, "suggestions": json.loads(ai_response)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── Run ───────────────────────────────────────────────────
if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=APP_PORT, reload=True)
