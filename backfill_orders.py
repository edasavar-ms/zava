"""
Zava Retail - Historical Order Backfill
Generates realistic orders for a date range to fill gaps in historical data.
Reuses the same business logic as simulate_orders.py (store weights, seasonal
demand, discount model, inventory updates).

Usage:
    python backfill_orders.py                          # Backfill last 3 months (~80 orders/day)
    python backfill_orders.py --days 30                # Backfill last 30 days
    python backfill_orders.py --start 2026-03-01 --end 2026-05-21
    python backfill_orders.py --daily-orders 120       # More orders per day
    python backfill_orders.py --dry-run                # Preview without writing to DB
"""

import psycopg2
import random
import argparse
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP

# === CONNECTION CONFIG (same as simulate_orders.py) ===
DB_CONFIG = {
    "host": "zava-pg.postgres.database.azure.com",
    "port": 5432,
    "dbname": "zava",
    "user": "postgresadmin",
    "password": "Zavagoose9785!",
    "sslmode": "require",
}

# === STORE WEIGHTS ===
STORE_WEIGHTS = {
    1: {"name": "Seattle",  "weight": 30, "freq": 3.0, "value": 1.3},
    2: {"name": "Bellevue", "weight": 25, "freq": 2.6, "value": 1.2},
    3: {"name": "Tacoma",   "weight": 20, "freq": 2.4, "value": 1.1},
    4: {"name": "Spokane",  "weight":  8, "freq": 2.0, "value": 1.0},
    5: {"name": "Everett",  "weight":  7, "freq": 1.8, "value": 0.95},
    6: {"name": "Redmond",  "weight":  6, "freq": 1.6, "value": 0.9},
    7: {"name": "Kirkland", "weight":  4, "freq": 1.4, "value": 0.85},
    8: {"name": "Online",   "weight": 30, "freq": 3.0, "value": 1.5},
}

# === SEASONAL MULTIPLIERS BY CATEGORY (Jan=0 to Dec=11) ===
SEASONAL = {
    "Hand Tools":              [1.0, 1.0, 1.2, 1.4, 1.6, 1.5, 1.5, 1.4, 1.2, 1.1, 1.0, 0.9],
    "Power Tools":             [0.8, 0.9, 1.2, 1.5, 1.8, 2.1, 2.1, 1.8, 1.5, 1.2, 1.0, 1.5],
    "Paint & Finishes":        [0.6, 0.7, 1.5, 2.2, 2.0, 1.8, 1.6, 1.5, 1.3, 1.0, 0.7, 0.5],
    "Hardware":                [1.0, 1.0, 1.1, 1.2, 1.3, 1.3, 1.3, 1.2, 1.1, 1.0, 1.0, 1.1],
    "Lumber & Building Materials": [0.5, 0.6, 1.2, 1.8, 2.0, 2.0, 1.8, 1.6, 1.4, 1.0, 0.6, 0.4],
    "Electrical":              [1.0, 1.0, 1.1, 1.2, 1.3, 1.2, 1.2, 1.1, 1.0, 1.0, 1.1, 1.2],
    "Plumbing":                [1.2, 1.1, 1.0, 1.0, 1.1, 1.2, 1.2, 1.1, 1.0, 1.0, 1.1, 1.2],
    "Garden & Outdoor":        [0.3, 0.4, 1.2, 1.8, 2.2, 2.5, 2.5, 2.2, 1.8, 1.2, 0.5, 0.3],
    "Storage & Organization":  [1.5, 1.3, 1.0, 0.9, 0.8, 0.8, 0.8, 0.9, 1.0, 1.2, 1.4, 1.6],
}

# Day-of-week multipliers (Mon=0 to Sun=6) — weekends are busier for retail
DAY_OF_WEEK_MULT = [0.8, 0.8, 0.85, 0.9, 1.0, 1.3, 1.2]


def get_weighted_store():
    stores = list(STORE_WEIGHTS.keys())
    weights = [STORE_WEIGHTS[s]["weight"] for s in stores]
    return random.choices(stores, weights=weights, k=1)[0]


def get_seasonal_category(month, categories):
    weights = []
    for cat in categories:
        cat_name = cat["category_name"]
        mult = SEASONAL.get(cat_name, [1.0] * 12)[month]
        weights.append(mult)
    return random.choices(categories, weights=weights, k=1)[0]


def generate_order_items(products_by_category, categories, store_id, month):
    num_items = random.choices([1, 2, 3, 4, 5], weights=[40, 30, 15, 10, 5], k=1)[0]
    items = []
    value_mult = STORE_WEIGHTS[store_id]["value"]

    for _ in range(num_items):
        if random.random() < 0.9:
            cat = get_seasonal_category(month, categories)
        else:
            cat = random.choice(categories)

        cat_id = cat["category_id"]
        if cat_id not in products_by_category or not products_by_category[cat_id]:
            continue

        product = random.choice(products_by_category[cat_id])
        quantity = random.choices([1, 2, 3, 4, 5], weights=[60, 25, 10, 3, 2], k=1)[0]
        unit_price = Decimal(str(float(product["base_price"]) * random.uniform(0.8, 1.2) * value_mult)).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )

        if random.random() < 0.15:
            discount_percent = random.choice([5, 10, 15, 20, 25])
        else:
            discount_percent = 0

        discount_amount = (unit_price * quantity * discount_percent / 100).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        total_amount = (unit_price * quantity - discount_amount).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )

        items.append({
            "store_id": store_id,
            "product_id": product["product_id"],
            "quantity": quantity,
            "unit_price": unit_price,
            "discount_percent": discount_percent,
            "discount_amount": discount_amount,
            "total_amount": total_amount,
        })

    return items


def backfill_day(conn, order_date, customers, categories, products_by_category, daily_orders):
    """Generate orders for a single day."""
    cur = conn.cursor()
    month = order_date.month - 1  # 0-indexed

    # Adjust order count by day of week
    dow_mult = DAY_OF_WEEK_MULT[order_date.weekday()]
    num_orders = int(daily_orders * dow_mult * random.uniform(0.85, 1.15))
    num_orders = max(1, num_orders)

    orders_created = 0
    items_created = 0

    for _ in range(num_orders):
        customer = random.choice(customers)
        customer_id = customer[0]

        if random.random() < 0.7 and customer[1]:
            store_id = customer[1]
        else:
            store_id = get_weighted_store()

        cur.execute(
            "INSERT INTO retail.orders (customer_id, store_id, order_date) VALUES (%s, %s, %s) RETURNING order_id",
            (customer_id, store_id, order_date),
        )
        order_id = cur.fetchone()[0]

        items = generate_order_items(products_by_category, categories, store_id, month)
        for item in items:
            cur.execute(
                """INSERT INTO retail.order_items
                   (order_id, store_id, product_id, quantity, unit_price, discount_percent, discount_amount, total_amount)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s)""",
                (order_id, item["store_id"], item["product_id"], item["quantity"],
                 item["unit_price"], item["discount_percent"], item["discount_amount"], item["total_amount"]),
            )
            items_created += 1

        orders_created += 1

    cur.close()
    return orders_created, items_created


def main():
    parser = argparse.ArgumentParser(description="Zava Retail - Historical Order Backfill")
    parser.add_argument("--start", type=str, help="Start date (YYYY-MM-DD). Default: 90 days ago")
    parser.add_argument("--end", type=str, help="End date (YYYY-MM-DD). Default: today")
    parser.add_argument("--days", type=int, help="Backfill last N days (alternative to --start/--end)")
    parser.add_argument("--daily-orders", type=int, default=80, help="Base orders per day (default: 80)")
    parser.add_argument("--dry-run", action="store_true", help="Preview without writing to DB")
    args = parser.parse_args()

    # Determine date range
    end_date = date.fromisoformat(args.end) if args.end else date.today()
    if args.days:
        start_date = end_date - timedelta(days=args.days)
    elif args.start:
        start_date = date.fromisoformat(args.start)
    else:
        start_date = end_date - timedelta(days=90)

    total_days = (end_date - start_date).days + 1

    print("🏪 Zava Retail - Historical Order Backfill")
    print(f"   Server: {DB_CONFIG['host']}")
    print(f"   Date range: {start_date} → {end_date} ({total_days} days)")
    print(f"   Base daily orders: ~{args.daily_orders}")
    print(f"   Estimated total: ~{total_days * args.daily_orders:,} orders")
    print()

    if args.dry_run:
        print("🔍 DRY RUN — no data will be written")
        print()
        current = start_date
        while current <= end_date:
            dow_mult = DAY_OF_WEEK_MULT[current.weekday()]
            est = int(args.daily_orders * dow_mult)
            day_name = current.strftime("%a")
            print(f"   {current} ({day_name}): ~{est} orders")
            current += timedelta(days=1)
        print(f"\n   Total estimated: ~{total_days * args.daily_orders:,} orders")
        return

    conn = psycopg2.connect(**DB_CONFIG)

    # Load reference data once
    cur = conn.cursor()
    cur.execute("SELECT customer_id, primary_store_id FROM retail.customers")
    customers = cur.fetchall()

    cur.execute("SELECT category_id, category_name FROM retail.categories")
    categories = [{"category_id": r[0], "category_name": r[1]} for r in cur.fetchall()]

    cur.execute("SELECT product_id, category_id, base_price FROM retail.products")
    products = cur.fetchall()
    products_by_category = {}
    for p in products:
        cat_id = p[1]
        if cat_id not in products_by_category:
            products_by_category[cat_id] = []
        products_by_category[cat_id].append({"product_id": p[0], "category_id": p[1], "base_price": p[2]})
    cur.close()

    # Backfill day by day
    total_orders = 0
    total_items = 0
    current = start_date

    try:
        while current <= end_date:
            orders, items = backfill_day(conn, current, customers, categories, products_by_category, args.daily_orders)
            conn.commit()
            total_orders += orders
            total_items += items

            day_name = current.strftime("%a")
            print(f"   {current} ({day_name}): +{orders} orders, +{items} items")
            current += timedelta(days=1)

    except KeyboardInterrupt:
        conn.commit()
        print(f"\n⏹️  Stopped at {current}.")
    finally:
        # Print summary
        print()
        print(f"✅ Backfill complete!")
        print(f"   Orders created: {total_orders:,}")
        print(f"   Line items created: {total_items:,}")
        print(f"   Date range: {start_date} → {current - timedelta(days=1)}")

        # Show DB totals
        cur = conn.cursor()
        cur.execute("SELECT count(*) FROM retail.orders")
        db_total = cur.fetchone()[0]
        cur.execute(
            "SELECT count(*) FROM retail.orders WHERE order_date >= %s AND order_date <= %s",
            (start_date, end_date),
        )
        range_total = cur.fetchone()[0]
        print(f"   Total orders in DB: {db_total:,}")
        print(f"   Orders in backfill range: {range_total:,}")
        cur.close()
        conn.close()


if __name__ == "__main__":
    main()
