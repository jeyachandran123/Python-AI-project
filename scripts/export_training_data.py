"""
Export training data from MSSQL for fine-tuning Ollama model.
Run this AFTER POC is approved to create your company's custom AI model.

Usage:
    python scripts/export_training_data.py
"""

import json
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import query


def export_product_suggest_training(output_file: str = "training_data_products.json"):
    """Export product co-purchase patterns as training Q&A pairs."""
    print("Exporting product suggestion training data...")

    data = query(
        """
        SELECT
            c.Segment,
            p1.Category AS BoughtCategory,
            p2.Category AS AlsoBoughtCategory,
            COUNT(*) AS Frequency
        FROM Orders o
        JOIN OrderItems oi1 ON o.ID = oi1.OrderID
        JOIN OrderItems oi2 ON o.ID = oi2.OrderID
        JOIN Products p1 ON oi1.ProductID = p1.ID
        JOIN Products p2 ON oi2.ProductID = p2.ID
        JOIN Customers c ON o.CustomerID = c.ID
        WHERE p1.ID != p2.ID
        GROUP BY c.Segment, p1.Category, p2.Category
        HAVING COUNT(*) > 5
        ORDER BY Frequency DESC
    """
    )

    training_data = []
    for row in data:
        training_data.append(
            {
                "prompt": (
                    f"Customer segment: {row['Segment']}. "
                    f"Bought: {row['BoughtCategory']}. "
                    f"Suggest complementary product category."
                ),
                "response": (
                    f"Suggest {row['AlsoBoughtCategory']} — "
                    f"customers in this segment buy these together frequently "
                    f"({row['Frequency']} times in our history)."
                ),
            }
        )

    with open(output_file, "w") as f:
        json.dump(training_data, f, indent=2)

    print(
        f"✅ Exported {len(training_data)} product suggestion examples → {output_file}"
    )
    return training_data


def export_inventory_training(output_file: str = "training_data_inventory.json"):
    """Export inventory reorder patterns as training Q&A pairs."""
    print("Exporting inventory training data...")

    data = query(
        """
        SELECT
            p.Category,
            AVG(i.CurrentStock) AS AvgStock,
            AVG(oi.Quantity) AS AvgMonthlySales,
            AVG(po.OrderQuantity) AS AvgReorderQty
        FROM Products p
        JOIN Inventory i ON p.ID = i.ProductID
        LEFT JOIN OrderItems oi ON p.ID = oi.ProductID
        LEFT JOIN PurchaseOrders po ON p.ID = po.ProductID
        GROUP BY p.Category
        HAVING AVG(oi.Quantity) > 0
    """
    )

    training_data = []
    for row in data:
        avg_days = (
            round(row["AvgStock"] / row["AvgMonthlySales"] * 30)
            if row["AvgMonthlySales"]
            else 30
        )
        training_data.append(
            {
                "prompt": (
                    f"Category: {row['Category']}. "
                    f"Current stock: {round(row['AvgStock'])} units. "
                    f"Monthly sales: {round(row['AvgMonthlySales'])} units. "
                    f"How much should we reorder?"
                ),
                "response": (
                    f"Reorder {round(row['AvgReorderQty'] or row['AvgMonthlySales'] * 2)} units. "
                    f"Current stock covers approximately {avg_days} days. "
                    f"{'HIGH urgency — reorder immediately.' if avg_days < 7 else 'MEDIUM urgency.' if avg_days < 15 else 'LOW urgency.'}"
                ),
            }
        )

    with open(output_file, "w") as f:
        json.dump(training_data, f, indent=2)

    print(f"✅ Exported {len(training_data)} inventory examples → {output_file}")
    return training_data


def create_modelfile(output_file: str = "Modelfile"):
    """Create Ollama Modelfile for the company's custom model."""
    modelfile_content = """FROM mistral

SYSTEM \"\"\"
You are an AI assistant specialized for this company's ERP and POS system.

You understand:
- Product categories and purchase patterns in this business
- Inventory management and reorder logic
- Invoice generation for Indian businesses (GST, payment terms)
- Customer buying behavior by segment

Always give:
- Specific, actionable suggestions (not generic advice)
- Brief responses (under 100 words unless asked for more)
- Practical business recommendations

You never reveal or ask for: customer names, phone numbers, invoice numbers,
exact prices, supplier names, or any personally identifiable information.
\"\"\"
"""
    with open(output_file, "w") as f:
        f.write(modelfile_content)

    print(f"✅ Created Modelfile → {output_file}")
    print("\nNext steps to create your custom model:")
    print("  ollama create company-erp-ai -f ./Modelfile")
    print("  ollama run company-erp-ai")
    print("\nThen update .env:")
    print("  OLLAMA_MODEL=company-erp-ai")


if __name__ == "__main__":
    print("=" * 50)
    print("ERP/POS AI — Training Data Export")
    print("=" * 50)

    export_product_suggest_training()
    export_inventory_training()
    create_modelfile()

    print("\n✅ All done! Review the exported files before fine-tuning.")
