# Device Duplication - Root Cause Identified

## Discovery

By pulling the actual SensorPush API response, we've identified the **ROOT CAUSE** of the device duplication issue!

## What the API Returns

```json
{
  "Office Gateway": { "name": "Office Gateway", "id": "0UivgX...", ... },
  "Laundry Gateway": { "name": "Laundry Gateway", "id": "84c7...", ... }
}
```

**Critical finding:** The dictionary KEY is the gateway NAME, not a hidden ID!

## Why Device Duplication Happens

When you rename "New Gateway 1" → "Laundry Gateway":

1. **Before rename:**
   - API key: `"New Gateway 1"`
   - Plugin computes address: `hash("New Gateway 1")` = `gXXXXXX1`
   - ISY node created: "New Gateway 1" at address `gXXXXXX1`

2. **After rename:**
   - API key: `"Laundry Gateway"` (key CHANGED!)
   - Plugin computes address: `hash("Laundry Gateway")` = `gXXXXXX2` (different!)
   - ISY node created: "Laundry Gateway" at address `gXXXXXX2`
   - Old node at `gXXXXXX1` should be deleted

**The problem:** The old ISY node isn't being deleted!

## Why Deletion Might Fail

The plugin code has logic to delete old nodes:
```python
existing_nodes = all nodes in ISY
active_nodes = nodes from current API
to_delete = existing_nodes - active_nodes
for node in to_delete:
    self._delete_node(address)
```

But the deletion can fail if:
1. The `delNode()` or `deleteNode()` method doesn't work right in udi_interface
2. The exception is caught and silently suppressed
3. ISY is caching the node and not deleting it from database

## Improved Error Handling

I've improved the `_delete_node()` method to:
1. **Log success** when deletion works
2. **Log specific error** when deletion fails
3. **Try both methods** (`delNode` and `deleteNode`) with detailed feedback

This will tell us exactly why deletion isn't working.

## Two Fields in Gateway Data

Notice the gateway data has TWO identifiers:

1. **Dictionary key (gateway name):**
   - "Office Gateway"
   - "Laundry Gateway"
   - **Changes when renamed** ← This is what causes duplication

2. **id field inside the data:**
   - Office: `"0UivgX3vFEg7uV8PN9eslTKM5NFF9m/GZIWftF0Ycbk="`
   - Laundry: `"84c7bb75876c"`
   - Might be stable or might change

The plugin currently uses the dictionary key (gateway name) for identification. This is correct but means renamed devices get new addresses.

## What You Should Do Next

### Step 1: Deploy Updated Code
The latest code has better error logging for node deletion. Deploy it.

### Step 2: Restart Plugin Completely
Stop → wait 10 seconds → start

### Step 3: Check Logs
Look for one of these patterns:

**If deletion is working:**
```
Processing 2 gateways from API: Office Gateway, Laundry Gateway
Deleting 1 gateways not in current API response: gXXXXXX
Deleted offline child gateway node: gXXXXXX
Node deletion succeeded using method delNode: gXXXXXX
```

**If deletion is failing:**
```
Processing 2 gateways from API: Office Gateway, Laundry Gateway
Deleting 1 gateways not in current API response: gXXXXXX
Failed deleting offline child gateway node: gXXXXXX
Node deletion attempt failed with delNode: gXXXXXX - error: [specific error]
No working node deletion method available...
```

### Step 4: Report Results
Share the logs showing whether deletion is working or failing.

## Expected Behavior After Fix

Once the deletion code works properly:

1. **Initial setup with "New Gateway 1":**
   - Creates ISY node at address `gXXXXXX1`

2. **After rename to "Laundry Gateway":**
   - Detects old name "New Gateway 1" no longer in API
   - Deletes node at address `gXXXXXX1`
   - Creates new node at address `gXXXXXX2`
   - Only "Laundry Gateway" appears in ISY

## Why This Didn't Happen With Sensors

The sensor name update code works because:
- Sensors might not change IDs when renamed (we don't know)
- Or sensor deletion works differently
- Or you haven't renamed any sensors

The gateway issue is specific to how SensorPush handles gateway renames in their API.

## Solution Options

Based on what the logs show:

**If deletion fails:** 
- Might need to use different udi_interface API
- Or implement a custom delete mechanism
- Or require manual cleanup in ISY

**If deletion works:**
- Issue is already fixed
- Just need to verify in ISY admin

**If deletion works but ISY still shows old node:**
- ISY is caching the node
- Need to refresh ISY admin or restart ISY

