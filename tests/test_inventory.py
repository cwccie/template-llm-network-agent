"""Tests for device inventory management."""

import pytest

from template_llm_network_agent.inventory.devices import Device, DeviceRegistry
from template_llm_network_agent.inventory.loader import load_inventory


class TestDevice:
    def test_device_creation(self):
        device = Device(name="rtr-01", hostname="10.0.1.1", platform="cisco_ios")
        assert device.name == "rtr-01"
        assert device.hostname == "10.0.1.1"
        assert device.platform == "cisco_ios"
        assert device.groups == []

    def test_device_with_groups(self):
        device = Device(
            name="sw-01", hostname="10.0.2.1", platform="cisco_nxos",
            groups=["core", "dc1"],
        )
        assert "core" in device.groups
        assert "dc1" in device.groups

    def test_device_empty_name_raises(self):
        with pytest.raises(ValueError):
            Device(name="", hostname="10.0.1.1", platform="ios")

    def test_device_empty_hostname_raises(self):
        with pytest.raises(ValueError):
            Device(name="rtr-01", hostname="", platform="ios")

    def test_device_empty_platform_raises(self):
        with pytest.raises(ValueError):
            Device(name="rtr-01", hostname="10.0.1.1", platform="")


class TestDeviceRegistry:
    def test_add_and_get(self):
        registry = DeviceRegistry()
        device = Device(name="rtr-01", hostname="10.0.1.1", platform="ios")
        registry.add(device)
        assert registry.get("rtr-01") is device

    def test_get_nonexistent(self):
        registry = DeviceRegistry()
        assert registry.get("nope") is None

    def test_list_devices_sorted(self):
        registry = DeviceRegistry()
        registry.add(Device(name="sw-01", hostname="10.0.2.1", platform="nxos"))
        registry.add(Device(name="rtr-01", hostname="10.0.1.1", platform="ios"))
        devices = registry.list_devices()
        assert devices[0].name == "rtr-01"
        assert devices[1].name == "sw-01"

    def test_filter_by_group(self):
        registry = DeviceRegistry()
        registry.add(Device(name="rtr-01", hostname="10.0.1.1", platform="ios",
                            groups=["edge"]))
        registry.add(Device(name="sw-01", hostname="10.0.2.1", platform="nxos",
                            groups=["core"]))
        edge = registry.filter_by_group("edge")
        assert len(edge) == 1
        assert edge[0].name == "rtr-01"

    def test_filter_by_platform(self):
        registry = DeviceRegistry()
        registry.add(Device(name="rtr-01", hostname="10.0.1.1", platform="ios"))
        registry.add(Device(name="sw-01", hostname="10.0.2.1", platform="nxos"))
        ios = registry.filter_by_platform("ios")
        assert len(ios) == 1

    def test_count(self):
        registry = DeviceRegistry()
        assert registry.count == 0
        registry.add(Device(name="rtr-01", hostname="10.0.1.1", platform="ios"))
        assert registry.count == 1

    def test_device_names(self):
        registry = DeviceRegistry()
        registry.add(Device(name="sw-01", hostname="10.0.2.1", platform="nxos"))
        registry.add(Device(name="rtr-01", hostname="10.0.1.1", platform="ios"))
        names = registry.device_names()
        assert names == ["rtr-01", "sw-01"]


class TestInventoryLoader:
    def test_load_from_dict(self):
        data = {
            "devices": {
                "rtr-edge-01": {
                    "hostname": "10.0.1.1",
                    "platform": "cisco_ios",
                    "groups": ["edge-routers"],
                },
                "sw-core-01": {
                    "hostname": "10.0.2.1",
                    "platform": "cisco_nxos",
                    "groups": ["core-switches"],
                    "connection_options": {"netconf": {"port": 830}},
                },
            }
        }
        registry = load_inventory(data)
        assert registry.count == 2
        device = registry.get("rtr-edge-01")
        assert device is not None
        assert device.hostname == "10.0.1.1"

    def test_load_empty_inventory(self):
        data = {"devices": {}}
        registry = load_inventory(data)
        assert registry.count == 0

    def test_load_missing_file_raises(self):
        with pytest.raises(FileNotFoundError):
            load_inventory("/nonexistent/path/inventory.yaml")

    def test_load_invalid_format_raises(self):
        # Pass a list (not a dict) to trigger ValueError
        with pytest.raises(ValueError, match="YAML mapping"):
            load_inventory([1, 2, 3])  # type: ignore

    def test_load_invalid_devices_key_raises(self):
        # devices key is a list instead of mapping
        with pytest.raises(ValueError, match="must be a mapping"):
            load_inventory({"devices": [1, 2, 3]})

    def test_load_skips_invalid_devices(self):
        data = {
            "devices": {
                "good-device": {
                    "hostname": "10.0.1.1",
                    "platform": "ios",
                },
                "bad-device": {
                    "hostname": "",
                    "platform": "ios",
                },
            }
        }
        registry = load_inventory(data)
        assert registry.count == 1
        assert registry.get("good-device") is not None
