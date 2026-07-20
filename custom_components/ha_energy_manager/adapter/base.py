"""Abstract Adapter protocol.

All adapter implementations must satisfy this protocol.  The Decision
Engine and Rule Engine depend exclusively on this interface; they never
interact with Home Assistant entities directly.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from custom_components.ha_energy_manager.models.sensor_data import SensorData


@runtime_checkable
class AdapterProtocol(Protocol):
    """Protocol for sensor data adapters.

    An adapter reads raw entity values from the underlying data source
    (Home Assistant states, MQTT, Modbus, …) and normalises them into a
    ``SensorData`` object.

    Adapters must not contain any optimisation logic.
    Adapters must not issue any device commands.
    """

    async def read_sensor_data(self) -> SensorData:
        """Read all configured sensors and return normalised sensor data.

        Returns:
            ``SensorData`` with the current snapshot of all devices.
            Unavailable or stale readings are indicated via
            ``SensorData.stale_fields``.
        """
        ...
