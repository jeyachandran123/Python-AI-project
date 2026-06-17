"""
Anonymizer — strips sensitive data before sending to AI.
Names, phone numbers, invoice IDs, exact amounts never leave the server.
Only anonymous patterns (categories, quantities, ranges) are sent to AI.
"""


def get_value_range(value: float) -> str:
    if value is None:
        return "unknown"
    if value < 1000:
        return "under ₹1K"
    elif value < 5000:
        return "₹1K–₹5K"
    elif value < 10000:
        return "₹5K–₹10K"
    elif value < 50000:
        return "₹10K–₹50K"
    elif value < 100000:
        return "₹50K–₹1L"
    else:
        return "above ₹1L"


def anonymize_customer(customer: dict) -> dict:
    """Keep segment, region, purchase count. Strip name, phone, email, ID."""
    return {
        "segment": customer.get("segment", "business"),
        "region": customer.get("region", "unknown"),
        "purchase_count": customer.get("purchase_count", 0),
        "avg_order_value_range": get_value_range(customer.get("avg_order_value", 0)),
        "preferred_categories": customer.get("preferred_categories", []),
        "months_active": customer.get("months_active", 0),
    }


def anonymize_product(product: dict) -> dict:
    """Keep category, price range, stock, sales velocity. Strip name, SKU, supplier."""
    return {
        "category": product.get("category", "general"),
        "price_range": get_value_range(product.get("price", 0)),
        "current_stock": product.get("stock", product.get("current_stock", 0)),
        "monthly_sales": product.get(
            "monthly_sales", product.get("avg_monthly_sales", 0)
        ),
    }


def anonymize_invoice(invoice: dict) -> dict:
    """Keep item count, total range, payment terms, GST. Strip invoice number, customer ID."""  # noqa: E501
    return {
        "item_count": invoice.get("item_count", 0),
        "total_range": get_value_range(invoice.get("total", 0)),
        "payment_terms": invoice.get("payment_terms", "30 days"),
        "gst_rate": invoice.get("gst_rate", 18),
        "order_type": invoice.get("order_type", "standard"),
    }


def anonymize_order_pattern(pattern: dict) -> dict:
    """Keep category combinations and frequency. Strip customer IDs, product IDs."""
    return {
        "bought_category": pattern.get("bought_category", ""),
        "also_bought_category": pattern.get("also_bought_category", ""),
        "frequency": pattern.get("frequency", 0),
        "customer_segment": pattern.get("segment", "general"),
    }
