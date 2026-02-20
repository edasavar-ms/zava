# Zava DIY - Demo Environment

A comprehensive Microsoft Fabric demo environment built around **Zava DIY**, a fictional home improvement retail company based in Washington State.

## 🏪 About Zava DIY

Zava DIY is a multi-store home improvement retailer with **7 physical stores** across Washington State and an **online channel**:

| Store | Location | Customer Share | Order Frequency | Order Value |
|-------|----------|---------------|-----------------|-------------|
| Seattle | Metro | 30% | 3.0x | 1.3x |
| Bellevue | Eastside | 25% | 2.6x | 1.2x |
| Tacoma | South Sound | 20% | 2.4x | 1.1x |
| Spokane | Eastern WA | 8% | 2.0x | 1.0x |
| Everett | North | 7% | 1.8x | 0.95x |
| Redmond | Tech Corridor | 6% | 1.6x | 0.9x |
| Kirkland | Eastside | 4% | 1.4x | 0.85x |
| Online | Statewide | 30% | 3.0x | 1.5x |

### Dataset Scale

| Table | Records | Description |
|-------|---------|-------------|
| Stores | 8 | Physical + online locations |
| Customers | 50,000 | Realistic demographic profiles |
| Products | 424 | Across 9 categories with embeddings |
| Orders | ~197K+ | Multi-year transaction history (2020-2026) |
| Order Items | ~414K+ | Detailed line items with pricing/discounts |
| Inventory | 3,392 | Per-store stock levels |

### Product Categories (9)

Hand Tools · Power Tools · Paint & Finishes · Hardware · Lumber & Building Materials · Electrical · Plumbing · Garden & Outdoor · Storage & Organization

Each category has **seasonal demand multipliers** reflecting Washington State patterns (e.g., Garden & Outdoor peaks in summer at 2.5x, drops to 0.3x in winter).

### Financial Model

- **33% gross margin** across all products
- **15% discount probability** per line item (5-25% range)
- **Year-over-year growth**: 2020 (1.0x) → 2026 (1.53x)
- Store-specific order value multipliers

### Security

- **Row-Level Security (RLS)** isolates data per store manager
- Each store has a unique UUID for RLS policies
- Super manager UUID `00000000-0000-0000-0000-000000000000` bypasses restrictions

### AI/ML Features

- **Product image embeddings** (512-dim, CLIP-ViT-Base-Patch32) via pgvector
- **Product description embeddings** (1536-dim, text-embedding-3-small) via pgvector
- Vector similarity search for product recommendations

---

## 📂 Repository Structure

```
zava/
├── README.md                  # This file
├── DEPLOYMENT_GUIDE.md        # Step-by-step Azure PostgreSQL setup
├── SIMULATOR_INSTRUCTIONS.md  # Order simulator usage guide
├── simulate_orders.py         # Live order simulator (CDC-ready)
├── requirements.txt           # Python dependencies
├── pyproject.toml             # Python linting/formatting config
├── data/
│   ├── zava_retail_2025_07_21_postgres_rls.backup  # PostgreSQL backup
│   ├── reference_data.json    # Store configs, weights, RLS UUIDs, year growth
│   ├── product_data.json      # Full product catalog + embeddings
│   ├── personas.yaml          # 33 organizational personas
│   ├── org-chart.png          # Org chart visualization
│   └── DATABASE_SCHEMA.md     # Detailed database schema documentation
├── docs/
│   ├── RLS_USER_GUIDE.md      # Row-Level Security user guide
│   └── row_level_security_guide.md  # RLS implementation details
├── fabric/                    # Fabric artifacts (mirroring, lakehouses, etc.)
├── powerbi/                   # Power BI Desktop project files (.pbip)
└── semantic-model/            # Semantic model definitions
```

## 🚀 Quick Start

### 1. Deploy PostgreSQL Database

Follow [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md) to create an Azure Database for PostgreSQL Flexible Server and restore the Zava database.

**TL;DR:**
```powershell
$server = "YOUR_SERVER"
$env:PGPASSWORD = "YOUR_PASSWORD"
$h = "$server.postgres.database.azure.com"

psql "host=$h port=5432 dbname=postgres user=postgresadmin sslmode=require" -c "CREATE DATABASE zava;"
psql "host=$h port=5432 dbname=zava user=postgresadmin sslmode=require" -c "CREATE EXTENSION IF NOT EXISTS vector;"
psql "host=$h port=5432 dbname=zava user=postgresadmin sslmode=require" -c "CREATE USER store_manager WITH PASSWORD 'StoreM@nager2026!'; GRANT CONNECT ON DATABASE zava TO store_manager;"
pg_restore --host=$h --port=5432 --username=postgresadmin --dbname=zava --no-owner --no-privileges --verbose "data\zava_retail_2025_07_21_postgres_rls.backup"
```

### 2. Simulate Live Orders

```powershell
pip install psycopg2-binary
python simulate_orders.py --continuous --interval 60 --batch-size 10
```

See [SIMULATOR_INSTRUCTIONS.md](SIMULATOR_INSTRUCTIONS.md) for full usage.

### 3. Mirror to Fabric

Connect your Azure PostgreSQL database to **Microsoft Fabric Mirroring** to replicate data into OneLake in near real-time via CDC.

### 4. Build Semantic Model & Reports

Use the `powerbi/` and `semantic-model/` folders to store Power BI Desktop project files (.pbip) connected to your mirrored data in Fabric.

---

## 📊 Demo Scenarios

This environment supports demos across the Microsoft Fabric platform:

- **Data Engineering**: Mirroring PostgreSQL → OneLake, lakehouse transformations
- **Real-Time Analytics**: CDC-powered live dashboards via the order simulator
- **Power BI**: Retail analytics, store performance, seasonal trends
- **AI/ML**: Vector search, product recommendations, semantic product discovery
- **Data Security**: Row-Level Security per store manager
- **Organizational Personas**: 33 personas for realistic enterprise scenarios

---

## 👥 Organizational Personas

Zava DIY has 33 defined personas across the organization (see `data/personas.yaml`):

- **Leadership**: CEO (Kayo Miwa), CTO (Carlos Slattery), CFO (Andre Lawson), CMO (Cecil Folk)
- **Technology**: App Dev Manager, Developers, CISO, Security Ops
- **Product & R&D**: CPO (Carola Poland), Product Dev Lead, R&D Lead
- **Operations**: Factory, Distribution, Field Services
- **Customer Service**: Contact Center Lead & Reps
- **Sales**: Sales Enablement Lead

---

## 🔧 Database Details

For full schema documentation including table structures, indexes, embedding details, and RLS policies, see [data/DATABASE_SCHEMA.md](data/DATABASE_SCHEMA.md).

For RLS configuration and usage, see [docs/RLS_USER_GUIDE.md](docs/RLS_USER_GUIDE.md).
