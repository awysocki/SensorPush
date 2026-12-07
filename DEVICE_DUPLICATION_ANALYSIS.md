# Device Duplication Investigation - Analysis & Solution

## The Real Problem

You're seeing BOTH "New Gateway 1" AND "Laundry Room" in your plugin, but SensorPush app only shows "Laundry Room". This is a critical clue.

## Root Cause Analysis

There are three possible scenarios:

### Scenario A: SensorPush API Returns BOTH Old and New Gateway IDs

**What would indicate this:**
- Plugin logs show TWO gateway creations for different IDs
- One ID maps to "New Gateway 1"
- Other ID maps to "Laundry Room"
- When you query the API, you get both entries

**Why it might happen:**
- SensorPush API might not clean up old gateways immediately
- The old gateway might still be associated with your account
- It's considered a separate device even though it has the same hardware

**How to identify:**
Check plugin logs for lines like:
```
Processing 2 gateways from API: gw:12345, gw:67890
Created child gateway node: New Gateway 1 (address1)
Created child gateway node: Laundry Room (address2)
```

---

### Scenario B: SensorPush API Returns NEW Gateway ID When Renamed

**What would indicate this:**
- Plugin initially created node with ID: `gw:oldid` → "New Gateway 1"
- After rename, API now returns ID: `gw:newid` → "Laundry Room"
- Two different IDs = two different node addresses
- Old node never deleted because it's not in the API response anymore... 
- Wait, our code SHOULD delete it! But maybe it's not working

**Why deletion might not work:**
- ISY might be caching nodes in memory
- Or udi_interface `delNode()` might not be working as expected
- Or the node address calculation might be wrong

**How to identify:**
Check if deletion messages appear in logs:
```
Deleting 1 gateways not in current API response: gXXXXXXXX
Deleted offline child gateway node: gXXXXXXXX
```

If NO deletion messages, the problem is with node deletion.

---

### Scenario C: Same Gateway ID, But ISY Node Not Updating

**What would indicate this:**
- Plugin sees one gateway with ID: `gw:12345`
- Name starts as "New Gateway 1", then changes to "Laundry Room"
- Same ID = same node address
- Our code tries to update node.name but ISY still shows old name

**Why name might not update:**
- ISY nodes might need to call a special update method
- Node name might be read-only after creation
- udi_interface might not propagate name changes
- ISY database might be caching the original name

**How to identify:**
Check for rename logs:
```
Processing 1 gateways from API: gw:12345
Gateway renamed: New Gateway 1 -> Laundry Room (gXXXXXXXX)
```

If you see this but ISY still shows old name, the problem is name updates not persisting.

---

## Diagnostic Steps

### Step 1: Check the Logs
Restart your plugin with debug logging enabled. Look for these messages:

**A) How many gateways is the API returning?**
```
Processing N gateways from API: ...
```
- If N=2: Scenario A (API returning both)
- If N=1: Scenario B or C

**B) Are deletion messages appearing?**
```
Deleting M gateways not in current API response: ...
Deleted offline child gateway node: ...
```
- If YES: Scenario C (name update issue)
- If NO: Scenario B (deletion not working)

**C) Are rename messages appearing?**
```
Gateway renamed: Old Name -> New Name (address)
```
- If YES: Scenario C
- If NO: Scenario A or B

### Step 2: Investigate the API Response

If Step 1 shows "Processing 2 gateways", the API is returning both.

**We need to know:**
1. What is the gateway ID for "New Gateway 1"?
2. What is the gateway ID for "Laundry Room"?
3. Are they the same ID or different?

You can verify by checking your plugin startup logs for:
```
Created child gateway node: New Gateway 1 (address: gXXXXXXXX)
Created child gateway node: Laundry Room (address: gYYYYYYYY)
```

Compare the addresses (gXXX vs gYYY):
- Same address = same ID (Scenario C)
- Different address = different ID (Scenario A/B)

---

## Solutions by Scenario

### If Scenario A (API returns both IDs):

**Problem:** SensorPush is returning stale gateway entry

**Solution:** Implement device deduplication by checking if multiple gateways have the same actual hardware. 

**How:**
- Look for a gateway serial number or hardware ID in the API response
- Check if multiple gateway entries share the same hardware ID
- Only keep the one with the latest update timestamp
- Delete duplicates

**Code needed:**
```python
# In _sync_gateway_nodes():
gateway_hardware_id = gateway_data.get('hardwareId') or gateway_data.get('serialNumber')
gateway_last_updated = self._extract_gateway_last_poll_utc(gateway_data)

# Track hardware IDs we've seen
if hardware_id already seen:
    if this_gateway is older:
        skip/delete this one
    else:
        delete the previous one
```

---

### If Scenario B (New ID on rename, deletion not working):

**Problem:** Old node not being deleted when device gets new ID

**Solution:** Implement explicit node tracking and deletion

**How:**
- Track device IDs from previous polls
- Compare with current poll
- Any ID that was present before but not now = device deleted/renamed
- Force delete those nodes

**Code needed:**
```python
# Add to controller init
self._last_seen_gateway_ids = set()

# In _sync_gateway_nodes():
current_ids = set(str(gw_id) for gw_id in gateways.keys())
removed_ids = self._last_seen_gateway_ids - current_ids

for removed_id in removed_ids:
    old_address = self._gateway_address(removed_id)
    try:
        self._delete_node(old_address)
    except:
        pass

self._last_seen_gateway_ids = current_ids
```

---

### If Scenario C (Same ID, name not updating):

**Problem:** ISY node name property not updating

**Solution:** May need to use a different method to update node name in ISY

**Investigation needed:**
- Check udi_interface documentation for how to update node properties
- May need to delete and recreate node with new name (not ideal)
- Or use a driver to store the name instead of node.name

---

## Immediate Fix: Enhanced Logging

I've added enhanced logging to help us identify which scenario applies:

```
Processing X gateways from API: [gateway_ids]
Deleting Y gateways not in current API response: [addresses]
```

This will help us understand exactly what's happening.

---

## Next Steps

1. **Run your plugin with the updated code**
2. **Restart it completely** (don't just reload)
3. **Look at the logs immediately after startup**
4. **Show me:**
   - How many gateways are being "Processed from API"
   - Are there deletion messages?
   - Are there rename messages?
5. **Then tell me which scenario matches**

Once we identify the scenario, we can implement the targeted fix.

