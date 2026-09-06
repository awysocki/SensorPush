from __future__ import annotations

from typing import Any

from udi_interface import Node


class SensorPushSensorNode(Node):
    id = "sensor"

    drivers = [
        {"driver": "ST", "value": 0, "uom": 25},
        {"driver": "GV0", "value": 0, "uom": 17},
        {"driver": "GV1", "value": 0, "uom": 22},
        {"driver": "GV2", "value": 0, "uom": 72},
        {"driver": "GV3", "value": 0, "uom": 17},
        {"driver": "GV4", "value": 0, "uom": 56},
        {"driver": "GV5", "value": 0, "uom": 56},
        {"driver": "GV6", "value": 0, "uom": 56},
        {"driver": "GV7", "value": 0, "uom": 17},
        {"driver": "GV8", "value": 0, "uom": 25},
        {"driver": "GV9", "value": 0, "uom": 151},
    ]

    commands = {}

    def __init__(self, polyglot: Any, address: str, name: str, primary: str) -> None:
        super().__init__(polyglot, primary, address, name)
        self._driver_values = {spec["driver"]: spec.get("value", 0) for spec in self.drivers}

    def _set_driver_if_changed(self, driver: str, value: int | float) -> bool:
        previous_value = self._driver_values.get(driver, 0)
        if previous_value == value:
            return False
        self.setDriver(driver, value)
        self._driver_values[driver] = value
        return True

    def set_metrics(
        self,
        *,
        connected: bool,
        temperature_f: float | None,
        humidity_pct: float | None,
        battery_v: float | None,
        dew_point_f: float | None,
        vpd_kpa: float | None,
        signal_dbm: float | None,
        barometric: float | None,
        heat_index_f: float | None,
        sensor_type_index: int,
        last_cloud_update_epoch: int | None,
    ) -> None:
        has_changes = self._set_driver_if_changed("ST", 1 if connected else 0)

        if temperature_f is not None:
            has_changes = self._set_driver_if_changed("GV0", round(float(temperature_f), 1)) or has_changes
        if humidity_pct is not None:
            has_changes = self._set_driver_if_changed("GV1", round(float(humidity_pct), 1)) or has_changes
        if battery_v is not None:
            has_changes = self._set_driver_if_changed("GV2", round(float(battery_v), 3)) or has_changes
        if dew_point_f is not None:
            has_changes = self._set_driver_if_changed("GV3", round(float(dew_point_f), 1)) or has_changes
        if vpd_kpa is not None:
            has_changes = self._set_driver_if_changed("GV4", round(float(vpd_kpa), 2)) or has_changes
        if signal_dbm is not None:
            has_changes = self._set_driver_if_changed("GV5", round(float(signal_dbm))) or has_changes
        if barometric is not None:
            has_changes = self._set_driver_if_changed("GV6", round(float(barometric), 2)) or has_changes
        if heat_index_f is not None:
            has_changes = self._set_driver_if_changed("GV7", round(float(heat_index_f), 1)) or has_changes
        has_changes = self._set_driver_if_changed("GV8", int(sensor_type_index)) or has_changes
        if last_cloud_update_epoch is not None:
            has_changes = self._set_driver_if_changed("GV9", last_cloud_update_epoch) or has_changes

        if has_changes:
            self.reportDrivers()
