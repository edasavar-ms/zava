"""
Zava DIY — IoT Sensor Simulator
=================================
Sends simulated IoT sensor events (temperature, foot traffic, energy usage)
for all 8 Zava DIY stores to a Fabric Eventstream via Event Hub endpoint.

Prerequisites
-------------
    pip install azure-eventhub

Usage
-----
    # Send a single batch of readings (one per store per sensor)
    python simulate_iot.py

    # Continuous mode — send readings every 5 minutes (default)
    python simulate_iot.py --continuous

    # Custom interval (seconds) and with alert simulation
    python simulate_iot.py --continuous --interval 30
"""

from __future__ import annotations

import argparse
import json
import os
import random
import time
import uuid
from datetime import datetime, timezone

from azure.eventhub import EventData, EventHubProducerClient

# ---------------------------------------------------------------------------
# Eventstream connection
# ---------------------------------------------------------------------------
CONNECTION_STRING = os.environ.get("ZAVA_EVENTSTREAM_CONNECTION_STRING", "")

if not CONNECTION_STRING:
    # Fallback: try loading from a local .env-style file
    _env_file = os.path.join(os.path.dirname(__file__), ".env.local")
    if os.path.exists(_env_file):
        for line in open(_env_file):
            if line.strip().startswith("ZAVA_EVENTSTREAM_CONNECTION_STRING="):
                CONNECTION_STRING = line.strip().split("=", 1)[1].strip().strip('"').strip("'")
                break

    if not CONNECTION_STRING:
        print("❌ Set ZAVA_EVENTSTREAM_CONNECTION_STRING environment variable or create .env.local")
        print('   Example: $env:ZAVA_EVENTSTREAM_CONNECTION_STRING = "Endpoint=sb://..."')
        exit(1)

# ---------------------------------------------------------------------------
# Store & sensor configuration (aligned with Zava DIY dataset)
# ---------------------------------------------------------------------------
STORES = {
    1: "Seattle",
    2: "Bellevue",
    3: "Tacoma",
    4: "Spokane",
    5: "Everett",
    6: "Redmond",
    7: "Kirkland",
    8: "Online",  # Online "warehouse" facility
}

LOCATIONS_IN_STORE = {
    "physical": ["entrance", "garden", "warehouse", "checkout", "paint", "power_tools", "lumber"],
    "online": ["warehouse_a", "warehouse_b", "server_room", "packing", "loading_dock"],
}

SENSOR_CONFIGS = {
    "temperature": {
        "unit": "°F",
        "normal_range": (65, 75),
        "warning_low": 60,
        "warning_high": 80,
        "critical_low": 55,
        "critical_high": 85,
    },
    "foot_traffic": {
        "unit": "people/hr",
        "normal_range": (30, 250),
        "warning_low": 10,
        "warning_high": 400,
        "critical_low": 5,
        "critical_high": 450,
    },
    "energy": {
        "unit": "kWh",
        "normal_range": (40, 120),
        "warning_low": None,
        "warning_high": 150,
        "critical_low": None,
        "critical_high": 180,
    },
}

# Store-specific traffic multipliers (busier stores get more foot traffic)
STORE_TRAFFIC_MULTIPLIER = {
    1: 1.5, 2: 1.3, 3: 1.1, 4: 0.8,
    5: 0.7, 6: 0.7, 7: 0.6, 8: 0.4,
}


def get_alert_level(sensor_type: str, value: float) -> str:
    """Determine alert level based on sensor thresholds."""
    cfg = SENSOR_CONFIGS[sensor_type]

    if cfg["critical_high"] and value >= cfg["critical_high"]:
        return "critical"
    if cfg.get("critical_low") and value <= cfg["critical_low"]:
        return "critical"
    if cfg["warning_high"] and value >= cfg["warning_high"]:
        return "warning"
    if cfg.get("warning_low") and value <= cfg["warning_low"]:
        return "warning"
    return "normal"


def generate_reading(store_id: int, sensor_type: str, location: str, force_alert: bool = False) -> dict:
    """Generate a single sensor reading."""
    cfg = SENSOR_CONFIGS[sensor_type]
    lo, hi = cfg["normal_range"]

    if force_alert:
        # Occasionally generate alert-worthy values for demo impact
        if random.random() < 0.5 and cfg.get("critical_high"):
            value = round(random.uniform(cfg["warning_high"], cfg["critical_high"] + 10), 1)
        elif cfg.get("critical_low"):
            value = round(random.uniform(cfg["critical_low"] - 5, cfg["warning_low"]), 1)
        else:
            value = round(random.uniform(cfg["warning_high"], cfg["critical_high"] + 10), 1)
    else:
        value = round(random.uniform(lo, hi), 1)

    # Apply store-specific multiplier for foot traffic
    if sensor_type == "foot_traffic":
        value = round(value * STORE_TRAFFIC_MULTIPLIER.get(store_id, 1.0))

    alert_level = get_alert_level(sensor_type, value)

    return {
        "event_id": str(uuid.uuid4()),
        "store_id": store_id,
        "store_name": STORES[store_id],
        "sensor_type": sensor_type,
        "location_in_store": location,
        "value": value,
        "unit": cfg["unit"],
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "alert_level": alert_level,
    }


def generate_batch(alert_probability: float = 0.05) -> list[dict]:
    """Generate one batch of readings — one per sensor type per location per store."""
    events = []
    for store_id, store_name in STORES.items():
        locations = LOCATIONS_IN_STORE["online"] if store_id == 8 else LOCATIONS_IN_STORE["physical"]
        # Pick 2-3 random locations per store (not every sensor everywhere, more realistic)
        sample_locations = random.sample(locations, min(3, len(locations)))

        for sensor_type in SENSOR_CONFIGS:
            # Skip foot traffic for online warehouse
            if store_id == 8 and sensor_type == "foot_traffic":
                continue

            for location in sample_locations:
                force_alert = random.random() < alert_probability
                events.append(generate_reading(store_id, sensor_type, location, force_alert))

    return events


def send_events(events: list[dict]) -> None:
    """Send events to Fabric Eventstream."""
    producer = EventHubProducerClient.from_connection_string(CONNECTION_STRING)

    try:
        batch = producer.create_batch()
        for event in events:
            event_data = EventData(json.dumps(event))
            try:
                batch.add(event_data)
            except ValueError:
                # Batch full — send and start new one
                producer.send_batch(batch)
                batch = producer.create_batch()
                batch.add(event_data)

        if len(batch) > 0:
            producer.send_batch(batch)
    finally:
        producer.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Zava DIY IoT Sensor Simulator")
    parser.add_argument("--continuous", action="store_true", help="Run continuously")
    parser.add_argument("--interval", type=int, default=300, help="Seconds between batches (default: 300 = 5 min)")
    parser.add_argument("--alert-rate", type=float, default=0.05, help="Probability of alert per reading (default: 0.05)")
    args = parser.parse_args()

    print(f"\n🌡️  Zava DIY — IoT Sensor Simulator")
    print(f"   Stores:     {len(STORES)}")
    print(f"   Sensors:    {', '.join(SENSOR_CONFIGS.keys())}")
    print(f"   Alert rate: {args.alert_rate:.0%}")
    print(f"   Mode:       {'Continuous (every ' + str(args.interval) + 's)' if args.continuous else 'Single batch'}\n")

    batch_num = 0
    while True:
        batch_num += 1
        events = generate_batch(alert_probability=args.alert_rate)

        alerts = sum(1 for e in events if e["alert_level"] != "normal")
        print(f"📡 Batch {batch_num}: Sending {len(events)} readings ({alerts} alerts)...", end=" ")

        try:
            send_events(events)
            print("✅")
        except Exception as e:
            print(f"❌ {e}")

        if not args.continuous:
            break

        print(f"   Next batch in {args.interval}s (Ctrl+C to stop)")
        try:
            time.sleep(args.interval)
        except KeyboardInterrupt:
            print("\n🛑 Stopped.")
            break

    print(f"\n🏁 Done! Sent {batch_num} batch(es) to Fabric Eventstream.")


if __name__ == "__main__":
    main()
