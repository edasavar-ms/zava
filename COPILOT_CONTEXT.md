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
3. **Order simulator** — Ready to run for live CDC data flow
4. **Fabric Mirroring** — PostgreSQL mirrored into OneLake (CDC-based, near real-time)

### 🎯 Next Up
5. **Semantic Model** — "Zava Retail" semantic model over the mirrored data
   - **Status**: Setting up Power BI Desktop (need older version for Direct Lake support)
   - **Connection**: SQL analytics endpoint → workspace "Zava" → "zava-pg" → DirectQuery mode
   - **Tables to import**: stores, customers, categories, product_types, products, orders, order_items, inventory (skip embedding tables)
   - **Save as**: .pbip project file in `powerbi/` folder named "Zava Retail"
   - **After tables load**: Set up relationships, DAX measures (Revenue, Cost, Gross Profit, Margin %, Orders, Units, AOV, Discounts, Inventory), Date table, then publish to Fabric (becomes Direct Lake automatically)
6. **Power BI Reports** — Build retail analytics reports using Power BI Desktop project files (.pbip), stored in the `powerbi/` folder of the repo
7. **Git Integration** — Connect the Fabric workspace to the `zava` GitHub repo for source control of Fabric artifacts

### 🔮 Future / Aspirational
- **Lakehouse** — Additional lakehouse for transformed/enriched data
- **Data pipelines** — Orchestration and transformations
- **Real-Time Analytics** — KQL database / Eventstream for live order monitoring
- **Notebooks** — PySpark/Python analytics notebooks
- **AI/ML** — Leverage the vector embeddings for product similarity, recommendations
- **Multiple data sources flowing into OneLake** — PostgreSQL is the first; goal is data from various sources sitting in OneLake
- **Personas** — 33 org personas defined in `data/personas.yaml` for realistic enterprise scenarios (RLS demos, per-user views)

## Repo Structure
```
zava/
├── README.md                  # Full overview of Zava business + demo
├── DEPLOYMENT_GUIDE.md        # Step-by-step PostgreSQL setup on Azure
├── SIMULATOR_INSTRUCTIONS.md  # Order simulator usage
├── simulate_orders.py         # Live order simulator (CDC-ready)
├── requirements.txt           # psycopg2-binary
├── pyproject.toml             # Python formatting config
├── data/
│   ├── zava_retail_2025_07_21_postgres_rls.backup
│   ├── reference_data.json    # Store configs, weights, RLS UUIDs, year growth
│   ├── product_data.json      # Full product catalog + embeddings
│   ├── personas.yaml          # 33 org personas
│   ├── org-chart.png
│   └── DATABASE_SCHEMA.md     # Detailed schema docs
├── docs/
│   ├── TSQL_EXAMPLES.md       # 20+ T-SQL queries for Fabric SQL analytics endpoint
│   ├── RLS_USER_GUIDE.md
│   └── row_level_security_guide.md
├── fabric/                    # Future: Fabric workspace artifacts
├── powerbi/                   # Future: .pbip project files
└── semantic-model/            # Future: Semantic model definitions
```

## Key Decisions Made
- Using **Power BI Desktop project files (.pbip)** format for source control friendliness
- **T-SQL queries** target the Fabric SQL analytics endpoint (mirrored data), not PostgreSQL directly
- Repo is **private** on GitHub under `edasavar-ms`
- `AZURE_CDC` extension was not available on the server; `vector` and `wal_level=logical` are configured
- Database backup password differs from the original source repo (updated to `Zavagoose9785!`)

## How to Recreate Everything from Scratch
1. Follow `DEPLOYMENT_GUIDE.md` to create Azure PostgreSQL server and restore the database
2. Run `simulate_orders.py --continuous` for live data flow
3. Set up Fabric Mirroring to replicate into OneLake
4. Build semantic model and Power BI reports
