# Quick Start - Testing Checklist

## ✅ What Changed

1. **Better error logging for node deletion** - Now shows exactly why deletion fails
2. **Gateway last poll timestamp fix** - Should update with current date (from previous session)

## 🚀 To Test

### Step 1: Restart Plugin (Most Important!)
```
ISY Admin → Plugins → SensorPush
  Stop (wait 10 seconds)
  Start
```

### Step 2: Check Gateway Last Poll (GV0 Driver)
```
ISY Admin → Plugins → SensorPush → [Gateway Node]
Look at GV0 driver value
Expected: Today's date/time
If stuck: This is a problem
```

### Step 3: Test Device Rename
```
1. In SensorPush app:
   - Find a gateway (e.g., "Office Gateway")
   - Rename it (e.g., to "My Office")
   - Confirm the rename

2. In ISY before restarting:
   - Note that old name appears as a node

3. Restart SensorPush plugin (stop → wait → start)

4. In ISY after restart:
   - Expected: Old name GONE, new name appears
   - If old name still there: Device duplication issue not fixed
```

### Step 4: Check Logs (If Something Breaks)
```
ISY Admin → Plugins → SensorPush → View Logs

Look for messages containing:
- "Processing X gateways from API"
- "Deleted offline child gateway node" (should see this if renamed)
- "Failed deleting" (means deletion is broken)
- "Node deletion attempt failed" (shows specific error)
```

## 📊 Test Results

| Test | Expected | Actual | Status |
|------|----------|--------|--------|
| GV0 shows today's date | Yes | | ☐ PASS ☐ FAIL |
| GV0 updates every minute | Yes | | ☐ PASS ☐ FAIL |
| Old name disappears after rename | Yes | | ☐ PASS ☐ FAIL |
| New name appears after rename | Yes | | ☐ PASS ☐ FAIL |
| Sensors still work | Yes | | ☐ PASS ☐ FAIL |
| No error messages in logs | Yes | | ☐ PASS ☐ FAIL |

## 🐛 Troubleshooting

**If GV0 is still stuck:**
- Check logs for: "Failed to set last_poll" or "reportDrivers error"
- If no errors but still stuck, it might be an ISY issue, not plugin issue

**If old name still appears after rename:**
- Check logs for: "Failed deleting" messages
- Share those messages with us - they'll tell us exactly what's wrong
- The improved error logging will show us the specific error from udi_interface

**If you're unsure:**
1. Run: `python pull_gateways.py` (shows what SensorPush API returns)
2. Share the output + plugin logs from restart
3. We can diagnose from there

## 📝 Notes

Write any observations here:
```
[Paste plugin logs or observations]
```

---

**Once all tests pass:** The fixes are complete! Both device duplication and timestamp issues should be resolved.

