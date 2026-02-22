"""Network device interaction tools with mock implementations.

Each tool function accepts a device name and optional parameters, returning
a string result. In production, replace the mock returns with actual device
connections (Netmiko, NAPALM, Nornir, etc.).
"""

import logging
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)


def show_config(device: str, section: Optional[str] = None, **kwargs: Any) -> str:
    """Retrieve running configuration from a device.

    Args:
        device: Device hostname or inventory name.
        section: Optional config section filter (e.g., 'interface', 'router bgp').

    Returns:
        Configuration text.
    """
    logger.info("show_config called for device=%s section=%s", device, section)
    section_filter = f" | section {section}" if section else ""
    return (
        f"! Mock configuration for {device}\n"
        f"! Command: show running-config{section_filter}\n"
        f"!\n"
        f"hostname {device}\n"
        f"!\n"
        f"interface Loopback0\n"
        f" ip address 10.255.0.1 255.255.255.255\n"
        f"!\n"
        f"router bgp 65001\n"
        f" bgp router-id 10.255.0.1\n"
        f" neighbor 10.0.0.2 remote-as 65002\n"
        f"!\n"
        f"end\n"
    )


def show_interfaces(device: str, interface: Optional[str] = None, **kwargs: Any) -> str:
    """Retrieve interface status and statistics.

    Args:
        device: Device hostname or inventory name.
        interface: Optional specific interface name.

    Returns:
        Interface status text.
    """
    logger.info("show_interfaces called for device=%s interface=%s", device, interface)
    if interface:
        return (
            f"{interface} is up, line protocol is up\n"
            f"  Hardware is GigabitEthernet, address is aabb.cc00.0100\n"
            f"  Internet address is 10.0.0.1/30\n"
            f"  MTU 1500 bytes, BW 1000000 Kbit/sec\n"
            f"  Input rate 1234 bits/sec, 2 packets/sec\n"
            f"  Output rate 5678 bits/sec, 4 packets/sec\n"
        )
    return (
        "Interface              IP-Address      OK? Method Status Protocol\n"
        "GigabitEthernet0/0     10.0.0.1        YES NVRAM  up     up\n"
        "GigabitEthernet0/1     10.0.1.1        YES NVRAM  up     up\n"
        "Loopback0              10.255.0.1      YES NVRAM  up     up\n"
        "Vlan1                  unassigned      YES NVRAM  admin down down\n"
    )


def show_routes(device: str, protocol: Optional[str] = None, **kwargs: Any) -> str:
    """Retrieve routing table.

    Args:
        device: Device hostname or inventory name.
        protocol: Optional protocol filter (bgp, ospf, static, connected).

    Returns:
        Routing table text.
    """
    logger.info("show_routes called for device=%s protocol=%s", device, protocol)
    header = "Codes: C - connected, S - static, B - BGP, O - OSPF\n\n"
    routes = (
        "C    10.0.0.0/30 is directly connected, GigabitEthernet0/0\n"
        "C    10.0.1.0/30 is directly connected, GigabitEthernet0/1\n"
        "C    10.255.0.1/32 is directly connected, Loopback0\n"
        "B    192.168.0.0/16 [20/0] via 10.0.0.2, 00:15:30\n"
        "O    172.16.0.0/16 [110/20] via 10.0.1.2, 01:22:10, GigabitEthernet0/1\n"
        "S    0.0.0.0/0 [1/0] via 10.0.0.2\n"
    )
    return header + routes


def ping(device: str, target: str, count: int = 5, **kwargs: Any) -> str:
    """Execute a ping from a device to a target.

    Args:
        device: Device hostname or inventory name.
        target: Target IP or hostname.
        count: Number of ping packets.

    Returns:
        Ping result text.
    """
    logger.info("ping called for device=%s target=%s count=%d", device, target, count)
    return (
        f"Type escape sequence to abort.\n"
        f"Sending {count}, 100-byte ICMP Echos to {target}, timeout is 2 seconds:\n"
        f"{'.' * count}\n"
        f"Success rate is 100 percent ({count}/{count}), "
        f"round-trip min/avg/max = 1/2/4 ms\n"
    )


def traceroute(device: str, target: str, **kwargs: Any) -> str:
    """Execute a traceroute from a device to a target.

    Args:
        device: Device hostname or inventory name.
        target: Target IP or hostname.

    Returns:
        Traceroute result text.
    """
    logger.info("traceroute called for device=%s target=%s", device, target)
    return (
        f"Type escape sequence to abort.\n"
        f"Tracing the route to {target}\n"
        f"  1 10.0.0.2 1 msec 1 msec 1 msec\n"
        f"  2 10.1.0.1 2 msec 2 msec 3 msec\n"
        f"  3 {target} 4 msec 3 msec 4 msec\n"
    )


# Map of tool name to (function, description, parameter_schema)
NETWORK_TOOLS: Dict[str, Dict[str, Any]] = {
    "show_config": {
        "function": show_config,
        "description": "Retrieve running configuration from a network device",
        "parameters": {
            "device": {"type": "string", "required": True},
            "section": {"type": "string", "required": False},
        },
    },
    "show_interfaces": {
        "function": show_interfaces,
        "description": "Retrieve interface status and statistics",
        "parameters": {
            "device": {"type": "string", "required": True},
            "interface": {"type": "string", "required": False},
        },
    },
    "show_routes": {
        "function": show_routes,
        "description": "Retrieve routing table from a device",
        "parameters": {
            "device": {"type": "string", "required": True},
            "protocol": {"type": "string", "required": False},
        },
    },
    "ping": {
        "function": ping,
        "description": "Execute a ping from a device to a target address",
        "parameters": {
            "device": {"type": "string", "required": True},
            "target": {"type": "string", "required": True},
            "count": {"type": "integer", "required": False},
        },
    },
    "traceroute": {
        "function": traceroute,
        "description": "Execute a traceroute from a device to a target address",
        "parameters": {
            "device": {"type": "string", "required": True},
            "target": {"type": "string", "required": True},
        },
    },
}
