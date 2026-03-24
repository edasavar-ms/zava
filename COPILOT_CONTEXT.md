# Zava DIY - Project Context & Goals

## Owner
Eda Avar (edaavar@microsoft.com)

## What Is This
A personal **Microsoft Fabric demo environment** built around **Zava DIY**, a fictional home improvement retailer in Washington State. The goal is an elaborate, realistic, end-to-end data platform showcase with flowing data across multiple Fabric workloads.

## GitHub Repo
- **Repo**: https://github.com/edasavar-ms/zava (private)
- **Local path**: `C:\Users\edaavar\OneDrive - Microsoft\Documents\Repos\zava`
- **Source repo** (upstream reference, not actively used): `C:\Users\edaavar\OneDrive - Microsoft\Documents\Repos\ai-tour-26-zava-diy-dataset-plus-mcp`

## Azure Resources
- **PostgreSQL Server**: `zava-pg.postgres.database.azure.com` (Azure Database for PostgreSQL Flexible Server)
  - Resource group: `rg-zava`
  - Region: Australia East
  - Version: PostgreSQL 16, General Purpose (D2ds_v5)
  - Admin user: `postgresadmin`
  - Database: `zava`, schema: `retail`
  - Extensions: `vector` (pgvector), `wal_level=logical` (for CDC)
  - RLS user: `store_manager` (password: `StoreM@nager2026!`)
  - System Assigned Managed Identity: enabled

## The Zava DIY Dataset
- **8 stores** (7 physical in Washington State + 1 online)
- **50,000 customers**, **424 products** (9 categories), **~197K orders**, **~414K order items**, **3,392 inventory records**
- Historical data spanning 2020-2026 with realistic seasonal patterns, YoY growth, store-weighted distributions
- **Row-Level Security** per store manager (UUID-based)
- **Vector embeddings**: product images (512-dim) and descriptions (1536-dim) via pgvector
- **33% gross margin** model, 15% discount probability, store-specific order value multipliers
- **Order simulator** (`simulate_orders.py`) generates live CDC-ready orders for real-time mirroring

## Project Goals (Big Picture)
Build a comprehensive Fabric demo environment that showcases as many Fabric features as possible with realistic, flowing data:

### ✅ Completed
1. **PostgreSQL database** — Created and restored on Azure (`zava-pg`), fully verified
2. **Git repo** — `zava` repo created with curated files, reference data, personas, schema docs, T-SQL examples
3. **Order simulator** — Ready to run for live CDC data flow (`simulate_orders.py`)
4. **Fabric Mirroring (PostgreSQL)** — PostgreSQL mirrored into OneLake (CDC-based, near real-time) as `zava-pg`
5. **Semantic Model** — "Zava Retail" semantic model created in Fabric (Direct Lake mode, 8 tables, measures, relationships, Date table)
6. **BigQuery data source** — GCP project `zava-demo-2026`, dataset `zava_marketing` with 3 tables:
   - `customer_segments` (50K rows) — customer segmentation, CLV, NPS, acquisition channels
   - `campaign_performance` (43 rows) — marketing campaign results and ROI (2023-2026)
   - `web_analytics` (200K rows) — website sessions, conversions, device types (2024-2026)
   - Service account: `zava-fabric@zava-demo-2026.iam.gserviceaccount.com`
   - Key file: `~/zava-fabric-key.json` (do NOT commit to repo)
   - Seed script: `seed_bigquery.py`
7. **Fabric Mirroring (BigQuery)** — BigQuery mirrored into OneLake as `zava-bigquery`
8. **IoT Sensor Simulator** — `simulate_iot.py` sends temperature, foot traffic, and energy readings for all 8 stores to Fabric Eventstream `zava-iot-sensors`
   - Eventstream source: Custom endpoint `iot-sensor-feed` (SAS key auth)
   - Connection string stored in `.env.local` (gitignored)
   - 3 sensor types × 8 stores × 3 locations = ~69 events per batch
   - Supports continuous mode with configurable interval and alert rate
9. **Eventhouse / KQL Database** — `zava-iot` Eventhouse with `SensorReadings` table, fed from Eventstream destination `kql-iot-data`

### 🎯 Next Up
10. **Semantic Model Enhancements** — Add BigQuery tables (customer_segments, campaign_performance, web_analytics) to the semantic model with relationships and new measures
11. **Business Descriptions** — Add natural language descriptions to all tables, columns, and measures in the semantic model (critical for AI-readiness / ontology story)
12. **Analytics Data Agent** — Fabric AI agent connected to the unified semantic model for executive/analyst questions
13. **Operational Data Agent** — Fabric AI agent for store operations (inventory, IoT alerts, real-time questions)
14. **Power BI Reports** — Build retail analytics reports connected to the unified semantic model

### 🔮 Future / Aspirational
- **Git Integration** — Connect Fabric workspace to GitHub repo for source control of Fabric artifacts
- **Lakehouse** — Additional lakehouse for transformed/enriched data
- **Data pipelines** — Orchestration and transformations
- **Notebooks** — PySpark/Python analytics notebooks
- **AI/ML** — Leverage the vector embeddings for product similarity, recommendations
- **Personas** — 33 org personas defined in `data/personas.yaml` for realistic enterprise scenarios (RLS demos, per-user views)

## Demo Target: Woolworths (March 25, 2026)
**Key Message:** Ingest data from multiple sources → define business context via a unified semantic model (ontology) → make data AI-ready for agents and analytics.

**Architecture:** PostgreSQL (transactional) + BigQuery (marketing/CRM) + Eventstream (IoT sensors) → OneLake → Semantic Model → Data Agents

**Demo Flow:**
1. The Data Challenge — data is everywhere (3 different sources)
2. OneLake — bring it all together in one unified data lake
3. The Ontology — semantic model gives business meaning to raw data
4. AI Agents in Action — analytics agent + operational agent
5. The Woolworths Pitch — "replace Zava with your data"

## Repo Structure
```
zava/
├── README.md                  # Full overview of Zava business + demo
├── COPILOT_CONTEXT.md         # Project context for Copilot session continuity
├── DEPLOYMENT_GUIDE.md        # Step-by-step PostgreSQL setup on Azure
├── SIMULATOR_INSTRUCTIONS.md  # Order simulator usage
├── simulate_orders.py         # Live order simulator (CDC-ready, PostgreSQL)
├── simulate_iot.py            # IoT sensor simulator (Eventstream)
├── seed_bigquery.py           # BigQuery seed data generator
├── requirements.txt           # Python dependencies
├── pyproject.toml             # Python formatting config
├── data/
│   ├── zava_retail_2025_07_21_postgres_rls.backup
│   ├── reference_data.json    # Store configs, weights, RLS UUIDs, year growth
│   ├── product_data.json      # Full product catalog + embeddings
│   ├── personas.yaml          # 33 org personas
│   ├── org-chart.png
│   └── DATABASE_SCHEMA.md     # Detailed schema docs
├── docs/
│   ├── DATA_AGENT_INSTRUCTIONS.md  # Fabric AI agent setup + demo script
│   ├── SEMANTIC_MODEL_GUIDE.md     # Semantic model build walkthrough
│   ├── TSQL_EXAMPLES.md       # 20+ T-SQL queries for Fabric SQL analytics endpoint
│   ├── RLS_USER_GUIDE.md
│   └── row_level_security_guide.md
├── fabric/                    # Future: Fabric workspace artifacts (via Git integration)
├── powerbi/                   # Power BI Desktop project files (.pbip)
└── semantic-model/            # Future: Semantic model definitions
```

## GCP Resources (BigQuery)
- **Project**: `zava-demo-2026`
- **Dataset**: `zava_marketing`
- **Service Account**: `zava-fabric@zava-demo-2026.iam.gserviceaccount.com`
- **Key file**: `~/zava-fabric-key.json` (local only, not in repo)

## Key Decisions Made
- Using **Power BI Desktop project files (.pbip)** format for source control friendliness
- **T-SQL queries** target the Fabric SQL analytics endpoint (mirrored data), not PostgreSQL directly
- Repo is **private** on GitHub under `edasavar-ms`
- `AZURE_CDC` extension was not available on the server; `vector` and `wal_level=logical` are configured
- Database backup password differs from the original source repo (updated to `Zavagoose9785!`)
- **BigQuery** chosen as second data source to demonstrate cross-cloud ingestion (GCP → Fabric)
- **IoT Eventstream** for real-time data — uses Custom Endpoint with SAS key authentication
- Service account key file (`zava-fabric-key.json`) kept local only, never committed to repo

## How to Recreate Everything from Scratch
1. Follow `DEPLOYMENT_GUIDE.md` to create Azure PostgreSQL server and restore the database
2. Run `simulate_orders.py --continuous` for live order data flow
3. Set up Fabric Mirroring (PostgreSQL) to replicate into OneLake
4. Set up GCP project and run `seed_bigquery.py --project <PROJECT_ID>` to populate BigQuery
5. Set up Fabric Mirroring (BigQuery) with service account credentials
6. Create Eventstream (`zava-iot-sensors`) with Custom Endpoint source
7. Run `simulate_iot.py --continuous --interval 30` for live IoT data
8. Build/update semantic model with all data sources
9. Create data agents (Analytics + Operational)
