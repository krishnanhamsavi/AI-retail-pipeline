import json
import os
import random
from datetime import datetime, timedelta

os.makedirs("data", exist_ok=True)

products = ["Laptop", "Mouse", "Keyboard", "Monitor", "Headset"]
regions = ["North", "South", "East", "West"]
statuses = ["pending", "shipped", "delivered", "cancelled"]

def generate_v1():
    records = []
    for i in range(1, 101):
        records.append({
            "order_id": f"ORD-{1000+i}",
            "customer_id": f"CUST-{random.randint(100, 999)}",
            "product_name": random.choice(products),
            "quantity": random.randint(1, 5),
            "price": round(random.uniform(10.0, 500.0), 2),
            "order_date": (datetime.now() - timedelta(days=random.randint(0, 30))).strftime("%Y-%m-%d"),
            "status": random.choice(statuses),
            "region": random.choice(regions)
        })
    with open("data/orders_v1.json", "w") as f:
        json.dump(records, f, indent=2)

def generate_v2():
    records = []
    for i in range(101, 201):
        records.append({
            "order_id": f"ORD-{1000+i}",
            "customer_id": f"CUST-{random.randint(100, 999)}",
            "product_name": random.choice(products),
            "quantity": f"{random.randint(1, 5)} units", # TYPE MISMATCH
            "price": round(random.uniform(10.0, 500.0), 2),
            "date_of_order": (datetime.now() - timedelta(days=random.randint(0, 30))).strftime("%Y-%m-%d"), # RENAMED
            "status": random.choice(statuses),
            # region MISSING
            "shipping_address": "123 Test St" # EXTRA COLUMN
        })
    with open("data/orders_v2.json", "w") as f:
        json.dump(records, f, indent=2)

def generate_v3():
    records = []
    for i in range(201, 301):
        bad_price = random.choice([True, False])
        bad_qty = random.choice([True, False])
        bad_status = random.choice([True, False])
        
        records.append({
            "order_id": f"ORD-{1000+i}",
            "customer_id": f"CUST-{random.randint(100, 999)}",
            "product_name": random.choice(products),
            "quantity": -1 if bad_qty else random.randint(1, 5), # NEGATIVE
            "price": None if bad_price else round(random.uniform(10.0, 500.0), 2), # NULL VALUE
            "order_date": (datetime.now() - timedelta(days=random.randint(0, 30))).strftime("%Y-%m-%d"),
            "status": "lost_in_transit" if bad_status else random.choice(statuses), # INVALID VALUE
            "region": random.choice(regions)
        })
    with open("data/orders_v3.json", "w") as f:
        json.dump(records, f, indent=2)

def setup_all_data():
    print("Generating demo data...")
    generate_v1()
    generate_v2()
    generate_v3()
    print("Generated data/orders_v1.json, v2.json, v3.json")

if __name__ == "__main__":
    setup_all_data()