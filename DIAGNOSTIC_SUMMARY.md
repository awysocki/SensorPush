# Diagnostic Summary - Device Duplication Issue

## Problem Statement

After applying the initial fixes for gateway polling and device renaming, you discovered that:
- The plugin shows TWO gateways: "New Gateway 1" AND "Laundry Room"
- The SensorPush app shows only ONE gateway: "Laundry Room"
- This indicates the old device node isn't being cleaned up

## Investigation Results

You correctly identified that **we need to know what gateway ID SensorPush returns** for each device.

The core issue is that device identification and cleanup depends entirely on what the SensorPush API returns:

### Device Identification Flow

1. **SensorPush API returns** a dict of gateways:
   ```python
   {
       "gateway_id_1": {"name": "Laundry Room", ...},
       "gateway_id_2": {"name": "New Gateway 1", ...},  # or not, depending on API
   }
   ```

2. **Plugin computes address** from gateway_id using MD5 hash:
   ```python
   address = hash(gateway_id)  # Same ID → Same address
   ```

3. **Plugin creates ISY node** with that address
   - Same address = same node (gets updated)
   - Different address = different node (gets created separately)

4. **Plugin deletes old nodes** that aren't in current API response:
   ```python
   offline_addresses = existing_nodes - active_nodes  # Delete these
   ```

## Three Possible Scenarios

### Scenario A: API Returns Both Old and New IDs

**Symptom**: Plugin logs show "Processing 2 gateways from API"

**What's happening**:
- SensorPush API returns BOTH old and new gateway IDs
- Plugin creates separate nodes for each
- Both appear in ISY because both are "valid" per API

**Why**: SensorPush might not clean up old gateways immediately, or considers them different devices

**Solution**: Implement device deduplication
- Compare gateway serial numbers, UUIDs, or hardware IDs
- If two gateways have same hardware, keep only the latest one
- Delete the older one

### Scenario B: API Returns New ID Only, Old Node Not Deleted

**Symptom**: Plugin logs show "Processing 1 gateway from API" but old node still exists in ISY

**What's happening**:
1. Original: `gateway_id=abc123` → creates node address `gXXXXXX1` with name "New Gateway 1"
2. After rename: SensorPush gives it new ID `gateway_id=def456` → creates node address `gXXXXXX2` with name "Laundry Room"
3. Old node with address `gXXXXXX1` should be deleted, but isn't

**Why**: 
- Node deletion code might not be working
- ISY might not support deleting nodes
- Or the address calculation is wrong

**Solution**: 
- Track gateway IDs from previous poll
- Explicitly delete nodes for IDs that disappear
- Or use different delete method

### Scenario C: API Returns Same ID, Name Not Updating

**Symptom**: Plugin logs show "Processing 1 gateway from API" and "Gateway renamed..." but ISY still shows old name

**What's happening**:
- Gateway ID stays the same
- API returns device with new name
- Plugin detects rename and updates `node.name`
- But ISY doesn't show the update

**Why**: 
- ISY node `name` property might be read-only after creation
- udi_interface might not propagate name changes
- ISY might need special method to update node properties

**Solution**:
- Delete and recreate node with new name
- Or use a driver/property to store the name instead
- Or investigate udi_interface API

## Enhanced Logging Added

I've updated the code to provide better diagnostics:

```python
# Log what we're processing
LOGGER.info(
    "Processing %d gateways from API: %s",
    len(gateway_ids_from_api),
    ", ".join(gateway_ids_from_api),
)

# Log what we're deleting
LOGGER.info(
    "Deleting %d gateways not in current API response: %s",
    len(offline_addresses),
    ", ".join(offline_addresses),
)
```

## Action Items

### For You: Run Diagnostic

1. Deploy the latest code
2. Restart plugin completely
3. Check logs immediately after startup
4. Report:
   - Number of gateways in API
   - If deletion messages appear
   - If rename messages appear

### For Me: Implement Fix

Based on your logs, I'll implement one of:

**If Scenario A**: Device deduplication by hardware ID
**If Scenario B**: Enhanced node tracking and deletion
**If Scenario C**: Node recreation or driver-based approach

## Technical Details

### Gateway Address Computation

```python
def _gateway_address(self, gateway_id: str) -> str:
    digest = hashlib.md5(f"{self._instance_token}:{gateway_id}".encode("utf-8")).hexdigest()[:10]
    return f"{self._gateway_addr_prefix}{digest}"
```

**Key point**: Same `gateway_id` → Same address → Same ISY node

### Node Synchronization

```python
# Track active nodes from current API response
active_addresses = {self._gateway_address(gw_id) for gw_id in gateways.keys()}

# Delete nodes not in active set
existing = {address for address in self._get_existing_nodes() ...}
offline = existing - active_addresses
for address in offline:
    self._delete_node(address)
```

**Key point**: Only nodes NOT returned by API are deleted

### Name Update Logic

```python
node = self._get_node(address)
if isinstance(node, SensorPushGatewayNode):
    if node.name != gateway_name:
        node.name = gateway_name
        LOGGER.info("Gateway renamed: %s -> %s", old_name, gateway_name)
```

**Key point**: Updates existing node name if different from API

## Files Created Today

1. **DEVICE_DUPLICATION_ANALYSIS.md** - Detailed scenario analysis
2. **DEBUG_GUIDE.md** - Debugging instructions
3. **NEXT_STEPS.md** - What to do next
4. **DIAGNOSTIC_SUMMARY.md** - This file

## Next Phase

Once you provide the diagnostic logs, we'll know exactly which scenario is happening and can implement the targeted fix.

The enhanced logging will make it crystal clear what's going on with your gateways.
