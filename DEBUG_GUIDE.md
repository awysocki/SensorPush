# Debugging Device Duplication Issue

## What We Need to Find Out

The issue is that your plugin shows TWO gateways ("New Gateway 1" and "Laundry Room") but SensorPush app shows only ONE ("Laundry Room").

## Hypothesis

**When you renamed "New Gateway 1" to "Laundry Room" in SensorPush:**
- Option A: The gateway got a NEW gateway_id (ID changed in SensorPush API)
- Option B: The gateway kept the SAME gateway_id but the name changed
- Option C: SensorPush is returning BOTH the old and new as separate items

## How to Investigate

### Check 1: Look at Plugin Logs

Enable debug logging and restart the plugin. Look for lines like:

```
SensorPush sensors returned (N): sensor1:name1, sensor2:name2
```

and 

```
Created child gateway node: Laundry Room (address)
```

**What to look for:**
- Do you see TWO gateway creation lines for different names?
- Or do you see ONE creation line for "Laundry Room"?

If you see BOTH, that means the API is returning both gateway_ids.

### Check 2: Look at ISY Database

The ISY stores nodes in its database. The plugin may not be properly cleaning up the old node.

**What to check:**
1. Look for the nodes created by this plugin
2. Find both "New Gateway 1" and "Laundry Room" node addresses
3. Compare the addresses - are they the same or different?

If they have DIFFERENT addresses, it means they have different gateway_ids.

### Check 3: Run Diagnostic Script

**If you have your SensorPush credentials**, you can run:

```bash
cd C:\devel\ISY\SensorPush
set SENSORPUSH_EMAIL=your_email
set SENSORPUSH_PASSWORD=your_password
python inspect_api.py
```

This will show:
- Exact gateway_id for each gateway
- All fields returned for each gateway
- Compare gateway_ids to see if they're the same or different

## Expected Results

### If gateway_ids are DIFFERENT
- Means SensorPush renamed the device by giving it a new ID
- The old node has old_id, new node has new_id
- Our current fix works: update name on existing node with new_id
- But need to also delete node with old_id

### If gateway_ids are SAME
- Means device was renamed but kept same ID
- Our current fix should work: node gets updated with new name
- But ISY node not being updated suggests our code path isn't being hit
- Could indicate: 
  - Node name property isn't persisted in ISY
  - Or node deletion is happening and re-creating it

## Solutions

Based on what we find:

**If gateway_ids are different:**
- Need to track old IDs and map them to new IDs
- Or mark nodes for deletion that don't match current API IDs
- Current code already does this! But maybe not working right

**If gateway_ids are same:**
- Node name update should work
- Might need to force ISY to refresh/reload the node
- Or use different method to update node name

## Next Steps

Please run the diagnostic to see what the API is actually returning. This will tell us exactly what's happening.
