# Answer: When Does eisy Delete All Plugin Nodes?

## Direct Answer

**eisy automatically deletes ALL plugin nodes ONLY when the plugin is REMOVED/UNINSTALLED.**

It does NOT automatically delete nodes when the plugin is stopped or restarted.

---

## The Events (From Official udi_interface Documentation)

### STOP Event
- **Triggered:** Plugin stops or restarts
- **Automatic deletion:** ❌ NO
- **What happens:** 
  - Interface publishes `STOP` event
  - Plugin should gracefully shutdown
  - Nodes remain in ISY database
  - Nodes visible in ISY admin
- **Example:** 
  ```
  ISY → Plugins → SensorPush → Stop
  Result: Plugin stops, all nodes stay
  ```

### DELETE Event  
- **Triggered:** Plugin is REMOVED/UNINSTALLED from PG3
- **Automatic deletion:** ✅ YES (all nodes)
- **What happens:**
  - Polyglot core sends delete message
  - Interface publishes `DELETE` event
  - **eisy automatically deletes ALL nodes for the plugin**
  - Complete cleanup from database
- **Example:**
  ```
  ISY → Plugins → SensorPush → Configure → Delete
  Result: Plugin removed, ALL nodes auto-deleted by eisy
  ```

---

## Why This Design?

**Persistent nodes allow graceful recovery:**
- Plugin can restart without losing state
- Nodes available immediately after restart
- ISY keeps node history and drivers intact
- Plugin doesn't need to recreate everything

---

## Implications for Your Device Duplication Issue

This design has a consequence:

**When a device is renamed:**
1. Old name disappears from API
2. New name appears in API  
3. Plugin gets new API data
4. **Plugin must MANUALLY delete the old node**
5. eisy won't do it automatically (nodes persist across restarts)

**Current problem:**
- Manual deletion code exists in plugin
- But deletion is failing silently
- Old node stays in ISY
- Result: Device duplication

**Our solution:**
- Enhanced error logging to show IF deletion works
- Logs will tell us why it fails (if it does)
- Then we can implement appropriate fix

---

## Practical Timeline

```
Timeline: Device Rename
======================

Time 1: Initial State
  API has: "New Gateway 1"
  ISY has: Node at address_1 (name: "New Gateway 1")
  
Time 2: User Renames in SensorPush
  SensorPush app: "New Gateway 1" → "Laundry Gateway"
  API now has: "Laundry Gateway" (old key gone)
  ISY still has: Node at address_1 (outdated)

Time 3: Plugin Stops
  ISY nodes: Remain in database (designed behavior)
  
Time 4: Plugin Restarts
  API has: "Laundry Gateway"
  ISY still has: Old node at address_1
  
Time 5: Plugin Syncs Nodes
  Sees API: "Laundry Gateway" → address_2
  Sees ISY has: address_1 (not in API anymore)
  Tries to delete: address_1 ← This is where we're debugging
  Creates new: address_2
  
Time 6: Expected Result
  ISY should have: Only "Laundry Gateway" at address_2
  
Time 6b: Actual Result (Bug)
  ISY has BOTH: 
    - "New Gateway 1" at address_1 (old, should be deleted)
    - "Laundry Gateway" at address_2 (new)
```

---

## Why We Can't Use Plugin Removal for Cleanup

**Could we:** Delete all nodes when plugin is uninstalled, then reinstall?
- ✅ That would work
- ❌ But requires user to uninstall/reinstall plugin
- ❌ Loses all configuration and state
- ❌ Not a good user experience

**Better approach:** Fix automatic cleanup during normal operation
- ✅ Transparent to user
- ✅ Works during normal plugin runtime
- ✅ No need to reinstall
- ✅ Proper solution

That's what we're debugging!

---

## What Manual ISY Deletion Does

If you manually delete an old node in ISY:
```
ISY Admin → Plugins → SensorPush → [Old Node] → Delete
     ↓
Node deleted from ISY
     ↓
Next plugin poll cycle
     ↓
Plugin doesn't recreate it (it's gone from API)
     ↓
Result: Manual deletion works
```

But this doesn't fix the problem:
- You'd have to manually delete after every rename
- Our plugin code should handle it automatically
- That's the proper solution

---

## udi_interface API for Node Management

```python
# Adding nodes
polyglot.addNode(node_object)        # Create node in ISY

# Deleting nodes (what we're debugging)
polyglot.delNode(address)            # Method 1: delete by address
polyglot.deleteNode(address)         # Method 2: alternative method

# Lifecycle events
polyglot.subscribe(polyglot.STOP, handler)     # Stop event
polyglot.subscribe(polyglot.DELETE, handler)   # Delete event
```

The plugin must call `delNode()` or `deleteNode()` explicitly.
eisy does NOT delete nodes automatically except on plugin removal.

---

## The Enhanced Logging We Added

**Previous code:** Deleted nodes silently, no feedback
```python
def _delete_node(self, address: str) -> None:
    deleter = getattr(self.poly, "delNode", None)
    if callable(deleter):
        deleter(address)  # If fails, exception thrown but not logged
        return
```

**New code:** Shows exactly what happens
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
                continue
    LOGGER.error("No working node deletion method available on polyglot interface for %s", address)
    raise RuntimeError("...")
```

**Result:** We'll see one of these in logs:
- ✅ "Node deletion succeeded using method delNode: gXXXXX"
- ❌ "Node deletion attempt failed with delNode: gXXXXX - error: [specific error]"
- 🔍 Both methods tried, specific error shown

This tells us whether the fix works or what needs to be changed.

---

## Key Insight for Your Issue

The node persistence behavior is **intentional and correct**.
The problem is not ISY/eisy, it's that **our deletion code isn't working**.

That's what the enhanced logging will reveal!

---

## Summary Table

| Scenario | Nodes Auto-Deleted | Plugin Must Delete |
|----------|---|---|
| Plugin stops | No | N/A (nodes stay) |
| Plugin restarts | No | N/A (nodes stay) |
| Device renamed | No | ✅ Yes (this is the issue) |
| Plugin uninstalled | Yes | No (eisy does it) |
| Node manually deleted in ISY | Yes | N/A |

---

## What This Means for Your Testing

When you test the fix:

1. **Restart plugin** (stops and starts)
   - Nodes remain (expected)
   
2. **Rename gateway** in SensorPush
   - API changes (old key gone, new key added)
   
3. **Restart plugin** again
   - Should delete old node
   - Should create new node
   - **Check logs for deletion messages**

4. **Check ISY**
   - Should see only new name
   - Should NOT see old name
   - If old name still there, deletion failed

5. **Share logs** showing:
   - "Node deletion succeeded" → Fix works ✅
   - "Node deletion attempt failed" → Need alternative solution ❌

---

## Related Documentation

For more details on specific topics:

- **Why duplication happens:** [ROOT_CAUSE_IDENTIFIED.md](./ROOT_CAUSE_IDENTIFIED.md)
- **How to test:** [TESTING_AND_VALIDATION.md](./TESTING_AND_VALIDATION.md)
- **Full explanation:** [NODE_PERSISTENCE_EXPLAINED.md](./NODE_PERSISTENCE_EXPLAINED.md)
- **Code changes:** [LATEST_CHANGES.md](./LATEST_CHANGES.md)

---

## Conclusion

**To answer your question directly:**

> When does eisy delete all the node for a plugin?

**Answer:**  
Only when the plugin is REMOVED/UNINSTALLED. 

Nodes persist across stops and restarts by design.

**For your device duplication issue:**  
The plugin must manually delete old nodes using `delNode()`. We've added enhanced logging to show if that's working. Run the test, check the logs, and share the results. The logs will tell us everything!

