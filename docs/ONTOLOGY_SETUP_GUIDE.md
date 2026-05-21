# Zava DIY — Fabric IQ Ontology Setup Guide

> **Goal:** Define a business ontology that connects the Zava Retail semantic model, BigQuery marketing data, and IoT sensor data into a unified, AI-ready knowledge layer using Microsoft Fabric IQ Ontology (Preview).

---

## Prerequisites

| Requirement | Details |
|---|---|
| **Fabric workspace** | "Zava" workspace with F2+ capacity |
| **Tenant settings** | Ontology (preview) and Data agents must be enabled in Admin portal |
| **Existing items** | `Zava Retail` semantic model, `zava-bigquery` mirrored DB, `zava-iot` Eventhouse |

> ⚠️ If you don't see "Ontology" in the **+ New Item** menu, your tenant admin needs to enable it under **Tenant settings** → search for **"Ontology"**.

---

## Step 1: Create the Ontology

1. Go to your **Zava workspace** → **+ New item** → **Ontology (preview)**
2. Name it: **`Zava_Retail_Ontology`** (no spaces or dashes — use underscores)
3. Click **Create**

---

## Step 2: Generate Entity Types from Semantic Model

This gives you a head start by importing your existing model structure.

1. In the ontology editor, click **Generate from semantic model**
2. Select **`Zava Retail`** semantic model
3. Fabric will auto-create entity types for your existing tables:
   - `Customer`, `Store`, `Product`, `Category`, `ProductType`, `Order`, `OrderItem`, `Inventory`
4. It will also import the existing relationships between them
5. Review and **Save**

> 💡 This imports the structure from your semantic model — the entities, properties (columns), and relationships are all scaffolded automatically.

---

## Step 3: Add BigQuery Entity Types (Manual)

Now add the 3 entity types from BigQuery that aren't in the semantic model.

### 3a. CustomerSegment

1. Click **Add entity type** → name it **`CustomerSegment`**
2. Go to **Bindings** tab → **Add data to entity type**
3. Select source: **`zava-bigquery`** (mirrored database) → table **`customer_segments`**
4. Map properties:

| Property Name | Column | Type | Key? |
|---|---|---|---|
| `customer_id` | customer_id | Integer | ✅ **Key** |
| `segment` | segment | String | |
| `lifetime_value` | lifetime_value | Double | |
| `acquisition_channel` | acquisition_channel | String | |
| `first_purchase_date` | first_purchase_date | Date | |
| `last_purchase_date` | last_purchase_date | Date | |
| `purchase_frequency` | purchase_frequency | String | |
| `nps_score` | nps_score | Integer | |
| `email_opt_in` | email_opt_in | Boolean | |

5. Click **Save**

### 3b. Campaign

1. Click **Add entity type** → name it **`Campaign`**
2. **Bindings** → source: **`zava-bigquery`** → table **`campaign_performance`**
3. Map properties:

| Property Name | Column | Type | Key? |
|---|---|---|---|
| `campaign_id` | campaign_id | String | ✅ **Key** |
| `campaign_name` | campaign_name | String | |
| `campaign_type` | campaign_type | String | |
| `start_date` | start_date | Date | |
| `end_date` | end_date | Date | |
| `target_segment` | target_segment | String | |
| `impressions` | impressions | Integer | |
| `clicks` | clicks | Integer | |
| `conversions` | conversions | Integer | |
| `revenue_attributed` | revenue_attributed | Double | |
| `cost` | cost | Double | |
| `roi` | roi | Double | |

4. Click **Save**

### 3c. WebSession

1. Click **Add entity type** → name it **`WebSession`**
2. **Bindings** → source: **`zava-bigquery`** → table **`web_analytics`**
3. Map properties:

| Property Name | Column | Type | Key? |
|---|---|---|---|
| `session_id` | session_id | String | ✅ **Key** |
| `customer_id` | customer_id | Integer | |
| `session_date` | session_date | Date | |
| `device_type` | device_type | String | |
| `landing_page` | landing_page | String | |
| `pages_viewed` | pages_viewed | Integer | |
| `session_duration_seconds` | session_duration_seconds | Integer | |
| `products_viewed` | products_viewed | Integer | |
| `cart_additions` | cart_additions | Integer | |
| `converted` | converted | Boolean | |
| `store_id` | store_id | Integer | |

4. Click **Save**

### 3d. SensorReading (Real-Time IoT)

1. Click **Add entity type** → name it **`SensorReading`**
2. **Bindings** → source: **`zava-iot`** (Eventhouse/KQL database) → table **`SensorReadings`**
3. Map properties:

| Property Name | Column | Type | Key? | Binding Type |
|---|---|---|---|---|
| `event_id` | event_id | String | ✅ **Key** | Time series |
| `store_id` | store_id | Integer | | Time series |
| `store_name` | store_name | String | | Time series |
| `sensor_type` | sensor_type | String | | Time series |
| `location_in_store` | location_in_store | String | | Time series |
| `value` | value | Double | | Time series |
| `unit` | unit | String | | Time series |
| `timestamp` | timestamp | DateTime | | Time series |
| `alert_level` | alert_level | String | | Time series |

4. Click **Save**

> 💡 Use **Time series** binding type for SensorReading since the data is continuously streaming.

---

## Step 4: Define Cross-Source Relationship Types

This is the **key demo moment** — connecting entities across different data sources.

### Relationship Map

```
  ┌──────────────┐   has segment    ┌──────────────────┐
  │   Customer   │ ────────────────►│ CustomerSegment   │
  │ (Semantic    │                  │ (BigQuery)        │
  │  Model)      │   browsed in    ┌──────────────────┐
  │              │ ────────────────►│ WebSession        │
  └──────┬───────┘                  │ (BigQuery)        │
         │                          └──────────────────┘
         │ shops at
         ▼
  ┌──────────────┐   monitored by   ┌──────────────────┐
  │    Store     │ ────────────────►│ SensorReading     │
  │ (Semantic    │                  │ (KQL/Eventhouse)  │
  │  Model)      │   attributed to  ┌──────────────────┐
  │              │ ◄────────────────│ WebSession        │
  └──────────────┘                  │ (BigQuery)        │
                                    └──────────────────┘
  ┌──────────────┐   targeted
  │  Campaign    │ - - - - - - - -► CustomerSegment
  │ (BigQuery)   │   (by segment name — conceptual link)
  └──────────────┘
```

### 4a. Customer → CustomerSegment ("has segment")

1. Click **Add relationship** 
2. **Name:** `has_segment`
3. **Source entity type:** `Customer`
4. **Target entity type:** `CustomerSegment`
5. **Binding table:** `customer_segments` (from `zava-bigquery`)
6. **Source key:** `customer_id` (maps to Customer's `customer_id`)
7. **Target key:** `customer_id` (maps to CustomerSegment's `customer_id`)
8. **Save**

> This links every customer to their marketing segment, CLV, and NPS score — **connecting transactional data (PostgreSQL) to CRM data (BigQuery)**.

### 4b. Customer → WebSession ("browsed")

1. **Add relationship**
2. **Name:** `browsed`
3. **Source:** `Customer` → **Target:** `WebSession`
4. **Binding table:** `web_analytics` (from `zava-bigquery`)
5. **Source key:** `customer_id` → **Target key:** `customer_id`
6. **Save**

> Links customers to their web browsing behaviour. Note: ~40% of web sessions are anonymous (null customer_id) — these won't have a relationship instance.

### 4c. Store → SensorReading ("monitored by")

1. **Add relationship**
2. **Name:** `monitored_by`
3. **Source:** `Store` → **Target:** `SensorReading`
4. **Binding table:** `SensorReadings` (from `zava-iot` KQL database)
5. **Source key:** `store_id` → **Target key:** `store_id`
6. **Save**

> This is the real-time connection — **links physical stores to their live IoT sensor data**, enabling the operational agent to answer "What's the temperature in the Seattle garden section right now?"

### 4d. Store → WebSession ("attributed to")

1. **Add relationship**
2. **Name:** `web_attributed_to`
3. **Source:** `Store` → **Target:** `WebSession`
4. **Binding table:** `web_analytics` (from `zava-bigquery`)
5. **Source key:** `store_id` → **Target key:** `store_id`
6. **Save**

> Links stores to web sessions attributed to them (click-and-collect, regional browsing).

### 4e. Campaign → CustomerSegment ("targeted") — Optional/Conceptual

This one is trickier because the link is `target_segment` (string) → `segment` (string), not an ID-based FK. Depending on the ontology UI:

1. **Add relationship**
2. **Name:** `targeted`
3. **Source:** `Campaign` → **Target:** `CustomerSegment`
4. **Binding table:** You may need to skip this if the ontology requires ID-based keys
5. If it supports string matching: **Source key:** `target_segment` → **Target key:** `segment`

> If this doesn't work in the UI, you can describe it in the agent instructions instead. The conceptual link still exists even if it's not formally bound.

---

## Step 5: Review the Ontology Graph

After saving all entities and relationships:

1. Switch to the **Graph view** in the ontology editor
2. You should see all entity types as nodes with relationship arrows connecting them
3. Verify the cross-source connections are visible:
   - Semantic model entities (blue?) connected to BigQuery entities
   - Store connected to KQL/IoT entities
4. This graph is **great for the demo** — screenshot or show it live

---

## Step 6: Connect the Ontology to a Data Agent

1. Go to **Zava workspace** → **+ New** → **Data Agent**
2. Name it: **`Zava Retail Assistant`**
3. Add data sources (up to 5):
   - **`Zava_Retail_Ontology`** (the ontology you just created)
   - **`Zava Retail`** semantic model (for DAX queries on transactional data)
   - **`zava-iot`** KQL database (for real-time sensor queries)
4. Add agent instructions (see `docs/DATA_AGENT_INSTRUCTIONS.md` as a base, expand with BigQuery + IoT context)
5. **Publish**

### Expanded Agent Instructions (add to existing)

```
## Additional Data Sources

### Customer Segments (from BigQuery / CRM)
- 50,000 customers segmented into: Premium (10%), Regular (40%), Budget (20%), New (15%), At-Risk (10%), Churned (5%)
- Each customer has a Lifetime Value (CLV), NPS score, acquisition channel, and purchase frequency
- Acquisition channels: In-Store, Online, Referral, Social Media, Search

### Marketing Campaigns (from BigQuery / CRM)
- ~43 campaigns spanning 2023-2026 across types: Email, SMS, Social, In-Store, Display
- Key seasonal campaigns: Spring Garden Sale, Summer DIY Festival, Black Friday Blowout, Holiday Gift Guide
- Track impressions, clicks, conversions, revenue attributed, cost, and ROI

### Web Analytics (from BigQuery / CRM)
- ~200K web sessions from 2024-2026
- 60% from known customers, 40% anonymous
- Device split: Mobile 50%, Desktop 35%, Tablet 15%
- Track pages viewed, session duration, cart additions, and conversions

### IoT Sensor Data (from Eventhouse / Real-Time)
- Temperature (°F), foot traffic (people/hr), and energy usage (kWh) across all 8 stores
- Readings every 5 minutes from multiple locations per store (entrance, garden, warehouse, checkout, etc.)
- Alert levels: normal, warning, critical
- Temperature alerts: Warning <60°F or >80°F, Critical <55°F or >85°F
- Foot traffic alerts: Warning >400 people/hr (overcrowding)
- Energy alerts: Warning >150 kWh, Critical >180 kWh

## Cross-Source Questions You Can Answer
- "Which customer segments drive the most revenue?" (Semantic Model + BigQuery)
- "How effective was the Spring Garden Sale campaign?" (BigQuery)
- "Are any stores showing temperature alerts?" (KQL / IoT)
- "What's the average NPS score for Premium customers in Seattle?" (BigQuery + Semantic Model)
- "Which stores have high foot traffic but low conversion?" (KQL + BigQuery)
- "Show me At-Risk customers with declining purchase frequency" (BigQuery)
```

---

## Demo Talking Points for the Ontology

1. **"This is not just a data model — it's a business vocabulary."**
   - Entity types represent real business concepts, not database tables
   - Relationships describe how the business works, not how tables join

2. **"The ontology connects data across three different platforms."**
   - PostgreSQL (transactional) ↔ BigQuery (marketing) ↔ Eventstream (operational)
   - No data was moved or merged — just semantically linked

3. **"This is what makes data AI-ready."**
   - Without the ontology, an agent sees tables and columns
   - With the ontology, an agent understands that a "Customer" has a "segment", "browses" products online, and "shops at" a store that is "monitored by" sensors

4. **"Show the graph."**
   - The ontology graph view is the visual payoff — show all entities connected across sources

---

## References

- [Fabric IQ Ontology Overview](https://learn.microsoft.com/en-us/fabric/iq/ontology/overview)
- [Tutorial: Create an Ontology](https://learn.microsoft.com/en-us/fabric/iq/ontology/tutorial-1-create-ontology)
- [Create Entity Types](https://learn.microsoft.com/en-us/fabric/iq/ontology/how-to-create-entity-types)
- [Bind Data](https://learn.microsoft.com/en-us/fabric/iq/ontology/how-to-bind-data)
- [Create Relationship Types](https://learn.microsoft.com/en-us/fabric/iq/ontology/how-to-create-relationship-types)
- [Generate from Semantic Model](https://learn.microsoft.com/en-us/fabric/iq/ontology/concepts-generate)
