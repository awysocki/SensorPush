# Understanding Node Persistence vs Device Duplication

## Your Question

> When does eisy delete all the node for a plugin?

## The Answer

**Automatic deletion:** Only when the plugin is REMOVED/UNINSTALLED
**Manual deletion:** When plugin calls `delNode()` during operation

Nodes persist across stop/restart to allow graceful recovery.

---

## Why This Matters for Your Issue

### The Device Duplication Problem Explained

1. **Initial Setup:**
   - You create device "New Gateway 1" in SensorPush
   - Plugin sees it, computes address `hash("New Gateway 1")` = `gXXXXX1`
   - ISY node created at `gXXXXX1`

2. **User Renames in SensorPush:**
   - SensorPush app: "New Gateway 1" → "Laundry Gateway"
   - API now returns key `"Laundry Gateway"` instead of `"New Gateway 1"`
   - Old key `"New Gateway 1"` completely gone from API

3. **Plugin Restart:**
   - Plugin fetches API: gets only `"Laundry Gateway"`
   - Computes address `hash("Laundry Gateway")` = `gXXXXX2`
   - Creates new node at `gXXXXX2`
   - **Should delete old node at `gXXXXX1`** ← This is what's failing

4. **Result (The Bug):**
   - ISY now has BOTH nodes:
     - Old: "New Gateway 1" at `gXXXXX1` (should be deleted)
     - New: "Laundry Gateway" at `gXXXXX2` (should stay)

### Why Manual ISY Deletion Doesn't Help

If you manually delete the old node in ISY:
- Next plugin poll cycle recreates nodes from API
- But only current API data is in memory
- Old node stays deleted (good!)
- BUT you'd have to do this every time you rename (bad!)

**Better solution:** Fix the plugin to delete automatically

---

## How Node Persistence Helps and Hurts

### How It Helps
- Plugin can survive restarts gracefully
- Existing nodes aren't lost when plugin restarts
- ISY can recover node state from database

### How It Hurts (Our Case)
- Nodes from old renames persist in ISY
- Plugin must explicitly delete them
- If deletion fails, you get duplicates
- Node deletion failure isn't obvious (silent failure)

---

## The Solution We Implemented

### What We Did
1. ✅ Identified that node deletion is failing silently
2. ✅ Enhanced error logging in `_delete_node()` method
3. ✅ Now logs success/failure with specific error messages

### What This Gives Us
When you restart and rename a device, you'll see one of these in logs:

**SUCCESS:**
```
Deleted offline child gateway node: gXXXXX1
Node deletion succeeded using method delNode: gXXXXX1
```
→ **Device duplication is FIXED**

**FAILURE:**
```
Failed deleting offline child gateway node: gXXXXX1
Node deletion attempt failed with delNode: gXXXXX1 - error: [specific error]
```
→ **We know exactly why it failed and can implement fix**

**NOT ATTEMPTED:**
```
Processing 2 gateways from API: Office Gateway, Laundry Gateway
(no message about deleting)
```
→ **Old address not in deletion list** (need to investigate)

---

## Why Enhanced Logging Matters

Previous code:
```python
def _delete_node(self, address: str) -> None:
    deleter = getattr(self.poly, "delNode", None)
    if callable(deleter):
        deleter(address)  # ← If this fails, exception is thrown but not caught
        return
    raise RuntimeError("...")
```

**Problem:** Exception thrown but no logging
- Calling code catches it silently
- We don't know what error occurred
- Can't diagnose the problem

New code:
```python
def _delete_node(self, address: str) -> None:
    for method_name in ("delNode", "deleteNode"):
        deleter = getattr(self.poly, method_name, None)
        if callable(deleter):
            try:
                deleter(address)
                LOGGER.debug("Node deletion succeeded using method %s: %s", method_name, address)
                return
            except Exception as e:
                LOGGER.warning("Node deletion attempt failed with %s: %s - error: %s", method_name, address, e)
                continue  # Try next method
    LOGGER.error("No working node deletion method...")
    raise RuntimeError("...")
```

**Solution:** Logs every outcome
- ✅ Success logged
- ❌ Failure logged with specific error
- 🔍 Both `delNode` and `deleteNode` attempted

---

## eisy/ISY Architecture Context

### Plugin Lifecycle Events

| Event | Triggered When | What Happens |
|-------|---|---|
| START | Plugin starts | Plugin initializes |
| POLL | Interval timer | Plugin polls for data |
| STOP | Plugin stopped | Plugin stops normally |
| DELETE | Plugin removed | **All nodes auto-deleted** |

### Node Management

**During normal operation:**
- Plugin owns all nodes it creates
- Plugin must delete nodes it no longer needs
- ISY keeps nodes in database across plugin restarts

**When plugin is removed:**
- eisy automatically deletes ALL plugin nodes
- Complete cleanup
- No manual action needed

**When plugin is restarted:**
- Nodes remain in ISY database
- Plugin can query existing nodes
- Plugin can update/delete as needed

---

## Testing the Fix

### What You Need to Do

1. **Deploy** updated code (already in repo)
2. **Restart** plugin (stop → wait → start)
3. **Rename** a gateway in SensorPush app
4. **Restart** plugin again
5. **Check** ISY - old name should disappear
6. **Check** logs - should show deletion success or specific error
7. **Share** the logs with us

### Expected Results

**If deletion works:**
- Old node disappears from ISY
- Only new name appears
- Logs show "Node deletion succeeded"
- **Issue FIXED**

**If deletion fails:**
- Old node still appears in ISY
- Logs show "Node deletion attempt failed" with error
- We'll see specific error and implement solution
- **Need alternative approach**

---

## Why We're Not Relying on Plugin Removal

**Could we use:** Delete all nodes when plugin is removed?
- Yes, but that only helps when uninstalling
- Doesn't help while plugin is running
- User would have to uninstall/reinstall to fix
- **Poor user experience**

**Better approach:** Fix node deletion during operation
- Automatically cleans up renamed devices
- Works transparently
- User never sees duplicates
- **This is what we're doing**

---

## Summary

| Item | Before Fix | After Fix |
|------|-----------|-----------|
| Node persistence | ✅ Works (by design) | ✅ Still works |
| Manual node deletion | ❌ No feedback | ✅ Logged with details |
| Auto-deletion on rename | ❌ Fails silently | ✅ Now shows why it fails |
| Device duplication after rename | ❌ Happens | ⏳ Testing will tell us if fixed |

The enhanced logging is the diagnostic tool. The logs will tell us if we need to:
- Keep the current deletion method (if it works)
- Use alternative deletion method (if `delNode` doesn't work)
- Implement different approach (if deletion isn't possible)

---

## Key Files

- [EISY_NODE_DELETION_BEHAVIOR.md](./EISY_NODE_DELETION_BEHAVIOR.md) - Full technical details
- [QUICK_ANSWER.txt](./QUICK_ANSWER.txt) - One-page summary
- `nodes/controller.py` lines 321-333 - Enhanced `_delete_node()` method
- [TESTING_AND_VALIDATION.md](./TESTING_AND_VALIDATION.md) - How to test the fix

