# Testing and Validation Plan

This document explains how to validate that both fixes (gateway last poll timestamp and device duplication) are working correctly.

## Overview of Issues Fixed

1. **Issue #1: Gateway last poll timestamp stuck**
   - **Symptom:** Gateway shows last poll from 3 days ago even though today is the 7th
   - **Root cause:** `reportDrivers()` wasn't being called to persist timestamp updates to ISY
   - **Fix applied:** Added `reportDrivers()` call in `gateway.py:set_last_poll()`

2. **Issue #2: Device duplication after rename**
   - **Symptom:** "New Gateway 1" renamed to "Laundry Gateway" but both names appear in ISY
   - **Root cause:** When gateway name changes, it gets a new address hash, old node should be deleted but isn't
   - **Fix applied:** Improved error logging in `_delete_node()` to identify why deletion fails

## Testing Process

### Phase 1: Verify Code Compiles and Loads

```bash
# 1. Compile Python files
python -m py_compile nodes/controller.py
python -m py_compile nodes/gateway.py

# Expected: No errors

# 2. Start the plugin
# (through ISY admin interface or your normal startup process)
```

### Phase 2: Verify Last Poll Timestamp Updates

**Test:** Check that gateway last poll (GV0 driver) updates regularly and shows current date.

**Before test:** Note the current date/time.

**Steps:**
1. Open ISY admin → Plugins → SensorPush
2. Look for gateway nodes (should end with "GW")
3. Click on a gateway node
4. Check the "GV0" driver - should show today's date

**Expected results:**

| Scenario | Expected Behavior |
|----------|-------------------|
| Fresh start | GV0 shows today's date |
| After 1 minute | GV0 still shows today's date (or small time difference) |
| After 5 minutes | GV0 still shows today's date |
| Check logs | See messages like: "Updated gateway last_poll: Laundry Gateway = 2026-12-07 16:30:00 UTC" |

**What to do if GV0 is still stuck:**
- Check logs for errors like: "Failed to set last_poll" or "reportDrivers error"
- If no errors but still stuck, the udi_interface might not update drivers properly
- Verify that other drivers (name, status) ARE updating correctly

---

### Phase 3: Verify Device Duplication Fix

**Test:** Rename a gateway in SensorPush app, then restart plugin and verify only new name appears.

**Setup:**
1. Have at least 2 gateways in SensorPush
2. Document their current names and addresses in ISY
3. Plan to rename one of them

**Steps:**
1. In SensorPush mobile app, rename gateway:
   - Tap gateway settings
   - Change name from "X" to "Y"
   - Save and confirm

2. Take note of ISY before restarting plugin

3. **Restart SensorPush plugin** (most important step!)
   - Stop: Plugins → SensorPush → stop
   - Wait 10 seconds
   - Start: Plugins → SensorPush → start

4. Check ISY for the renamed gateway

**Expected results:**

| Item | Expected Result |
|------|-----------------|
| Old name in ISY | ❌ GONE (deleted) |
| New name in ISY | ✅ Present with current poll time |
| Number of gateway nodes | Same as number of gateways in SensorPush API |
| Logs during restart | Should see "Processing X gateways from API" and either "Deleted offline child gateway node" (if old name removed) or nothing (if names stable) |

**What to do if old name still appears:**

Check plugin logs for one of these patterns:

#### Pattern A: Deletion Being Attempted But Failing
```
Processing 2 gateways from API: Office Gateway, Laundry Gateway
Deleting 1 gateways not in current API response: gXXXXXX1
Failed deleting offline child gateway node: gXXXXXX1
Node deletion attempt failed with delNode: gXXXXXX1 - error: [specific error]
No working node deletion method available...
```

**Action:** Share these logs - they tell us exactly why deletion isn't working.

#### Pattern B: Deletion Being Called Multiple Times But No Success Logged
```
Processing 2 gateways from API: Office Gateway, Laundry Gateway
Deleting 1 gateways not in current API response: gXXXXXX1
Failed deleting offline child gateway node: gXXXXXX1
(no debug message about success)
```

**Action:** This means `_delete_node()` is raising an exception silently.

#### Pattern C: No Deletion Attempted At All
```
Processing 2 gateways from API: Office Gateway, Laundry Gateway
(no message about deleting gateways)
```

**Action:** Old gateway address not in the deletion list. This means the code thinks both old and new names should exist. Check if SensorPush API is actually returning both names.

---

### Phase 4: Verify All Sensors Still Work

After both fixes, make sure sensors aren't broken:

**Test:** Check sensor data updates normally.

**Steps:**
1. In ISY admin, find a sensor node
2. Check that sensor drivers (temperature, humidity, etc.) update
3. Wait 2-3 minutes
4. Verify drivers change value

**Expected:** Sensors update normally, no warnings in logs about sensor deletion

---

## Diagnostic Outputs to Share

If you encounter any issues, capture these logs:

### To get full debug logs:
```bash
# Run the diagnostic script (already created)
python pull_gateways.py

# This shows:
# - How many gateways API returns
# - Current names of all gateways
# - The ID field for each gateway
```

### To capture plugin logs during restart:
```
1. Open ISY admin → Plugins → SensorPush
2. Click "View Logs" or access the log file directly
3. Restart plugin
4. Wait 30 seconds for startup
5. Capture the log output
```

**What to include in logs:**
- Timestamps of restart (when you stopped/started)
- Messages about "Processing X gateways from API"
- Messages about "Deleting Y gateways"
- Any error messages with "Failed deleting" or "exception"
- Messages about "Updated gateway last_poll"

---

## Expected Behavior Summary

### After Fix #1 (Last Poll Timestamp)
- Gateway nodes show today's date in GV0 driver
- GV0 updates on each poll cycle (every minute)
- Logs show: "Updated gateway last_poll: [gateway_name]"

### After Fix #2 (Device Duplication)
- Renaming a gateway in SensorPush app → old name disappears from ISY
- Only current gateway names appear in ISY
- Logs show either "Deleted offline child gateway node" or nothing (if deletion works silently)

### After Both Fixes
- Gateway last poll timestamps accurate
- No duplicate gateway names after renames
- Sensors continue working normally
- No errors in logs related to node deletion

---

## Troubleshooting Quick Reference

| Symptom | Probable Cause | Next Step |
|---------|---|---|
| GV0 still shows old date | `reportDrivers()` not working | Check if other drivers update (status, name) |
| Old gateway name still appears | Node deletion failed | Check logs for "Failed deleting" messages |
| Both old and new names appear | Plugin didn't detect rename | Check if SensorPush API returns both names (run pull_gateways.py) |
| No change after restart | Plugin not restarted properly | Stop → wait 10 sec → start |
| Logs have "No working node deletion method" | udi_interface compatibility | Try using the alternative deletion method |

---

## Success Criteria

You'll know both fixes are working when:

✅ Gateway last poll (GV0) shows today's date  
✅ Gateway last poll updates every poll cycle (minute or so)  
✅ Renaming a gateway in SensorPush app → old name disappears from ISY  
✅ Only current gateway names appear in ISY  
✅ Sensors update normally  
✅ No error messages in logs  

---

## Next Steps

1. Deploy the latest code (with improved error logging)
2. Completely restart the plugin (stop → wait → start)
3. Run through Phase 1-4 tests above
4. If anything fails, capture logs and share the output from Step 3

The improved error logging will tell us exactly what's working and what's not!

