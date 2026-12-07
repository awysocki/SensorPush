# Changelog

## Unreleased

- Fix: Gateway last poll timestamp now updates on every poll cycle (not just at startup)
  - If the SensorPush API doesn't provide a lastPoll timestamp, the plugin now uses the current poll time as a fallback
  - Added missing `reportDrivers()` call in gateway's `set_last_poll()` method to ensure timestamps are persisted to ISY
- Fix: Device names now update automatically when renamed in the SensorPush app
  - Applies to both gateways and sensors
  - Prevents stale device names from appearing in ISY after a rename

## 2026.7.53

- Add the cloud-reported latest reading timestamp to each sensor node.

## 2026.7.52

- Add the cloud-reported last-poll timestamp to each gateway node.

## 2026.7.51

- Only updates the driver when the value changes from the previous value.
