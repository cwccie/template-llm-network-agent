"""Device registry for network inventory."""

import logging
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


@dataclass
class Device:
    """Represents a network device in the inventory."""

    name: str
    hostname: str
    platform: str
    groups: List[str] = field(default_factory=list)
    connection_options: Dict[str, Any] = field(default_factory=dict)
    data: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.name:
            raise ValueError("Device name cannot be empty")
        if not self.hostname:
            raise ValueError(f"Device {self.name}: hostname cannot be empty")
        if not self.platform:
            raise ValueError(f"Device {self.name}: platform cannot be empty")


class DeviceRegistry:
    """Registry of network devices loaded from inventory."""

    def __init__(self) -> None:
        self._devices: Dict[str, Device] = {}

    def add(self, device: Device) -> None:
        """Add a device to the registry."""
        if device.name in self._devices:
            logger.warning("Overwriting existing device: %s", device.name)
        self._devices[device.name] = device
        logger.debug("Registered device: %s (%s)", device.name, device.platform)

    def get(self, name: str) -> Optional[Device]:
        """Get a device by name."""
        return self._devices.get(name)

    def list_devices(self) -> List[Device]:
        """Return all devices sorted by name."""
        return sorted(self._devices.values(), key=lambda d: d.name)

    def filter_by_group(self, group: str) -> List[Device]:
        """Return devices belonging to a specific group."""
        return [d for d in self._devices.values() if group in d.groups]

    def filter_by_platform(self, platform: str) -> List[Device]:
        """Return devices matching a specific platform."""
        return [d for d in self._devices.values() if d.platform == platform]

    @property
    def count(self) -> int:
        """Return the number of registered devices."""
        return len(self._devices)

    def device_names(self) -> List[str]:
        """Return sorted list of device names."""
        return sorted(self._devices.keys())
