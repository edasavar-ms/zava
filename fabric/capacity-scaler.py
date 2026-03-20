# Fabric Notebook: Auto-Scale Capacity
# 
# Purpose: Scale Fabric capacity from F4 → F8 on Monday mornings (7am-6pm AEST)
#          and back to F4 after hours.
#
# Configuration:
#   - Subscription: 343a4b72-cb54-490e-963f-b18a42524b7c
#   - Resource Group: rg-zava
#   - Capacity Name: zavadevf2
#   - Base SKU: F4
#   - Peak SKU: F8
#   - Schedule: Monday 7am-6pm AEST (Australia/Sydney)
#
# Usage: 
#   - Schedule this notebook in a Fabric Pipeline with two triggers:
#     1. Monday 7am AEST → runs with parameter action="scale_up"
#     2. Monday 6pm AEST → runs with parameter action="scale_down"
#   - Or run manually with action="scale_up" / "scale_down" / "check_status"

# ============================================================
# Cell 1: Configuration
# ============================================================

# Notebook parameters (set these or override via Pipeline)
action = "check_status"  # Options: "scale_up", "scale_down", "check_status", "auto"

# Azure Resource Details
SUBSCRIPTION_ID = "343a4b72-cb54-490e-963f-b18a42524b7c"
RESOURCE_GROUP = "rg-zava"
CAPACITY_NAME = "zavadevf2"

# SKU Configuration
BASE_SKU = "F4"
PEAK_SKU = "F8"

# Schedule Configuration (for "auto" mode)
PEAK_DAY = 0        # Monday = 0
PEAK_START_HOUR = 7  # 7am AEST
PEAK_END_HOUR = 18   # 6pm AEST
TIMEZONE = "Australia/Sydney"

# ARM API
API_VERSION = "2023-11-01"
ARM_BASE_URL = f"https://management.azure.com/subscriptions/{SUBSCRIPTION_ID}/resourceGroups/{RESOURCE_GROUP}/providers/Microsoft.Fabric/capacities/{CAPACITY_NAME}"

print(f"Configuration loaded:")
print(f"  Capacity: {CAPACITY_NAME}")
print(f"  Base SKU: {BASE_SKU} | Peak SKU: {PEAK_SKU}")
print(f"  Action: {action}")

# ============================================================
# Cell 2: Helper Functions
# ============================================================

import requests
import json
from datetime import datetime
import pytz

def get_arm_token():
    """Get Azure ARM access token using mssparkutils (Fabric notebook context)."""
    token = mssparkutils.credentials.getToken("https://management.azure.com")
    return token

def get_headers():
    """Build request headers with ARM token."""
    token = get_arm_token()
    return {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }

def get_capacity_status():
    """Get current capacity SKU and state."""
    url = f"{ARM_BASE_URL}?api-version={API_VERSION}"
    response = requests.get(url, headers=get_headers())
    response.raise_for_status()
    data = response.json()
    
    sku_name = data.get("sku", {}).get("name", "Unknown")
    state = data.get("properties", {}).get("state", "Unknown")
    
    return {
        "sku": sku_name,
        "state": state,
        "location": data.get("location", "Unknown"),
        "raw": data
    }

def scale_capacity(target_sku):
    """Scale the Fabric capacity to the target SKU."""
    url = f"{ARM_BASE_URL}?api-version={API_VERSION}"
    
    payload = {
        "sku": {
            "name": target_sku,
            "tier": "Fabric"
        }
    }
    
    response = requests.patch(url, headers=get_headers(), json=payload)
    response.raise_for_status()
    return response.json() if response.text else {"status": "accepted", "code": response.status_code}

def is_peak_time():
    """Check if current time is within the peak window (Monday 7am-6pm AEST)."""
    tz = pytz.timezone(TIMEZONE)
    now = datetime.now(tz)
    
    is_peak_day = now.weekday() == PEAK_DAY
    is_peak_hours = PEAK_START_HOUR <= now.hour < PEAK_END_HOUR
    
    print(f"  Current time: {now.strftime('%A %Y-%m-%d %H:%M %Z')}")
    print(f"  Peak day (Monday): {is_peak_day}")
    print(f"  Peak hours ({PEAK_START_HOUR}:00-{PEAK_END_HOUR}:00): {is_peak_hours}")
    
    return is_peak_day and is_peak_hours

print("Helper functions loaded.")

# ============================================================
# Cell 3: Execute Action
# ============================================================

print("=" * 60)
print(f"FABRIC CAPACITY SCALER")
print("=" * 60)

# Step 1: Get current status
print("\n📊 Current Capacity Status:")
status = get_capacity_status()
print(f"  SKU: {status['sku']}")
print(f"  State: {status['state']}")
print(f"  Location: {status['location']}")

# Step 2: Determine action
if action == "auto":
    print("\n🤖 Auto mode - checking schedule...")
    if is_peak_time():
        action = "scale_up"
        print(f"  → Peak time detected. Will scale UP to {PEAK_SKU}")
    else:
        action = "scale_down"
        print(f"  → Off-peak. Will scale DOWN to {BASE_SKU}")

# Step 3: Execute
if action == "scale_up":
    target = PEAK_SKU
    if status["sku"] == target:
        print(f"\n✅ Already at {target}. No change needed.")
    else:
        print(f"\n⬆️  Scaling UP: {status['sku']} → {target}...")
        result = scale_capacity(target)
        print(f"  Result: {json.dumps(result, indent=2)}")
        
        # Verify
        import time
        print("  Waiting 30s for scale operation to complete...")
        time.sleep(30)
        new_status = get_capacity_status()
        print(f"  New SKU: {new_status['sku']}")
        print(f"  New State: {new_status['state']}")
        
        if new_status["sku"] == target:
            print(f"  ✅ Successfully scaled to {target}!")
        else:
            print(f"  ⏳ Scaling in progress. Current: {new_status['sku']}. Check again shortly.")

elif action == "scale_down":
    target = BASE_SKU
    if status["sku"] == target:
        print(f"\n✅ Already at {target}. No change needed.")
    else:
        print(f"\n⬇️  Scaling DOWN: {status['sku']} → {target}...")
        result = scale_capacity(target)
        print(f"  Result: {json.dumps(result, indent=2)}")
        
        # Verify
        import time
        print("  Waiting 30s for scale operation to complete...")
        time.sleep(30)
        new_status = get_capacity_status()
        print(f"  New SKU: {new_status['sku']}")
        print(f"  New State: {new_status['state']}")
        
        if new_status["sku"] == target:
            print(f"  ✅ Successfully scaled to {target}!")
        else:
            print(f"  ⏳ Scaling in progress. Current: {new_status['sku']}. Check again shortly.")

elif action == "check_status":
    print(f"\nℹ️  Status check complete. No scaling performed.")
    tz = pytz.timezone(TIMEZONE)
    now = datetime.now(tz)
    print(f"  Current time: {now.strftime('%A %Y-%m-%d %H:%M %Z')}")
    print(f"  Is peak time: {is_peak_time()}")

else:
    print(f"\n❌ Unknown action: {action}. Use: scale_up, scale_down, check_status, auto")

print("\n" + "=" * 60)
print("Done.")
