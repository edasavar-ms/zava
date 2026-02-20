# Zava Database - Azure PostgreSQL Deployment Guide

## Quick Deployment Cheat Sheet

Complete steps to deploy the Zava retail database from scratch on a new Azure tenant.

---

## Step 1: Create Azure Database for PostgreSQL Flexible Server

1. Go to **Azure Portal** → Create a resource → **Azure Database for PostgreSQL Flexible Server**
2. Configure:

   | Setting             | Value                              |
   | ------------------- | ---------------------------------- |
   | Resource Group      | Create new (e.g. `rg-zava`)        |
   | Server name         | Something unique (e.g. `zava-pg`)  |
   | Region              | Australia East                     |
   | PostgreSQL version   | 16                                 |
   | Workload type       | **General Purpose** (required for Fabric mirroring) |
   | Compute             | D2ds_v5 (2 vCores)                 |
   | Authentication      | PostgreSQL authentication           |
   | Admin username      | `postgresadmin`                     |
   | Admin password      | Choose a strong password            |

3. **Networking tab**:
   - ✅ Public access
   - ✅ Allow public access from any Azure service
   - ➕ Add your current client IP

4. Click **Review + Create** → **Create** (~5 min)

> **Important:** Use General Purpose tier (not Burstable) if you plan to use Fabric Mirroring.

---

## Step 2: Configure Server Parameters

In Azure Portal → your server → **Server parameters**:

| Parameter          | Value                        |
| ------------------ | ---------------------------- |
| `azure.extensions` | Enable **VECTOR** and **AZURE_CDC** |
| `wal_level`        | `logical`                    |

Click **Save** (server will restart).

---

## Step 3: Enable System Assigned Managed Identity

1. Go to your server → **Identity** (under Security)
2. Turn on **System Assigned Managed Identity**
3. Click **Save**

---

## Step 4: Ensure PostgreSQL Client Tools Are Installed

```powershell
# Check if already installed
psql --version

# If not found, install:
winget install PostgreSQL.PostgreSQL.17

# If installed but not recognised, add to PATH:
$env:Path += ";C:\Program Files\PostgreSQL\17\bin"
# To make permanent:
[Environment]::SetEnvironmentVariable("Path", "$([Environment]::GetEnvironmentVariable('Path', 'User'));C:\Program Files\PostgreSQL\17\bin", "User")
```

---

## Step 5: Create Database and Extensions

Replace `<YOUR_SERVER>` and `<YOUR_PASSWORD>` with your values.

```powershell
$env:PGPASSWORD = "<YOUR_PASSWORD>"

# Create the zava database
psql "host=<YOUR_SERVER>.postgres.database.azure.com port=5432 dbname=postgres user=postgresadmin sslmode=require" -c "CREATE DATABASE zava;"

# Enable pgvector extension
psql "host=<YOUR_SERVER>.postgres.database.azure.com port=5432 dbname=zava user=postgresadmin sslmode=require" -c "CREATE EXTENSION IF NOT EXISTS vector;"

# Create store_manager user (for Row Level Security)
psql "host=<YOUR_SERVER>.postgres.database.azure.com port=5432 dbname=zava user=postgresadmin sslmode=require" -c "
CREATE USER store_manager WITH PASSWORD 'StoreM@nager2026!';
GRANT CONNECT ON DATABASE zava TO store_manager;
"
```

---

## Step 6: Restore the Backup

```powershell
$env:PGPASSWORD = "<YOUR_PASSWORD>"

pg_restore --host=<YOUR_SERVER>.postgres.database.azure.com `
  --port=5432 `
  --username=postgresadmin `
  --dbname=zava `
  --no-owner `
  --no-privileges `
  --verbose `
  "C:\Users\edaavar\OneDrive - Microsoft\Documents\Repos\zava\data\zava_retail_2025_07_21_postgres_rls.backup"
```

> You may see 1 warning about `pg_diskann` extension — this is safe to ignore.

---

## Step 7: Verify

```powershell
$env:PGPASSWORD = "<YOUR_PASSWORD>"

psql "host=<YOUR_SERVER>.postgres.database.azure.com port=5432 dbname=zava user=postgresadmin sslmode=require" -c "
SELECT 'stores' as tbl, count(*) FROM retail.stores
UNION ALL SELECT 'customers', count(*) FROM retail.customers
UNION ALL SELECT 'products', count(*) FROM retail.products
UNION ALL SELECT 'orders', count(*) FROM retail.orders
UNION ALL SELECT 'order_items', count(*) FROM retail.order_items
UNION ALL SELECT 'inventory', count(*) FROM retail.inventory;
"
```

Expected results:

| Table       | Rows    |
| ----------- | ------- |
| stores      | 8       |
| customers   | 50,000  |
| products    | 424     |
| orders      | ~197K+  |
| order_items | ~414K+  |
| inventory   | 3,392   |

---

## Step 8: Connect to Microsoft Fabric (Mirroring)

1. Go to **app.fabric.microsoft.com** → your workspace
2. **+ New item** → **Mirrored Database** → **Azure Database for PostgreSQL**
3. Connection details:
   - Server: `<YOUR_SERVER>.postgres.database.azure.com`
   - Database: `zava`
   - Username: `postgresadmin`
   - Password: your password
   - Data Gateway: None (public access)
   - Privacy Level: Organizational
4. Select `retail` schema tables → **Start Mirroring**

---

## Step 9: Simulate Live Data (Optional)

Install dependency and run the order simulator:

```powershell
py -m pip install psycopg2-binary
```

Before running, update the `DB_CONFIG` in `simulate_orders.py` with your new server name and password.

```powershell
cd "C:\Users\edaavar\OneDrive - Microsoft\Documents\Repos\zava"

# Single batch test
py simulate_orders.py

# Continuous mode (new orders every 60s)
py simulate_orders.py --continuous

# Busy day simulation
py simulate_orders.py --continuous --interval 30 --batch-size 20
```

See `SIMULATOR_INSTRUCTIONS.md` for full usage details.

---

## All-in-One Script (Steps 5-6)

Copy this block and replace the two placeholder values to run everything at once:

```powershell
$server = "<YOUR_SERVER>"    # e.g. zava-pg
$env:PGPASSWORD = "<YOUR_PASSWORD>"
$host = "$server.postgres.database.azure.com"
$repo = "C:\Users\edaavar\OneDrive - Microsoft\Documents\Repos\zava"

psql "host=$host port=5432 dbname=postgres user=postgresadmin sslmode=require" -c "CREATE DATABASE zava;"
psql "host=$host port=5432 dbname=zava user=postgresadmin sslmode=require" -c "CREATE EXTENSION IF NOT EXISTS vector;"
psql "host=$host port=5432 dbname=zava user=postgresadmin sslmode=require" -c "CREATE USER store_manager WITH PASSWORD 'StoreM@nager2026!'; GRANT CONNECT ON DATABASE zava TO store_manager;"
pg_restore --host=$host --port=5432 --username=postgresadmin --dbname=zava --no-owner --no-privileges --verbose "$repo\data\zava_retail_2025_07_21_postgres_rls.backup"
psql "host=$host port=5432 dbname=zava user=postgresadmin sslmode=require" -c "SELECT 'stores' as tbl, count(*) FROM retail.stores UNION ALL SELECT 'customers', count(*) FROM retail.customers UNION ALL SELECT 'products', count(*) FROM retail.products UNION ALL SELECT 'orders', count(*) FROM retail.orders UNION ALL SELECT 'order_items', count(*) FROM retail.order_items;"
```
