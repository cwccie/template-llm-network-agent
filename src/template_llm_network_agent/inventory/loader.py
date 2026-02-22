"""YAML inventory loader (Nornir-compatible format)."""

import logging
from pathlib import Path
from typing import Union

import yaml

from template_llm_network_agent.inventory.devices import Device, DeviceRegistry

logger = logging.getLogger(__name__)


def load_inventory(source: Union[str, Path, dict, list]) -> DeviceRegistry:
    """Load device inventory from a YAML file path or a pre-parsed dictionary.

    Expected YAML structure (Nornir-compatible):

        devices:
          rtr-edge-01:
            hostname: 10.0.1.1
            platform: cisco_ios
            groups:
              - edge-routers
            connection_options:
              netconf:
                port: 830
            data:
              site: dc1

    Args:
        source: Path to a YAML file, or a dictionary already parsed.

    Returns:
        DeviceRegistry populated with the inventory.

    Raises:
        FileNotFoundError: If the YAML file does not exist.
        ValueError: If the inventory format is invalid.
    """
    if isinstance(source, dict):
        data = source
    elif isinstance(source, (str, Path)):
        path = Path(source)
        if not path.exists():
            raise FileNotFoundError(f"Inventory file not found: {path}")
        with open(path, "r") as fh:
            data = yaml.safe_load(fh)
    else:
        raise ValueError(
            f"Inventory must be a YAML mapping at the top level, got {type(source).__name__}"
        )

    if not isinstance(data, dict):
        raise ValueError("Inventory must be a YAML mapping at the top level")

    devices_section = data.get("devices", {})
    if not isinstance(devices_section, dict):
        raise ValueError("'devices' key must be a mapping")

    registry = DeviceRegistry()
    for name, attrs in devices_section.items():
        if not isinstance(attrs, dict):
            logger.warning("Skipping device %s: attributes must be a mapping", name)
            continue
        try:
            device = Device(
                name=str(name),
                hostname=attrs.get("hostname", ""),
                platform=attrs.get("platform", ""),
                groups=attrs.get("groups", []),
                connection_options=attrs.get("connection_options", {}),
                data=attrs.get("data", {}),
            )
            registry.add(device)
        except ValueError as exc:
            logger.warning("Skipping device %s: %s", name, exc)

    logger.info("Loaded %d devices from inventory", registry.count)
    return registry
