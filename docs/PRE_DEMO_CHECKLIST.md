# Zava DIY — Pre-Demo Checklist & Instructions

Use this checklist **on the day** of the Woolworths demo (Wednesday March 25, 2026).
Work through it **30 minutes before** the demo starts.

---

## ⏰ T-30 min: Start Simulators

### 1. Start the Order Simulator (PostgreSQL CDC)
Opens a terminal and run:
```powershell
cd "C:\Users\edaavar\OneDrive - Microsoft\Documents\Repos\zava"
py simulate_orders.py --continuous --interval 60 --batch-size 10
```
- Generates ~10 orders/minute flowing into PostgreSQL → Fabric mirroring → OneLake
- Keep this terminal running throughout the demo
- You should see `✅ Generated X orders with Y line items` every 60 seconds

### 2. Start the IoT Sensor Simulator (Eventstream)
Open a **second** terminal and run:
```powershell
cd "C:\Users\edaavar\OneDrive - Microsoft\Documents\Repos\zava"
py simulate_iot.py --continuous --interval 30 --alert-rate 0.10
```
- Sends ~69 sensor readings every 30 seconds to the Eventstream → KQL database
- 10% chance of alerts (temperature warnings, overcrowding, energy spikes)
- Keep this terminal running throughout the demo

---

## ⏰ T-20 min: Verify Data Sources

### 3. Check PostgreSQL Mirroring
- Open Fabric portal → Zava workspace → `zava-pg` mirrored database
- Verify replication is **Running** (green status)
- Check that `orders` table row count is increasing

### 4. Check BigQuery Mirroring
- Open Fabric portal → Zava workspace → `zava-bigquery` mirrored database
- Verify replication is **Running**
- Check row counts: `customer_segments` (50K), `campaign_performance` (43), `web_analytics` (200K)

### 5. Check Eventstream & KQL
- Open `zava-iot-sensors` Eventstream → verify events are flowing (green status on canvas)
- Open `zava-iot` Eventhouse → run quick query:
```kql
SensorReadings
| where ingestion_time() > ago(5m)
| summarize count() by sensor_type
```
- Should show temperature, foot_traffic, energy with recent counts

---

## ⏰ T-10 min: Verify Semantic Model & Agents

### 6. Test the Semantic Model
- Open `Zava Retail` semantic model in Fabric
- Verify it refreshes without errors (or check last refresh time)

### 7. Test the Data Agents (if set up)
- Open the Analytics Agent → ask: "What's our total revenue this year?"
- Open the Operational Agent → ask: "Are there any store alerts right now?"
- Make sure they respond correctly

---

## ⏰ T-5 min: Prepare Demo Environment

### 8. Open Browser Tabs (in order)
Pre-open these tabs so you can switch smoothly during the demo:

1. **Fabric workspace** — Zava workspace overview (shows all items)
2. **PostgreSQL mirroring** — `zava-pg` showing replication status
3. **BigQuery mirroring** — `zava-bigquery` showing replication status
4. **Eventstream** — `zava-iot-sensors` canvas (shows live event flow)
5. **KQL Queryset** — Pre-loaded with a useful query (see below)
6. **Semantic Model** — `Zava Retail` diagram view (star schema)
7. **Analytics Agent** — Ready for questions
8. **Operational Agent** — Ready for questions (if set up)

### 9. Pre-load KQL Queries
Have these ready in a KQL queryset so you can run them during the demo:

```kql
// Current store conditions (last 5 minutes)
SensorReadings
| where ingestion_time() > ago(5m)
| summarize avg(value) by store_name, sensor_type
| order by store_name, sensor_type

// Active alerts
SensorReadings
| where ingestion_time() > ago(10m)
| where alert_level != "normal"
| project timestamp, store_name, sensor_type, location_in_store, value, unit, alert_level
| order by timestamp desc

// Sensor readings over time (for a chart)
SensorReadings
| where sensor_type == "temperature"
| where ingestion_time() > ago(30m)
| summarize avg(value) by bin(ingestion_time(), 5m), store_name
| render timechart
```

### 10. Terminal Check
- Verify both simulators are still running (check for `✅` messages)
- Minimise terminals (don't close them!)

---

## 🚨 Troubleshooting Quick Reference

| Problem | Fix |
|---------|-----|
| Order simulator connection error | Check Azure firewall allows your current IP |
| IoT simulator fails | Check `.env.local` has the connection string |
| BigQuery mirroring stopped | Check billing is active at console.cloud.google.com |
| No data in KQL | Check Eventstream destination is connected and active |
| Semantic model refresh fails | Check mirrored databases are running |
| Agent gives wrong answers | Check semantic model has correct descriptions and relationships |

---

## 🛑 Post-Demo Cleanup

After the demo, stop the simulators:
1. **Ctrl+C** in both terminal windows
2. Optionally stop BigQuery mirroring to avoid any GCP costs
3. Eventstream can stay — no data flows when simulator is stopped
