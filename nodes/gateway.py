from __future__ import annotations

from typing import Any

from udi_interface import Node


class SensorPushGatewayNode(Node):
    id = "sp_gateway"

    drivers = [
        {"driver": "ST", "value": 0, "uom": 25},
        {"driver": "GV0", "value": 0, "uom": 151},
    ]

    commands = {}

    def __init__(self, polyglot: Any, address: str, name: str, primary: str) -> None:
        super().__init__(polyglot, primary, address, name)
        self._online_state = self.drivers[0].get("value", 0)

    def set_status(self, online: bool, paired: bool) -> None:
        # ST values: 0=Disconnected, 1=Connected, 2=Not Paired.
        next_state = 2 if not paired else (1 if online else 0)
        if self._online_state == next_state:
            return
        self.setDriver("ST", next_state)
        self._online_state = next_state
        self.reportDrivers()

    def set_last_poll(self, epoch_seconds: int) -> None:
        self.setDriver("GV0", epoch_seconds)
        self.reportDrivers()