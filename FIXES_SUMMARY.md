# SensorPush Plugin Fixes Summary

## Issues Fixed

### Issue #1: Gateway Last Poll Date Stuck
**Problem**: Gateway's last poll date appeared stuck (e.g., showing 3rd when today is 7th)

**Root Cause**: 
- The plugin was only updating the gateway's last poll time if the SensorPush API returned a `lastPoll` field
- If the API didn't update this field, the timestamp would never change
- Additionally, the `set_last_poll()` method wasn't calling `reportDrivers()`, so updates might not have been persisted to ISY

**Solution**:
1. Updated [gateway.py](/nodes/gateway.py:30) to call `reportDrivers()` in `set_last_poll()` method
2. Modified [controller.py](/nodes/controller.py:1016) to use the current poll time as a fallback when the API doesn't provide a `lastPoll` timestamp
3. Moved `poll_utc` creation earlier in `_run_poll_cycle()` to pass it to `_sync_gateway_nodes()`

**Result**: Gateways will now show the current time when polled, ensuring the last poll time updates on every poll cycle.

---

### Issue #2: Stale Device Names After Rename
**Problem**: When a device was renamed in SensorPush (e.g., "New Gateway 1" → "Laundry Gateway"), both the old and new names appeared in the plugin

**Root Cause**:
- When a device is renamed in SensorPush, the API still returns it with the same ID but with the new name
- The plugin wasn't updating existing node names when they changed
- This resulted in the ISY node keeping the old name from when it was first created

**Solution**:
1. Updated [controller.py](/nodes/controller.py:753) to detect when a sensor has been renamed and update the node name
2. Updated [controller.py](/nodes/controller.py:739) to detect when a gateway has been renamed and update the node name
3. The plugin now compares the existing node name with the current API name and updates if different

**Result**: When a device is renamed in SensorPush, the plugin will automatically update the device name in ISY on the next poll cycle.

---

## Files Modified

1. **nodes/gateway.py**
   - `set_last_poll()`: Added `reportDrivers()` call to persist driver updates to ISY

2. **nodes/controller.py**
   - `_run_poll_cycle()`: Moved `poll_utc` creation earlier and pass it to `_sync_gateway_nodes()`
   - `_sync_gateway_nodes()`: 
     - Added `poll_utc` parameter
     - Added fallback to use poll time when API doesn't provide `lastPoll`
     - Added logic to detect and update gateway name changes
   - `_sync_sensor_nodes()`: Added logic to detect and update sensor name changes

---

## Testing

To verify the fixes work:

1. **Test Issue #1 Fix**:
   - Start the plugin
   - Check the gateway's last poll timestamp
   - Confirm it updates on each poll cycle (matches current time within a minute or so)
   - Verify the timestamp updates even if the SensorPush API doesn't have a `lastPoll` field

2. **Test Issue #2 Fix**:
   - Rename a gateway or sensor in the SensorPush app
   - Trigger a poll in the plugin (or wait for the next scheduled poll)
   - Verify the device name updates in ISY
   - Confirm only one device appears (the renamed one, not the old name)

---

## Polling Schedule

**Gateways and Sensors** are now polled together:
- When `use_short_poll_updates` is enabled: Every 60 seconds (shortPoll)
- When disabled: Every 300 seconds / 5 minutes (longPoll)
- Always on plugin startup
- Always when configuration parameters change

This ensures gateways stay current and can detect when they go offline.
