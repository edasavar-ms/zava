# Zava Retail — Semantic Model Build Guide

> **Microsoft Fabric (Direct Lake) → Power BI Desktop → Source Control**
>
> This guide walks you through building the **"Zava Retail"** semantic model. The model is created in the **Fabric web portal** (Direct Lake mode), then opened in **Power BI Desktop** for editing, and exported as a **.pbip** project file for source control.

---

## Table of Contents

1. [Prerequisites](#1-prerequisites)
2. [Create the Semantic Model in Fabric](#2-create-the-semantic-model-in-fabric)
3. [Open in Power BI Desktop](#3-open-in-power-bi-desktop)
4. [Configure the Model Layout](#4-configure-the-model-layout)
5. [Set Up Relationships (Star Schema)](#5-set-up-relationships-star-schema)
6. [Create the Date Table (DAX)](#6-create-the-date-table-dax)
7. [Create DAX Measures](#7-create-dax-measures)
8. [Format Columns and Measures](#8-format-columns-and-measures)
9. [Hide Technical Columns](#9-hide-technical-columns)
10. [Validate the Model](#10-validate-the-model)
11. [Export as Power BI Project (.pbip)](#11-export-as-power-bi-project-pbip)
12. [Ongoing Workflow](#12-ongoing-workflow)
13. [Appendix: Complete Measure Reference](#appendix-complete-measure-reference)

---

## 1. Prerequisites

| Requirement | Details |
|---|---|
| **Power BI Desktop** | June 2024 or later (for `.pbip` export and Fabric connectors) |
| **Fabric workspace access** | Member or Contributor role on the **"Zava"** workspace |
| **Mirrored database** | `zava-pg` must be running with CDC mirroring active |
| **Entra ID (Azure AD) account** | Your Microsoft account must have access to the SQL analytics endpoint |

> **Tip:** You do _not_ need the PostgreSQL password or direct database credentials. The SQL analytics endpoint uses your Entra ID identity.

### Background: The Zava DIY Data Estate

Zava DIY is a fictional home improvement retailer operating **8 stores** across Washington State (Seattle, Bellevue, Tacoma, Spokane, Everett, Redmond, Kirkland, and an Online store). The retail data lives in Azure PostgreSQL and is mirrored into Fabric via CDC-based mirroring. The data spans **2020–2026** with ~197K orders and ~414K line items across **9 product categories**:

- Hand Tools, Power Tools, Paint & Finishes, Hardware, Lumber & Building Materials, Electrical, Plumbing, Garden & Outdoor, Storage & Organization

For detailed query patterns and data exploration, see [`TSQL_EXAMPLES.md`](./TSQL_EXAMPLES.md).

---

## 2. Create the Semantic Model in Fabric

Direct Lake semantic models must be created in the **Fabric web portal** first — they cannot be created directly from Power BI Desktop.

### 2.1 — Create the Model

1. Open the [Microsoft Fabric portal](https://app.fabric.microsoft.com).
2. Navigate to the **Zava** workspace.
3. Click **+ New item** → **Semantic model**.
4. Name it **Zava Retail**.
5. Select the **`zava-pg`** SQL analytics endpoint as the data source.
6. The storage mode will automatically be set to **Direct Lake**.

### 2.2 — Select Tables

In the table selection screen, choose **only** these 8 tables from the `retail` schema:

- [x] `retail.stores`
- [x] `retail.customers`
- [x] `retail.categories`
- [x] `retail.product_types`
- [x] `retail.products`
- [x] `retail.orders`
- [x] `retail.order_items`
- [x] `retail.inventory`

> **Do NOT select:** Any tables ending in `_embeddings`, any `dbo` schema tables, or system views.

Click **Create** to generate the semantic model.

### Expected Row Counts (approximate)

| Table | Rows |
|---|---|
| `stores` | 8 |
| `customers` | 50,000 |
| `categories` | 9 |
| `product_types` | ~50 |
| `products` | 424 |
| `orders` | ~197,000 |
| `order_items` | ~414,000 |
| `inventory` | 3,392 |

---

## 3. Open in Power BI Desktop

### 3.1 — Open the Live Model

1. In the Fabric portal, open the **Zava Retail** semantic model.
2. Click **Open in Power BI Desktop** (or from Power BI Desktop: **File** → **Open report** → connect to the Fabric workspace and select the model).
3. Power BI Desktop opens with a **live connection** to the Fabric semantic model. Any changes you make will sync back to Fabric.

### 3.2 — Export as .pbip (for source control)

1. In Power BI Desktop, go to **File** → **Export** → **Power BI Project (.pbip)**.
2. Navigate to your repo's `powerbi/` folder:
   ```
   <repo-root>\powerbi\
   ```
3. Enter file name: **Zava Retail**.
4. When prompted, select **Keep connected to current semantic model**.
5. Click **Save**.

> **Note:** You are now editing the live Fabric semantic model through Power BI Desktop, with the .pbip files exported for source control. Continue with the steps below to build out the model.

---

## 4. Configure the Model Layout

1. Switch to **Model view** (click the model icon in the left sidebar — it looks like a diagram).
2. You should see all 8 tables laid out. Power BI may have auto-detected some relationships; we'll clean these up in the next step.
3. Arrange the tables in a **star schema** layout:

```
                    ┌────────────┐
                    │ categories │
                    └─────┬──────┘
                          │
              ┌───────────┴──────────┐
              │      product_types   │
              └───────────┬──────────┘
                          │
   ┌──────────┐    ┌──────┴─────┐    ┌───────────┐
   │  stores  │────│  products  │    │ customers  │
   └────┬─────┘    └──────┬─────┘    └──────┬─────┘
        │                 │                  │
        │          ┌──────┴──────┐           │
        ├──────────│ order_items │           │
        │          └──────┬──────┘           │
        │                 │                  │
        │          ┌──────┴──────┐           │
        ├──────────│   orders    │───────────┘
        │          └──────┬──────┘
        │                 │
   ┌────┴─────┐    ┌──────┴──────┐
   │inventory │    │    Date     │  ← (created in Step 6)
   └──────────┘    └─────────────┘
```

> **Tip:** Place `order_items` (the fact table) and `orders` in the center. Arrange dimension tables (`stores`, `products`, `categories`, `customers`, `Date`) around the perimeter.

---

## 5. Set Up Relationships (Star Schema)

First, **delete any auto-detected relationships** that don't match the list below. Right-click a relationship line → **Delete**.

Then create each relationship. To create a relationship:
1. In **Model view**, drag a column from one table to the matching column on another table, **or**
2. Go to **Home** → **Manage relationships** → **New…** and configure the dialog.

### 5.1 — Active Relationships

| # | From (Many side) | To (One side) | Cardinality | Status |
|---|---|---|---|---|
| 1 | `order_items[order_id]` | `orders[order_id]` | Many-to-One | **Active** |
| 2 | `order_items[product_id]` | `products[product_id]` | Many-to-One | **Active** |
| 3 | `order_items[store_id]` | `stores[store_id]` | Many-to-One | **Active** |
| 4 | `orders[customer_id]` | `customers[customer_id]` | Many-to-One | **Active** |
| 5 | `products[category_id]` | `categories[category_id]` | Many-to-One | **Active** |
| 6 | `products[product_type_id]` | `product_types[product_type_id]` | Many-to-One | **Active** |
| 7 | `inventory[store_id]` | `stores[store_id]` | Many-to-One | **Active** |
| 8 | `inventory[product_id]` | `products[product_id]` | Many-to-One | **Active** |

### 5.2 — Inactive Relationships

These relationships exist in the data but must be set to **Inactive** because another active relationship already connects through the `stores` table. Power BI only allows one active path between any two tables.

| # | From (Many side) | To (One side) | Cardinality | Status |
|---|---|---|---|---|
| 9 | `orders[store_id]` | `stores[store_id]` | Many-to-One | **Inactive** |
| 10 | `customers[primary_store_id]` | `stores[store_id]` | Many-to-One | **Inactive** |

**To create an inactive relationship:**
1. Create the relationship normally via **Manage relationships** → **New…**
2. At the bottom of the dialog, **uncheck** "Make this relationship active."
3. Click **OK**.

> **Why inactive?** `order_items` already has an active path to `stores` via `order_items[store_id]`. The `orders[store_id]` → `stores` and `customers[primary_store_id]` → `stores` relationships would create ambiguous paths. You can activate them on-demand in DAX using `USERELATIONSHIP()`.

### 5.3 — Verify Cross-Filter Direction

For all relationships, ensure the **Cross filter direction** is set to **Single** (the default). Bi-directional filtering should be avoided unless you have a specific need.

---

## 6. Create the Date Table (DAX)

A proper Date table is essential for time intelligence measures (YTD, YoY, MoM, etc.).

### 6.1 — Create the Table

1. Switch to **Data view** or stay in **Model view**.
2. Go to **Modeling** tab → **New table**.
3. Enter the following DAX in the formula bar:

```dax
Date =
VAR _StartDate = DATE(2020, 1, 1)
VAR _EndDate = DATE(2026, 12, 31)
RETURN
ADDCOLUMNS(
    CALENDAR(_StartDate, _EndDate),
    "Year", YEAR([Date]),
    "Quarter", QUARTER([Date]),
    "QuarterLabel", "Q" & FORMAT([Date], "Q") & " " & FORMAT([Date], "YYYY"),
    "Month", MONTH([Date]),
    "MonthName", FORMAT([Date], "MMMM"),
    "MonthShort", FORMAT([Date], "MMM"),
    "MonthYear", FORMAT([Date], "MMM YYYY"),
    "MonthYearSort", YEAR([Date]) * 100 + MONTH([Date]),
    "DayOfWeek", WEEKDAY([Date], 2),
    "DayName", FORMAT([Date], "dddd"),
    "WeekNumber", WEEKNUM([Date], 2),
    "IsWeekend", IF(WEEKDAY([Date], 2) >= 6, TRUE(), FALSE()),
    "FiscalYear", YEAR([Date])
)
```

> **Note:** `WEEKDAY([Date], 2)` uses Monday = 1, Sunday = 7 convention. `FiscalYear` equals calendar year (January start). Adjust if Zava's fiscal year differs.

### 6.2 — Mark as Date Table

1. In the **Data** pane, select the **Date** table.
2. Go to **Table tools** tab → **Mark as date table** → **Mark as date table**.
3. In the dialog, select the **Date** column as the date column.
4. Click **OK**.

This enables Power BI's built-in time intelligence and disables auto date/time hierarchies for this table.

### 6.3 — Create the Date Relationship

1. Switch to **Model view**.
2. Drag `orders[order_date]` to `Date[Date]`.
3. Verify the relationship:
   - **From:** `orders[order_date]` (Many)
   - **To:** `Date[Date]` (One)
   - **Active:** Yes
   - **Cross filter direction:** Single

### 6.4 — Sort Month Columns Correctly

Months need to sort by number, not alphabetically (so "February" comes after "January", not after "December"):

1. In **Data view**, select the **Date** table.
2. Click the **MonthName** column.
3. Go to **Column tools** → **Sort by column** → select **Month**.
4. Click the **MonthShort** column.
5. Go to **Column tools** → **Sort by column** → select **Month**.
6. Click the **MonthYear** column.
7. Go to **Column tools** → **Sort by column** → select **MonthYearSort**.
8. Click the **DayName** column.
9. Go to **Column tools** → **Sort by column** → select **DayOfWeek**.

### 6.5 — Hide Sort-Key Columns

Hide columns that are only used for sorting (right-click → **Hide in report view**):

- `Month` (number)
- `DayOfWeek` (number)
- `MonthYearSort`

---

## 7. Create DAX Measures

We'll organize all measures in a dedicated **Measures Table** to keep them separate from table columns.

### 7.1 — Create the Measures Table

1. Go to **Modeling** → **New table**.
2. Enter:

```dax
Measures Table = ROW("placeholder", 0)
```

3. Once created, **hide** the `placeholder` column (right-click → **Hide in report view**).

> This creates a lightweight table that serves as a home for all measures. The single-row placeholder has no impact on the model.

### 7.2 — Add Measures

For each measure below, select the **Measures Table** in the Data pane, then go to **Modeling** → **New measure** and enter the DAX formula.

---

#### Revenue & Cost Measures

```dax
Revenue = SUM(order_items[total_amount])
```

```dax
Cost = SUMX(order_items, order_items[quantity] * RELATED(products[cost]))
```

```dax
Gross Profit = [Revenue] - [Cost]
```

```dax
Margin % = DIVIDE([Gross Profit], [Revenue], 0)
```

---

#### Volume Measures

```dax
Orders = DISTINCTCOUNT(order_items[order_id])
```

> **Why `order_items[order_id]` instead of `COUNTROWS(orders)`?** Using `order_items` ensures the count respects filter context from product, category, or store slicers that filter `order_items` directly.

```dax
Units Sold = SUM(order_items[quantity])
```

```dax
AOV = DIVIDE([Revenue], [Orders], 0)
```

```dax
Items per Order = DIVIDE([Units Sold], [Orders], 0)
```

---

#### Discount Measures

```dax
Total Discount = SUM(order_items[discount_amount])
```

```dax
Discount Rate =
DIVIDE(
    COUNTROWS(FILTER(order_items, order_items[discount_percent] > 0)),
    COUNTROWS(order_items),
    0
)
```

```dax
Avg Discount % = AVERAGE(order_items[discount_percent])
```

---

#### Inventory Measures

```dax
Total Stock = SUM(inventory[stock_level])
```

```dax
Low Stock Products = COUNTROWS(FILTER(inventory, inventory[stock_level] < 10))
```

---

#### Customer Measures

```dax
Active Customers = DISTINCTCOUNT(orders[customer_id])
```

```dax
Total Customers = COUNTROWS(customers)
```

---

#### Time Intelligence Measures

> ⚠️ These measures **require** the Date table and the `orders[order_date]` → `Date[Date]` relationship to function.

```dax
Revenue YTD = TOTALYTD([Revenue], 'Date'[Date])
```

```dax
Revenue PY = CALCULATE([Revenue], SAMEPERIODLASTYEAR('Date'[Date]))
```

```dax
Revenue YoY % = DIVIDE([Revenue] - [Revenue PY], [Revenue PY], 0)
```

```dax
Revenue MoM = CALCULATE([Revenue], DATEADD('Date'[Date], -1, MONTH))
```

---

### 7.3 — Organize Measures into Display Folders

To group measures logically in the Data pane:

1. In **Data view** or **Report view**, select a measure in the **Measures Table**.
2. In the **Properties** pane (right side), set the **Display folder** field.

| Display Folder | Measures |
|---|---|
| `Revenue & Cost` | Revenue, Cost, Gross Profit, Margin % |
| `Volume` | Orders, Units Sold, AOV, Items per Order |
| `Discounts` | Total Discount, Discount Rate, Avg Discount % |
| `Inventory` | Total Stock, Low Stock Products |
| `Customers` | Active Customers, Total Customers |
| `Time Intelligence` | Revenue YTD, Revenue PY, Revenue YoY %, Revenue MoM |

---

## 8. Format Columns and Measures

### 8.1 — Currency Formatting

Select each column/measure, then in **Column tools** (for columns) or **Measure tools** (for measures), set the format:

| Item | Format | Decimal Places |
|---|---|---|
| `order_items[unit_price]` | Currency ($) | 2 |
| `order_items[discount_amount]` | Currency ($) | 2 |
| `order_items[total_amount]` | Currency ($) | 2 |
| `products[base_price]` | Currency ($) | 2 |
| `products[cost]` | Currency ($) | 2 |
| **Revenue** (measure) | Currency ($) | 2 |
| **Cost** (measure) | Currency ($) | 2 |
| **Gross Profit** (measure) | Currency ($) | 2 |
| **AOV** (measure) | Currency ($) | 2 |
| **Total Discount** (measure) | Currency ($) | 2 |
| **Revenue YTD** (measure) | Currency ($) | 2 |
| **Revenue PY** (measure) | Currency ($) | 2 |
| **Revenue MoM** (measure) | Currency ($) | 2 |

### 8.2 — Percentage Formatting

| Item | Format | Decimal Places |
|---|---|---|
| `order_items[discount_percent]` | Percentage (%) | 1 |
| **Margin %** (measure) | Percentage (%) | 1 |
| **Discount Rate** (measure) | Percentage (%) | 1 |
| **Avg Discount %** (measure) | Percentage (%) | 1 |
| **Revenue YoY %** (measure) | Percentage (%) | 1 |

### 8.3 — Whole Number Formatting

| Item | Format |
|---|---|
| **Orders** (measure) | Whole number, with thousands separator |
| **Units Sold** (measure) | Whole number, with thousands separator |
| **Total Stock** (measure) | Whole number, with thousands separator |
| **Low Stock Products** (measure) | Whole number |
| **Active Customers** (measure) | Whole number, with thousands separator |
| **Total Customers** (measure) | Whole number, with thousands separator |
| **Items per Order** (measure) | Decimal number, 1 decimal place |

---

## 9. Hide Technical Columns

Hide columns that are needed for relationships or internal logic but should not appear in report visuals.

**Right-click** each column → **Hide in report view** (or select multiple and hide via the Properties pane).

### Columns to Hide

| Table | Columns to Hide | Reason |
|---|---|---|
| `stores` | `rls_user_id` | Internal RLS identifier — not for reporting |
| `stores` | `store_id` | Surrogate key — use `store_name` instead |
| `customers` | `customer_id` | Surrogate key |
| `customers` | `primary_store_id` | Foreign key |
| `categories` | `category_id` | Surrogate key |
| `categories` | `seasonal_multipliers` | JSON array — not useful in visuals |
| `product_types` | `product_type_id` | Surrogate key |
| `product_types` | `category_id` | Foreign key |
| `products` | `product_id` | Surrogate key |
| `products` | `category_id` | Foreign key |
| `products` | `product_type_id` | Foreign key |
| `orders` | `order_id` | Surrogate key |
| `orders` | `customer_id` | Foreign key |
| `orders` | `store_id` | Foreign key |
| `order_items` | `order_item_id` | Surrogate key |
| `order_items` | `order_id` | Foreign key |
| `order_items` | `product_id` | Foreign key |
| `order_items` | `store_id` | Foreign key |
| `inventory` | `inventory_id` | Surrogate key |
| `inventory` | `store_id` | Foreign key |
| `inventory` | `product_id` | Foreign key |
| `Date` | `FiscalYear` | Same as Year (hide to reduce clutter) |

> **Note:** Hidden columns are still available for use in DAX formulas and relationships — they just don't show up in the report field list. Sort-key columns (`Month`, `DayOfWeek`, `MonthYearSort`) should already be hidden from Step 6.5.

---

## 10. Validate the Model

Before saving, run through these checks:

### 10.1 — Relationship Validation

1. In **Model view**, verify you see **10 total relationships** (8 active + 2 inactive).
2. Active relationships show as solid lines; inactive show as dashed lines.
3. Hover over each line to confirm the columns and cardinality are correct.

### 10.2 — Measure Spot Checks

Switch to **Report view** and create a quick table visual to test:

1. **Revenue by Store**: Drag `stores[store_name]` and **Revenue** to a table visual. You should see 8 rows with revenue values.
2. **Orders by Category**: Drag `categories[category_name]` and **Orders**. Verify 9 categories appear.
3. **Revenue YTD**: Add a date slicer with `Date[Year]`, select **2024**, and check that **Revenue YTD** accumulates correctly month by month.
4. **Margin %**: Should be approximately **33%** across most slices (this is the business model's target margin).
5. **Discount Rate**: Should be approximately **15%** (the configured discount probability).

### 10.3 — Time Intelligence Check

1. Create a line chart: Axis = `Date[MonthYear]`, Values = **Revenue** and **Revenue PY**.
2. Verify that Revenue PY shows the same pattern shifted back 12 months.
3. Check **Revenue YoY %** — expected pattern is growth from 2020 → 2026 with a dip in 2023:
   - 2020: baseline (1.0×)
   - 2021–2022: growth
   - 2023: dip
   - 2024–2026: recovery and growth up to ~1.53×

Delete test visuals after validation.

---

## 11. Export as Power BI Project (.pbip)

After completing your model changes, re-export to update the .pbip files for source control.

### 11.1 — Export

1. In Power BI Desktop, go to **File** → **Export** → **Power BI Project (.pbip)**.
2. Navigate to your repo's `powerbi/` folder:
   ```
   <repo-root>\powerbi\
   ```
3. Enter file name: **Zava Retail**.
4. When prompted, select **Keep connected to current semantic model**.
5. Click **Save**.

This creates (or updates) the following structure:

```
powerbi/
├── Zava Retail.pbip
├── Zava Retail.Dataset/
│   ├── definition/
│   │   ├── model.tmdl
│   │   ├── tables/
│   │   │   ├── Date.tmdl
│   │   │   ├── Measures Table.tmdl
│   │   │   ├── order_items.tmdl
│   │   │   ├── orders.tmdl
│   │   │   ├── stores.tmdl
│   │   │   ├── customers.tmdl
│   │   │   ├── products.tmdl
│   │   │   ├── categories.tmdl
│   │   │   ├── product_types.tmdl
│   │   │   └── inventory.tmdl
│   │   └── relationships.tmdl
│   └── definition.pbidataset
├── Zava Retail.Report/
│   ├── definition/
│   │   └── ...
│   └── definition.pbireport
```

> **Tip:** The `*.tmdl` files are human-readable text files that diff cleanly in Git. Commit the entire `powerbi/` folder to source control.

---

## 12. Ongoing Workflow

Since the semantic model lives in Fabric and you edit via a live connection, the workflow is:

### Making Changes
1. Open the **Zava Retail** semantic model in **Power BI Desktop** (via the Fabric portal or the `.pbip` file).
2. Make your changes (add measures, update relationships, etc.).
3. Changes are **saved to Fabric automatically** via the live connection.
4. Re-export: **File** → **Export** → **Power BI Project (.pbip)** to update the source-controlled files.
5. Commit and push the updated `.pbip` files to Git.

### Direct Lake — How It Works
- The semantic model reads directly from the **Parquet files in OneLake** — no data import, no gateway, no query delegation to SQL.
- As CDC mirroring updates the Parquet files from PostgreSQL, the semantic model sees the new data automatically.
- The model appears in the **Zava** workspace alongside the `zava-pg` mirrored database.

### Verifying Direct Lake Status
1. Open the **Zava** workspace in the Fabric portal.
2. Click the **Zava Retail** semantic model.
3. Go to **Settings** (gear icon) → **Manage Direct Lake**.
4. Verify the status shows **Direct Lake** mode and the tables are mapped correctly.

### Testing
1. From the semantic model, click **Create a report** → **Auto-create** to generate a quick validation report.
2. Alternatively, open the model in the **Web modeling** experience to verify relationships, measures, and table structures.

---

## Appendix: Complete Measure Reference

All measures are housed in the **Measures Table**.

### Revenue & Cost

| Measure | DAX | Format | Display Folder |
|---|---|---|---|
| Revenue | `SUM(order_items[total_amount])` | Currency ($), 2 dp | Revenue & Cost |
| Cost | `SUMX(order_items, order_items[quantity] * RELATED(products[cost]))` | Currency ($), 2 dp | Revenue & Cost |
| Gross Profit | `[Revenue] - [Cost]` | Currency ($), 2 dp | Revenue & Cost |
| Margin % | `DIVIDE([Gross Profit], [Revenue], 0)` | Percentage (%), 1 dp | Revenue & Cost |

### Volume

| Measure | DAX | Format | Display Folder |
|---|---|---|---|
| Orders | `DISTINCTCOUNT(order_items[order_id])` | Whole number | Volume |
| Units Sold | `SUM(order_items[quantity])` | Whole number | Volume |
| AOV | `DIVIDE([Revenue], [Orders], 0)` | Currency ($), 2 dp | Volume |
| Items per Order | `DIVIDE([Units Sold], [Orders], 0)` | Decimal, 1 dp | Volume |

### Discounts

| Measure | DAX | Format | Display Folder |
|---|---|---|---|
| Total Discount | `SUM(order_items[discount_amount])` | Currency ($), 2 dp | Discounts |
| Discount Rate | `DIVIDE(COUNTROWS(FILTER(order_items, order_items[discount_percent] > 0)), COUNTROWS(order_items), 0)` | Percentage (%), 1 dp | Discounts |
| Avg Discount % | `AVERAGE(order_items[discount_percent])` | Percentage (%), 1 dp | Discounts |

### Inventory

| Measure | DAX | Format | Display Folder |
|---|---|---|---|
| Total Stock | `SUM(inventory[stock_level])` | Whole number | Inventory |
| Low Stock Products | `COUNTROWS(FILTER(inventory, inventory[stock_level] < 10))` | Whole number | Inventory |

### Customers

| Measure | DAX | Format | Display Folder |
|---|---|---|---|
| Active Customers | `DISTINCTCOUNT(orders[customer_id])` | Whole number | Customers |
| Total Customers | `COUNTROWS(customers)` | Whole number | Customers |

### Time Intelligence

| Measure | DAX | Format | Display Folder |
|---|---|---|---|
| Revenue YTD | `TOTALYTD([Revenue], 'Date'[Date])` | Currency ($), 2 dp | Time Intelligence |
| Revenue PY | `CALCULATE([Revenue], SAMEPERIODLASTYEAR('Date'[Date]))` | Currency ($), 2 dp | Time Intelligence |
| Revenue YoY % | `DIVIDE([Revenue] - [Revenue PY], [Revenue PY], 0)` | Percentage (%), 1 dp | Time Intelligence |
| Revenue MoM | `CALCULATE([Revenue], DATEADD('Date'[Date], -1, MONTH))` | Currency ($), 2 dp | Time Intelligence |

---

## Related Documentation

| Document | Description |
|---|---|
| [`TSQL_EXAMPLES.md`](./TSQL_EXAMPLES.md) | T-SQL query patterns for the SQL analytics endpoint — useful for validating data and understanding the schema |
| [`RLS_USER_GUIDE.md`](./RLS_USER_GUIDE.md) | Row-level security user credentials and store manager UUID mappings |
| [`row_level_security_guide.md`](./row_level_security_guide.md) | Technical RLS implementation details for the PostgreSQL source |

---

_Last updated: March 2026_
