"""
Zava DIY — BigQuery Seed Data Generator
========================================
Generates realistic marketing/CRM data for the BigQuery data source in the
Woolworths demo.  Creates 3 tables in the `zava_marketing` dataset:

    1. customer_segments   — 50,000 rows (one per customer)
    2. campaign_performance — ~60 campaigns (2023-2026)
    3. web_analytics        — ~200,000 web sessions (2024-2026)

Prerequisites
-------------
    pip install google-cloud-bigquery faker

Usage
-----
    # Authenticate first (one of):
    gcloud auth application-default login
    # OR set GOOGLE_APPLICATION_CREDENTIALS to a service-account key JSON

    # Then run:
    python seed_bigquery.py --project YOUR_GCP_PROJECT_ID

    # Optional flags:
    --dataset   zava_marketing   (default)
    --location  US               (default)
    --dry-run                    (print schema + row counts, don't write)
"""

from __future__ import annotations

import argparse
import io
import json
import random
import uuid
from datetime import date, datetime, timedelta
from typing import Any

from faker import Faker
from google.cloud import bigquery

fake = Faker()
Faker.seed(42)
random.seed(42)

# ---------------------------------------------------------------------------
# Constants aligned with the PostgreSQL Zava DIY dataset
# ---------------------------------------------------------------------------
CUSTOMER_COUNT = 50_000
STORE_IDS = list(range(1, 9))  # 1-8
STORE_NAMES = {
    1: "Seattle",
    2: "Bellevue",
    3: "Tacoma",
    4: "Spokane",
    5: "Everett",
    6: "Redmond",
    7: "Kirkland",
    8: "Online",
}
STORE_TRAFFIC_WEIGHTS = {
    1: 0.25, 2: 0.20, 3: 0.15, 4: 0.08,
    5: 0.07, 6: 0.06, 7: 0.04, 8: 0.15,
}

CATEGORIES = [
    "Hand Tools", "Power Tools", "Paint & Finishes", "Hardware",
    "Lumber & Building Materials", "Electrical", "Plumbing",
    "Garden & Outdoor", "Storage & Organization",
]

SEGMENTS = ["Premium", "Regular", "Budget", "New", "At-Risk", "Churned"]
SEGMENT_WEIGHTS = [0.10, 0.40, 0.20, 0.15, 0.10, 0.05]

ACQUISITION_CHANNELS = ["In-Store", "Online", "Referral", "Social Media", "Search"]
PURCHASE_FREQUENCIES = ["Weekly", "Fortnightly", "Monthly", "Quarterly", "Rare"]

CAMPAIGN_TYPES = ["Email", "SMS", "Social", "In-Store", "Display"]

DEVICE_TYPES = ["Desktop", "Mobile", "Tablet"]
DEVICE_WEIGHTS = [0.35, 0.50, 0.15]

LANDING_PAGES = [
    "Homepage", "Power Tools", "Garden & Outdoor", "Paint & Finishes",
    "Weekly Deals", "New Arrivals", "Clearance", "DIY Guides",
    "Hand Tools", "Storage & Organization",
]


# ---------------------------------------------------------------------------
# Data generators
# ---------------------------------------------------------------------------

def generate_customer_segments() -> list[dict[str, Any]]:
    """One row per customer (50,000 rows)."""
    rows = []
    for cid in range(1, CUSTOMER_COUNT + 1):
        segment = random.choices(SEGMENTS, weights=SEGMENT_WEIGHTS, k=1)[0]

        # CLV varies by segment
        clv_ranges = {
            "Premium": (2000, 15000), "Regular": (500, 3000),
            "Budget": (100, 800), "New": (50, 500),
            "At-Risk": (200, 2000), "Churned": (50, 1000),
        }
        lo, hi = clv_ranges[segment]
        lifetime_value = round(random.uniform(lo, hi), 2)

        channel = random.choice(ACQUISITION_CHANNELS)

        # First purchase date weighted toward earlier years
        first_purchase = fake.date_between(start_date=date(2020, 1, 1), end_date=date(2025, 12, 31))

        # Last purchase date depends on segment
        # Helper: ensure start <= end to avoid empty range errors
        def _safe_between(s: date, e: date) -> date:
            if s >= e:
                return s
            return fake.date_between(start_date=s, end_date=e)

        if segment == "Churned":
            # Churned customers stopped buying by mid-2024
            first_purchase = _safe_between(date(2020, 1, 1), date(2023, 12, 31))
            last_purchase = _safe_between(first_purchase, date(2024, 6, 30))
        elif segment == "At-Risk":
            # At-Risk: bought before but last purchase was 6-12 months ago
            first_purchase = _safe_between(date(2020, 1, 1), date(2024, 12, 31))
            last_purchase = _safe_between(max(first_purchase, date(2025, 1, 1)), date(2025, 9, 30))
        elif segment == "New":
            # New customers joined recently
            first_purchase = _safe_between(date(2025, 6, 1), date(2026, 3, 15))
            last_purchase = _safe_between(first_purchase, date(2026, 3, 20))
        else:
            # Premium, Regular, Budget — active customers
            last_purchase = _safe_between(max(first_purchase, date(2025, 10, 1)), date(2026, 3, 20))

        freq_weights = {
            "Premium": [0.30, 0.30, 0.25, 0.10, 0.05],
            "Regular": [0.05, 0.15, 0.40, 0.30, 0.10],
            "Budget": [0.02, 0.05, 0.20, 0.40, 0.33],
            "New": [0.05, 0.10, 0.30, 0.35, 0.20],
            "At-Risk": [0.02, 0.05, 0.15, 0.30, 0.48],
            "Churned": [0.00, 0.02, 0.08, 0.20, 0.70],
        }
        frequency = random.choices(PURCHASE_FREQUENCIES, weights=freq_weights[segment], k=1)[0]

        nps = {
            "Premium": random.randint(8, 10), "Regular": random.randint(6, 9),
            "Budget": random.randint(4, 7), "New": random.randint(5, 9),
            "At-Risk": random.randint(2, 5), "Churned": random.randint(1, 4),
        }[segment]

        rows.append({
            "customer_id": cid,
            "segment": segment,
            "lifetime_value": lifetime_value,
            "acquisition_channel": channel,
            "first_purchase_date": first_purchase.isoformat(),
            "last_purchase_date": last_purchase.isoformat(),
            "purchase_frequency": frequency,
            "nps_score": nps,
            "email_opt_in": random.random() < 0.72,
            "updated_at": datetime(2026, 3, 20, 8, 0, 0).isoformat(),
        })
    return rows


def generate_campaign_performance() -> list[dict[str, Any]]:
    """~60 campaigns spanning 2023-2026."""
    campaigns = [
        # Seasonal campaigns (repeat each year)
        ("Spring Garden Sale", "Email", "Garden & Outdoor", 3, 4),
        ("Summer DIY Festival", "Social", "Power Tools", 6, 7),
        ("Back to School Workshop", "In-Store", "Hand Tools", 8, 9),
        ("Fall Home Prep", "Email", "Paint & Finishes", 9, 10),
        ("Black Friday Blowout", "Display", "All", 11, 11),
        ("Holiday Gift Guide", "Email", "Storage & Organization", 12, 12),
        ("New Year Organization", "SMS", "Storage & Organization", 1, 1),
        ("Winter Plumbing Check", "Email", "Plumbing", 1, 2),
        # Segment-targeted campaigns
        ("Win-Back Campaign", "Email", "At-Risk", 0, 0),
        ("VIP Early Access", "SMS", "Premium", 0, 0),
        ("New Customer Welcome", "Email", "New", 0, 0),
        ("Loyalty Rewards Push", "Social", "Regular", 0, 0),
    ]

    rows = []
    campaign_counter = 0
    for year in range(2023, 2027):
        year_multiplier = {2023: 0.8, 2024: 1.0, 2025: 1.15, 2026: 1.3}[year]

        for name, ctype, target, start_month, end_month in campaigns:
            # For 2026, only include campaigns up to March
            if year == 2026 and start_month > 3:
                continue

            campaign_counter += 1
            cid = f"CMP-{year}-{campaign_counter:04d}"

            if start_month == 0:
                # Segment campaigns run for 2-4 weeks at random times
                sm = random.randint(1, 12 if year < 2026 else 3)
                start = date(year, sm, random.randint(1, 15))
                end = start + timedelta(days=random.randint(14, 28))
            else:
                start = date(year, start_month, 1)
                em = min(end_month, 12)
                # Last day of end_month
                if em == 12:
                    end = date(year, 12, 31)
                else:
                    end = date(year, em + 1, 1) - timedelta(days=1)

            if year == 2026 and end > date(2026, 3, 20):
                end = date(2026, 3, 20)

            base_impressions = random.randint(20000, 150000)
            impressions = int(base_impressions * year_multiplier)
            click_rate = random.uniform(0.01, 0.08)
            clicks = int(impressions * click_rate)
            conversion_rate = random.uniform(0.02, 0.12)
            conversions = int(clicks * conversion_rate)
            avg_order = random.uniform(45, 250)
            revenue = round(conversions * avg_order, 2)
            cost = round(random.uniform(500, 15000) * year_multiplier, 2)
            roi = round((revenue - cost) / cost, 2) if cost > 0 else 0

            rows.append({
                "campaign_id": cid,
                "campaign_name": f"{name} {year}",
                "campaign_type": ctype,
                "start_date": start.isoformat(),
                "end_date": end.isoformat(),
                "target_segment": target,
                "impressions": impressions,
                "clicks": clicks,
                "conversions": conversions,
                "revenue_attributed": revenue,
                "cost": cost,
                "roi": roi,
            })
    return rows


def generate_web_analytics(num_sessions: int = 200_000) -> list[dict[str, Any]]:
    """~200K web sessions from 2024-2026."""
    rows = []
    start_date = date(2024, 1, 1)
    end_date = date(2026, 3, 20)
    date_range_days = (end_date - start_date).days

    for _ in range(num_sessions):
        session_date = start_date + timedelta(days=random.randint(0, date_range_days))

        # 60% of sessions are from known customers
        if random.random() < 0.60:
            customer_id = random.randint(1, CUSTOMER_COUNT)
        else:
            customer_id = None

        device = random.choices(DEVICE_TYPES, weights=DEVICE_WEIGHTS, k=1)[0]
        landing = random.choice(LANDING_PAGES)
        pages = random.randint(1, 20)

        # Session duration correlated with pages viewed
        base_duration = pages * random.randint(15, 90)
        duration = min(base_duration, 1800)  # cap at 30 min

        products_viewed = max(0, pages - random.randint(1, 3))
        cart_adds = int(products_viewed * random.uniform(0, 0.4))
        converted = cart_adds > 0 and random.random() < 0.35

        # Store attribution (for click-and-collect or regional)
        store_id = random.choices(
            STORE_IDS,
            weights=[STORE_TRAFFIC_WEIGHTS[s] for s in STORE_IDS],
            k=1,
        )[0]

        rows.append({
            "session_id": str(uuid.uuid4()),
            "customer_id": customer_id,
            "session_date": session_date.isoformat(),
            "device_type": device,
            "landing_page": landing,
            "pages_viewed": pages,
            "session_duration_seconds": duration,
            "products_viewed": products_viewed,
            "cart_additions": cart_adds,
            "converted": converted,
            "store_id": store_id,
        })
    return rows


# ---------------------------------------------------------------------------
# BigQuery schema definitions
# ---------------------------------------------------------------------------

SCHEMAS = {
    "customer_segments": [
        bigquery.SchemaField("customer_id", "INTEGER", mode="REQUIRED"),
        bigquery.SchemaField("segment", "STRING", mode="REQUIRED"),
        bigquery.SchemaField("lifetime_value", "FLOAT"),
        bigquery.SchemaField("acquisition_channel", "STRING"),
        bigquery.SchemaField("first_purchase_date", "DATE"),
        bigquery.SchemaField("last_purchase_date", "DATE"),
        bigquery.SchemaField("purchase_frequency", "STRING"),
        bigquery.SchemaField("nps_score", "INTEGER"),
        bigquery.SchemaField("email_opt_in", "BOOLEAN"),
        bigquery.SchemaField("updated_at", "TIMESTAMP"),
    ],
    "campaign_performance": [
        bigquery.SchemaField("campaign_id", "STRING", mode="REQUIRED"),
        bigquery.SchemaField("campaign_name", "STRING", mode="REQUIRED"),
        bigquery.SchemaField("campaign_type", "STRING"),
        bigquery.SchemaField("start_date", "DATE"),
        bigquery.SchemaField("end_date", "DATE"),
        bigquery.SchemaField("target_segment", "STRING"),
        bigquery.SchemaField("impressions", "INTEGER"),
        bigquery.SchemaField("clicks", "INTEGER"),
        bigquery.SchemaField("conversions", "INTEGER"),
        bigquery.SchemaField("revenue_attributed", "FLOAT"),
        bigquery.SchemaField("cost", "FLOAT"),
        bigquery.SchemaField("roi", "FLOAT"),
    ],
    "web_analytics": [
        bigquery.SchemaField("session_id", "STRING", mode="REQUIRED"),
        bigquery.SchemaField("customer_id", "INTEGER"),
        bigquery.SchemaField("session_date", "DATE"),
        bigquery.SchemaField("device_type", "STRING"),
        bigquery.SchemaField("landing_page", "STRING"),
        bigquery.SchemaField("pages_viewed", "INTEGER"),
        bigquery.SchemaField("session_duration_seconds", "INTEGER"),
        bigquery.SchemaField("products_viewed", "INTEGER"),
        bigquery.SchemaField("cart_additions", "INTEGER"),
        bigquery.SchemaField("converted", "BOOLEAN"),
        bigquery.SchemaField("store_id", "INTEGER"),
    ],
}

GENERATORS = {
    "customer_segments": generate_customer_segments,
    "campaign_performance": generate_campaign_performance,
    "web_analytics": generate_web_analytics,
}


# ---------------------------------------------------------------------------
# BigQuery operations
# ---------------------------------------------------------------------------

def create_dataset(client: bigquery.Client, dataset_id: str, location: str) -> None:
    dataset_ref = bigquery.Dataset(f"{client.project}.{dataset_id}")
    dataset_ref.location = location
    dataset_ref.description = "Zava DIY marketing & CRM analytics data"
    try:
        client.create_dataset(dataset_ref)
        print(f"✅ Created dataset: {client.project}.{dataset_id}")
    except Exception as e:
        if "Already Exists" in str(e):
            print(f"ℹ️  Dataset already exists: {client.project}.{dataset_id}")
        else:
            raise


def load_table(
    client: bigquery.Client,
    dataset_id: str,
    table_name: str,
    schema: list[bigquery.SchemaField],
    rows: list[dict],
) -> None:
    table_ref = f"{client.project}.{dataset_id}.{table_name}"

    # Create or replace the table
    table = bigquery.Table(table_ref, schema=schema)
    table.description = {
        "customer_segments": "Customer segmentation data from CRM/marketing platform",
        "campaign_performance": "Marketing campaign results and ROI metrics",
        "web_analytics": "Website session and conversion data",
    }.get(table_name, "")

    client.delete_table(table_ref, not_found_ok=True)
    client.create_table(table)
    print(f"📋 Created table: {table_ref}")

    # Batch load via newline-delimited JSON (works on free tier)
    ndjson = "\n".join(json.dumps(row) for row in rows)
    data_file = io.BytesIO(ndjson.encode("utf-8"))

    job_config = bigquery.LoadJobConfig(
        source_format=bigquery.SourceFormat.NEWLINE_DELIMITED_JSON,
        schema=schema,
        write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE,
    )

    print(f"   ↳ Loading {len(rows):,} rows...")
    load_job = client.load_table_from_file(data_file, table_ref, job_config=job_config)
    load_job.result()  # Wait for completion

    print(f"✅ Loaded {len(rows):,} rows into {table_name}")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Seed BigQuery with Zava DIY marketing data")
    parser.add_argument("--project", required=True, help="GCP project ID")
    parser.add_argument("--dataset", default="zava_marketing", help="BigQuery dataset name")
    parser.add_argument("--location", default="US", help="BigQuery dataset location")
    parser.add_argument("--dry-run", action="store_true", help="Generate data but don't write to BigQuery")
    parser.add_argument("--table", choices=list(SCHEMAS.keys()), help="Only seed a specific table")
    args = parser.parse_args()

    tables_to_seed = [args.table] if args.table else list(SCHEMAS.keys())

    print(f"\n🏗️  Zava DIY — BigQuery Seed Data Generator")
    print(f"   Project:  {args.project}")
    print(f"   Dataset:  {args.dataset}")
    print(f"   Location: {args.location}")
    print(f"   Tables:   {', '.join(tables_to_seed)}")
    print(f"   Dry run:  {args.dry_run}\n")

    # Generate data
    all_data: dict[str, list[dict]] = {}
    for table_name in tables_to_seed:
        print(f"🔄 Generating {table_name}...")
        rows = GENERATORS[table_name]()
        all_data[table_name] = rows
        print(f"   ↳ Generated {len(rows):,} rows")

    if args.dry_run:
        print("\n🏁 Dry run complete. No data written to BigQuery.")
        for name, rows in all_data.items():
            print(f"   {name}: {len(rows):,} rows")
            if rows:
                print(f"   Sample: {rows[0]}")
        return

    # Write to BigQuery
    client = bigquery.Client(project=args.project)
    create_dataset(client, args.dataset, args.location)

    for table_name in tables_to_seed:
        print(f"\n📤 Loading {table_name}...")
        load_table(client, args.dataset, table_name, SCHEMAS[table_name], all_data[table_name])

    print(f"\n🎉 Done! All tables seeded in {args.project}.{args.dataset}")
    print(f"\n   Verify in BigQuery console:")
    print(f"   https://console.cloud.google.com/bigquery?project={args.project}")


if __name__ == "__main__":
    main()
