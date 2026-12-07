# When Does eisy/ISY Delete All Plugin Nodes?

## Short Answer

**eisy automatically deletes ALL plugin nodes when the plugin is REMOVED/UNINSTALLED.**

It does NOT automatically delete nodes when the plugin is merely stopped or restarted.

---

## The Events

### STOP Event
- **Triggered:** When plugin is stopped or restarted
- **What happens:** 
  - Interface publishes `STOP` event
  - Nodes continue to exist in ISY database
  - Nodes are still visible in ISY admin
  - Plugin should call `polyglot.stop()` to shutdown MQTT communication
  - **No automatic node deletion**

### DELETE Event
- **Triggered:** When plugin is REMOVED/UNINSTALLED from PG3
- **What happens:**
  - Interface publishes `DELETE` event
  - **ALL nodes for the plugin are automatically deleted from ISY**
  - Clean removal from database
  - **This is automatic - plugin doesn't need to do anything**

---

## Practical Implications

### Scenario 1: Normal Plugin Stop/Restart
```
ISY Admin → Plugins → SensorPush → Stop
        ↓
Plugin stops normally
        ↓
All nodes REMAIN in ISY
        ↓
Restart plugin
        ↓
Plugin runs again
```

**Result:** Nodes are persistent across restarts

### Scenario 2: Plugin Removal/Uninstall
```
ISY Admin → Plugins → SensorPush → Configure → Delete
        ↓
Polyglot publishes DELETE event
        ↓
eisy AUTOMATICALLY deletes ALL plugin nodes
        ↓
Plugin data cleared from database
```

**Result:** Complete cleanup of all nodes

### Scenario 3: Manual Node Deletion During Plugin Operation
```
ISY Admin → Plugins → SensorPush → [Gateway Node] → Delete
        ↓
Node deleted manually in ISY
        ↓
Next plugin poll cycle
        ↓
Node is NOT recreated by plugin (it's gone from ISY)
        ↓
Only nodes from API response are created
```

**Result:** Manually deleted nodes stay deleted

---

## Implications for Device Duplication Issue

### Current Behavior (The Problem)
1. User renames "New Gateway 1" → "Laundry Gateway" in SensorPush app
2. Plugin restarts
3. API no longer returns "New Gateway 1"
4. API returns "Laundry Gateway"
5. Plugin should:
   - Compute address for old name: address_1 (not in API anymore)
   - Compute address for new name: address_2 (now in API)
   - Delete address_1 node
   - Create address_2 node
6. **But the deletion code might be failing** (which is what we're investigating)

### Why Manual Deletion Won't Help Here
- If you manually delete the old node in ISY
- Next poll cycle recreates it (old name still in plugin state)
- **This is not a good solution**

---

## Proper Solution for Device Duplication

We need to fix the **automatic deletion code in the plugin**, not rely on manual ISY deletion or plugin removal.

The plugin should:

1. ✅ Track old gateway addresses (nodes in ISY)
2. ✅ Compute new gateway addresses (from API)
3. ✅ Identify addresses not in API (old, renamed, or deleted devices)
4. ✅ **Delete those nodes** ← This is what we're debugging
5. ✅ Create new nodes for devices in API

Currently step 4 is failing silently, which is why we added enhanced error logging.

---

## Why Nodes Persist Across Restarts

This is **intentional ISY/eisy behavior**:

1. **Persistent storage:** ISY database stores all nodes
2. **Plugin restart:** Stops and starts plugin process
3. **Database intact:** Nodes remain in database
4. **Plugin recovery:** Plugin can query existing nodes and resume

This allows plugins to survive restarts gracefully.

---

## udi_interface API Methods

```python
# For a running plugin to manage nodes:
polyglot.addNode(node_object)        # Add a new node to ISY
polyglot.delNode(address)            # Delete specific node by address
polyglot.deleteNode(address)         # Alternative method (tries both)

# For lifecycle events:
polyglot.subscribe(polyglot.STOP, handler)     # Called on stop/restart
polyglot.subscribe(polyglot.DELETE, handler)   # Called on plugin removal
```

---

## Debugging Our Node Deletion Issue

Since nodes persist across restarts, our problem is:

1. ✅ Plugin computes which nodes should be deleted (old addresses)
2. ✅ Plugin calls `delNode()` or `deleteNode()`
3. ❌ **But nodes are NOT actually deleted from ISY**

Possible reasons:

**Option A:** `delNode()` method doesn't work in udi_interface
- Our code should try both `delNode` and `deleteNode`
- If both fail, we need alternative approach

**Option B:** Exception is thrown but caught silently
- Our enhanced logging now catches these exceptions
- Shows specific error message

**Option C:** Method appears to work but ISY doesn't process deletion
- ISY might need special steps to persist node deletion
- Or ISY caching is preventing visible deletion

**Option D:** Old nodes are being created faster than they're deleted
- Plugin creates nodes from API
- Then tries to delete old nodes
- Race condition or timing issue

---

## What the Enhanced Logging Will Show

After deploying the improved `_delete_node()` method:

```python
# Success case:
"Node deletion succeeded using method delNode: gXXXXX1"

# Failure case with specific error:
"Node deletion attempt failed with delNode: gXXXXX1 - error: [specific error from udi_interface]"

# No working method case:
"No working node deletion method available on polyglot interface for gXXXXX1"
```

These logs will tell us **exactly** what's happening.

---

## Next Steps

1. **Deploy** enhanced error logging code
2. **Restart** plugin completely
3. **Rename** a gateway in SensorPush
4. **Restart** plugin again
5. **Check logs** for `Node deletion succeeded` or `Node deletion attempt failed`
6. **Share results** with error messages

The logs will tell us:
- ✅ If deletion works → Issue already fixed
- ❌ If deletion fails → Share the error message, we'll implement fix
- 🔍 If deletion isn't attempted → Share logs, we'll diagnose

---

## Important: This Is NOT an ISY/eisy Bug

The persistent node behavior is a **feature**, not a bug:
- Allows graceful plugin restarts
- Maintains device history and state
- Gives plugins control over their nodes

The proper solution is to:
1. ✅ Identify stale nodes (addresses not in API)
2. ✅ Delete them explicitly in plugin code
3. ✅ Create fresh nodes from current API
4. ✅ Handle errors appropriately

That's exactly what we're doing!

---

## Summary

| Event | What Happens to Nodes |
|-------|----------------------|
| Plugin stops | Nodes remain in ISY |
| Plugin restarts | Nodes remain in ISY |
| Plugin uninstalled | **ALL nodes auto-deleted by eisy** |
| `delNode()` called | Node should be deleted (we're debugging this) |
| Manual ISY deletion | Node deleted (but plugin might recreate) |

The enhanced logging will show us if our `delNode()` calls are working properly.

