"""Default configuration values for the network agent."""

from typing import Any, Dict

DEFAULT_SETTINGS: Dict[str, Any] = {
    "llm_provider": "openai",
    "llm_model": "gpt-4",
    "llm_temperature": 0.0,
    "max_iterations": 10,
    "tool_timeout": 30,
    "guardrail_mode": "enforce",
    "inventory_path": "inventory.yaml",
    "blocked_commands": [
        "reload",
        "write erase",
        "erase startup-config",
        "debug all",
        "format",
        "delete /force",
    ],
    "authorized_devices": [],
    "change_window": {
        "enabled": False,
        "start_hour": 22,
        "end_hour": 6,
        "timezone": "UTC",
    },
}
