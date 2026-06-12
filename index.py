# sales = [
#     {"product": "Rice", "price": 1200, "quantity": 3},
#     {"product": "Milk", "price": 60, "quantity": 10},
#     {"product": "Oil", "price": 180, "quantity": 5},
#     {"product": "Rice", "price": 1200, "quantity": 2},
# ]

# def report(data):
#     totalRevenue = 0
#     mostSoldItem = ""
#     mostSoldItemCount = 0
#     productSummary = ""

#     for item in data:

#         revenue = item["price"] * item["quantity"]

#         totalRevenue += revenue

#         if item["quantity"] > mostSoldItemCount:
#             mostSoldItemCount = item["quantity"]
#             mostSoldItem = item["product"]

#         productSummary += f"""
# Product: {item["product"]}
# Quantity: {item["quantity"]}
# Revenue: {revenue}
# Status: {"High Revenue Product" if revenue > 5000 else "Normal Product"}

# """

#     print(f"""
# ========== SALES REPORT ==========

# Total Revenue: {totalRevenue}

# Most Sold Product: {mostSoldItem}

# Product Summary:
# {productSummary}
# """)

# report(sales)


customers = [
    {"name": "Jeya", "orders": 5, "amount": 10000},
    {"name": "Kumar", "orders": 2, "amount": 3000},
    {"name": "Ravi", "orders": 8, "amount": 15000},
    {"name": "Siva", "orders": 1, "amount": 500},
]

def customer_report(data: list):
    bestCustomer = ""
    bestOrder = 0
    vipCustomers = ""
    premiumCustomers = ""
    regularCustomer = ""
    customerSummary = ""
    totalRevenue = 0

    for item in data:
        totalRevenue += item["amount"]
        customerSummary += f"""
name:{item["name"]}
Orders: {item["orders"]}
Amount: {item["amount"]}
Status: { "VIP" if item["amount"] >= 10000 else "Reguar"}
Average Order Value: {item["amount"]/item["orders"]}
"""
        if item["orders"] >= bestOrder:
            bestOrder = item["orders"]
            bestCustomer = item["name"]

        if item["amount"] >= 10000:
            vipCustomers += f"""{item["name"]} """
        elif item["amount"] >= 5000:
            premiumCustomers += f"""{item["name"]}"""
        else:
            regularCustomer += f"""{item["name"]}"""

    print(
        f"""
========== CUSTOMER REPORT ==========

Total Revenue: {totalRevenue}

Best Customer: {bestCustomer}

VIP Customers:{vipCustomers}

Customer Summary:

{customerSummary}
"""
    )


customer_report(customers)
