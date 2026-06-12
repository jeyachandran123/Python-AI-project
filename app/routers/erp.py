from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from app.database import query
from app.anonymizer import anonymize_product, anonymize_invoice
from app.ollama_client import ask_ollama

router = APIRouter(prefix="/erp", tags=["ERP"])


# ─────────────────────────────────────────
# Request / Response Models
# ─────────────────────────────────────────


class InventoryRequest(BaseModel):
    category: str = None  # optional: filter by category
    threshold: int = 20  # items below this stock level


class InventoryResponse(BaseModel):
    reorder_suggestions: str
    item_count: int
    source: str = "local-ai"


class InvoiceRequest(BaseModel):
    order_id: int


class InvoiceResponse(BaseModel):
    invoice_content: str
    order_id: int
    source: str = "local-ai"


class SalesForecastRequest(BaseModel):
    period: str = "next_month"  # "next_month", "next_quarter"
    category: str = None


class SalesForecastResponse(BaseModel):
    forecast: str
    source: str = "local-ai"


# ─────────────────────────────────────────
# 1. Inventory Reorder Suggestions
# ─────────────────────────────────────────


@router.post("/inventory-suggest", response_model=InventoryResponse)
async def inventory_suggest(req: InventoryRequest):
    """
    Suggest which items to reorder and how much.
    Reads stock levels and sales velocity from MSSQL.
    Anonymizes before sending to local AI.
    """
    try:
        # Step 1: Get low stock items with sales velocity from MSSQL
        # TODO: Replace table/column names with your actual schema
        base_query = """
            SELECT
                p.Category,
                p.PriceRange,
                i.CurrentStock,
                ISNULL(AVG(oi.Quantity), 0) AS AvgMonthlySales,
                DATEDIFF(day, MAX(po.OrderDate), GETDATE()) AS LastReorderDaysAgo
            FROM Products p
            JOIN Inventory i ON p.ID = i.ProductID
            LEFT JOIN OrderItems oi ON p.ID = oi.ProductID
            LEFT JOIN PurchaseOrders po ON p.ID = po.ProductID
            WHERE i.CurrentStock < ?
        """
        params = [req.threshold]

        if req.category:
            base_query += " AND p.Category = ?"
            params.append(req.category)

        base_query += " GROUP BY p.Category, p.PriceRange, i.CurrentStock"

        low_stock = query(base_query, tuple(params))

        if not low_stock:
            return InventoryResponse(
                reorder_suggestions="All stock levels are healthy. No reorders needed.",
                item_count=0,
            )

        # Step 2: Anonymize — strip product names, exact prices
        safe_items = [
            anonymize_product(
                {
                    "category": r["Category"],
                    "price": 0,
                    "stock": r["CurrentStock"],
                    "monthly_sales": r["AvgMonthlySales"],
                    "last_reorder_days_ago": r["LastReorderDaysAgo"],
                }
            )
            for r in low_stock
        ]

        # Step 3: Build prompt
        prompt = f"""You are an ERP inventory manager assistant for a retail business in India.

Low stock items (anonymized — no product names or IDs):
{safe_items}

For each item, provide:
- Recommended reorder quantity (based on monthly sales velocity, aim for 2 months stock)
- Urgency: HIGH (stock < 7 days), MEDIUM (stock < 15 days), LOW (stock < 30 days)
- One-line reason

Format as a numbered list. Be specific with numbers. Keep each item to 2 lines max."""

        # Step 4: Get AI suggestion
        suggestion = await ask_ollama(prompt)
        return InventoryResponse(
            reorder_suggestions=suggestion, item_count=len(low_stock)
        )

    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Inventory suggestion failed: {str(e)}"
        )


# ─────────────────────────────────────────
# 2. Invoice Auto-Generation
# ─────────────────────────────────────────


@router.post("/generate-invoice", response_model=InvoiceResponse)
async def generate_invoice(req: InvoiceRequest):
    """
    Auto-generate professional invoice content for an order.
    Reads order details from MSSQL, anonymizes, asks AI to generate content.
    """
    try:
        # Step 1: Get order details from MSSQL
        # TODO: Replace table/column names with your actual schema
        order = query(
            """
            SELECT
                o.OrderDate,
                o.PaymentTerms,
                o.GSTRate,
                o.OrderType,
                COUNT(oi.ID) AS ItemCount,
                SUM(oi.Quantity * oi.UnitPrice) AS SubTotal
            FROM Orders o
            JOIN OrderItems oi ON o.ID = oi.OrderID
            WHERE o.ID = ?
            GROUP BY o.OrderDate, o.PaymentTerms, o.GSTRate, o.OrderType
        """,
            (req.order_id,),
        )

        if not order:
            raise HTTPException(
                status_code=404, detail=f"Order {req.order_id} not found"
            )

        # Step 2: Anonymize — strip exact amounts, customer details
        safe_order = anonymize_invoice(
            {
                "item_count": order[0]["ItemCount"],
                "total": order[0]["SubTotal"],
                "payment_terms": order[0]["PaymentTerms"],
                "gst_rate": order[0]["GSTRate"],
                "order_type": order[0]["OrderType"],
            }
        )

        # Step 3: Build prompt
        prompt = f"""You are a professional invoice content generator for an Indian business.

Order details (anonymized):
- Item count: {safe_order["item_count"]}
- Approximate total: {safe_order["total_range"]}
- Payment terms: {safe_order["payment_terms"]}
- GST rate: {safe_order["gst_rate"]}%
- Order type: {safe_order["order_type"]}

Generate professional invoice text content including:
1. A brief invoice description/title (1 line)
2. Payment terms note (1-2 lines)
3. GST breakdown note (1 line)
4. Standard terms and conditions (3-4 bullet points)
5. Professional closing note (1 line)

Use formal Indian business language. Keep total length under 200 words."""

        # Step 4: Get AI generated content
        content = await ask_ollama(prompt)
        return InvoiceResponse(invoice_content=content, order_id=req.order_id)

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Invoice generation failed: {str(e)}"
        )


# ─────────────────────────────────────────
# 3. Sales Forecast
# ─────────────────────────────────────────


@router.post("/sales-forecast", response_model=SalesForecastResponse)
async def sales_forecast(req: SalesForecastRequest):
    """
    Forecast sales for next period based on historical patterns.
    """
    try:
        # Step 1: Get last 6 months sales trends from MSSQL
        # TODO: Replace table/column names with your actual schema
        trends = query(
            """
            SELECT
                p.Category,
                MONTH(o.OrderDate) AS Month,
                YEAR(o.OrderDate) AS Year,
                COUNT(o.ID) AS OrderCount,
                SUM(oi.Quantity) AS TotalQty
            FROM Orders o
            JOIN OrderItems oi ON o.ID = oi.OrderID
            JOIN Products p ON oi.ProductID = p.ID
            WHERE o.OrderDate >= DATEADD(month, -6, GETDATE())
            GROUP BY p.Category, MONTH(o.OrderDate), YEAR(o.OrderDate)
            ORDER BY Year, Month
        """
        )

        if req.category:
            trends = [t for t in trends if t["Category"] == req.category]

        prompt = f"""You are a sales analyst for a retail business in India.

Sales trend for the last 6 months (anonymized — categories only):
{trends}

Forecast period: {req.period}

Provide:
1. Expected trend (growing/stable/declining) per category
2. Top 3 categories likely to perform best
3. One recommendation to improve sales

Keep it concise and data-driven. Under 150 words."""

        forecast = await ask_ollama(prompt)
        return SalesForecastResponse(forecast=forecast)

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Sales forecast failed: {str(e)}")
