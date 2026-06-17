inventory = [
    {
        "id": 1,
        "product": "Rice",
        "category": "Groceries",
        "stock": 10,
        "monthly_sales": 50,
        "price": 55
    },
    {
        "id": 2,
        "product": "Sugar",
        "category": "Groceries",
        "stock": 5,
        "monthly_sales": 30,
        "price": 45
    },
    {
        "id": 3,
        "product": "Sunflower Oil",
        "category": "Groceries",
        "stock": 80,
        "monthly_sales": 20,
        "price": 180
    },
    {
        "id": 4,
        "product": "Laptop",
        "category": "Electronics",
        "stock": 15,
        "monthly_sales": 10,
        "price": 55000
    },
    {
        "id": 5,
        "product": "Keyboard",
        "category": "Electronics",
        "stock": 40,
        "monthly_sales": 25,
        "price": 1200
    },
    {
        "id": 6,
        "product": "Mouse",
        "category": "Electronics",
        "stock": 8,
        "monthly_sales": 35,
        "price": 700
    },
    {
        "id": 7,
        "product": "Milk",
        "category": "Dairy",
        "stock": 25,
        "monthly_sales": 100,
        "price": 30
    },
    {
        "id": 8,
        "product": "Cheese",
        "category": "Dairy",
        "stock": 12,
        "monthly_sales": 15,
        "price": 250
    }      
]


def inventory_func (data:list):
    product_names=""
    stock_below_20 = ""
    electronics = ""
    for i in data:
        product_names += f"""
                           {i["product"]}
                            """ 
        if i["stock"] <= 20:
                   stock_below_20 += f"""
                           {i["product"]} -> {i["stock"]}
                             """ 
        if i["category"] == "Electronics":
                    electronics += f"""
                           {i["product"]} -> {i["stock"]}
                             """ 

            
    print(product_names)
    print(stock_below_20)
    print(electronics)

inventory_func(inventory)