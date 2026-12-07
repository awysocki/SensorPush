# Device Duplication - Investigation & Fix Strategy

## Current Situation

You're seeing TWO gateways in your plugin:
- "New Gateway 1" (old name)
- "Laundry Room" (new name)

But SensorPush app shows only "Laundry Room" (the correct current name).

## Why This Happened

The original fix I applied updates a device's name when it's renamed. However, it assumes the device keeps the SAME ID in SensorPush. The fact that you're seeing BOTH names suggests:

**Either:**
1. SensorPush API returns both the old and new device as separate entries (different IDs)
2. The old device node is not being deleted when it should be
3. The node name property in ISY doesn't get updated properly

## Enhanced Diagnostic Logging

I've updated the code to add more detailed logging that will tell us exactly what's happening:

**New log messages you'll see:**
```
Processing X gateways from API: [gateway_ids]
Deleting Y gateways not in current API response: [addresses]
```

**This tells us:**
- How many gateways SensorPush is returning
- If any gateways are being deleted (old ones not in API)

## What to Do Now

### Step 1: Deploy the Updated Code
The latest code has enhanced logging. Deploy it to your system.

### Step 2: Restart the Plugin Completely
- Stop the plugin
- Wait 10 seconds
- Start it again
- Let it run one complete poll cycle

### Step 3: Check the Logs
Look for these lines in your plugin logs:

```
Processing N gateways from API: [gateway_ids]
```

**What to report:**
- What is the value of N? (how many gateways is the API returning?)
- What are the gateway IDs?

If N=1: The API is correctly returning only "Laundry Room"
If N=2: The API is returning both "New Gateway 1" and "Laundry Room"

### Step 4: Check for Deletion Messages
Look for:
```
Deleting Y gateways not in current API response:
```

If Y=1 and you see deletion messages: Old node is being deleted (good!)
If Y=0 or no message: No deletion happening
If Y≥2: Multiple nodes being deleted

### Step 5: Share the Logs
Once you've checked the logs, let me know:
1. How many gateways in API (N)?
2. Are deletion messages appearing?
3. What are the full log lines?

This will tell me exactly which scenario is happening.

## Possible Solutions

Based on your findings:

**If API returns 2 gateways:**
- SensorPush considers them different devices
- Need to implement device deduplication by hardware ID
- Look for a unique serial number or UUID in the gateway data

**If API returns 1 gateway but old node not deleted:**
- Node deletion code isn't working
- May need to debug `_delete_node()` method
- Or implement tracking of old IDs to force deletion

**If API returns 1 gateway and name not updating in ISY:**
- ISY node name property isn't persisting updates
- May need to use different method to update (maybe via driver/property)
- Or delete and recreate node with new name

## Comparison with Sensor Duplication Fix

For sensors, we successfully fixed the same issue. The difference might be:
- Gateway node deletion might work differently than sensor deletion
- Or SensorPush API treats gateways differently when renamed

## Code Added Today

**File: nodes/controller.py**

Enhanced `_sync_gateway_nodes()` with:
1. Logging of all gateway IDs from API
2. Logging of gateways being deleted
3. Better error messages for debugging

**File: Documentation**
- `DEVICE_DUPLICATION_ANALYSIS.md` - detailed scenario analysis
- `DEBUG_GUIDE.md` - debugging instructions

## Next Phase

Once you share the logs showing which scenario is happening, I'll implement the targeted fix:

- **Scenario A (API returns both)**: Device deduplication logic
- **Scenario B (Deletion not working)**: Enhanced node tracking and deletion
- **Scenario C (Name not persisting)**: Alternative update method

The enhanced logging will help us solve this definitively.

