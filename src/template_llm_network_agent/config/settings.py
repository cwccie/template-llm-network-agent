"""Pydantic settings model for the network agent."""

import logging
import os
from typing import Dict, List, Optional

from pydantic import BaseModel, Field

from template_llm_network_agent.config.defaults import DEFAULT_SETTINGS

logger = logging.getLogger(__name__)


class ChangeWindowSettings(BaseModel):
    """Change window configuration."""

    enabled: bool = False
    start_hour: int = Field(default=22, ge=0, le=23)
    end_hour: int = Field(default=6, ge=0, le=23)
    timezone: str = "UTC"


class AgentSettings(BaseModel):
    """Top-level agent configuration with environment variable overrides."""

    llm_provider: str = Field(default=DEFAULT_SETTINGS["llm_provider"])
    llm_model: str = Field(default=DEFAULT_SETTINGS["llm_model"])
    llm_temperature: float = Field(default=DEFAULT_SETTINGS["llm_temperature"], ge=0.0, le=2.0)
    max_iterations: int = Field(default=DEFAULT_SETTINGS["max_iterations"], ge=1, le=100)
    tool_timeout: int = Field(default=DEFAULT_SETTINGS["tool_timeout"], ge=1, le=300)
    guardrail_mode: str = Field(default=DEFAULT_SETTINGS["guardrail_mode"])
    inventory_path: str = Field(default=DEFAULT_SETTINGS["inventory_path"])
    blocked_commands: List[str] = Field(
        default_factory=lambda: list(DEFAULT_SETTINGS["blocked_commands"])
    )
    authorized_devices: List[str] = Field(default_factory=list)
    change_window: ChangeWindowSettings = Field(default_factory=ChangeWindowSettings)

    @classmethod
    def from_env(cls) -> "AgentSettings":
        """Load settings from environment variables with AGENT_ prefix."""
        overrides: Dict[str, object] = {}
        env_map = {
            "AGENT_LLM_PROVIDER": "llm_provider",
            "AGENT_LLM_MODEL": "llm_model",
            "AGENT_LLM_TEMPERATURE": "llm_temperature",
            "AGENT_MAX_ITERATIONS": "max_iterations",
            "AGENT_TOOL_TIMEOUT": "tool_timeout",
            "AGENT_GUARDRAIL_MODE": "guardrail_mode",
            "AGENT_INVENTORY_PATH": "inventory_path",
        }
        for env_key, field_name in env_map.items():
            value = os.environ.get(env_key)
            if value is not None:
                if field_name == "llm_temperature":
                    overrides[field_name] = float(value)
                elif field_name in ("max_iterations", "tool_timeout"):
                    overrides[field_name] = int(value)
                else:
                    overrides[field_name] = value
        return cls(**overrides)

    @classmethod
    def from_dict(cls, data: Dict[str, object]) -> "AgentSettings":
        """Load settings from a dictionary (parsed YAML/JSON)."""
        flat: Dict[str, object] = {}
        llm = data.get("llm", {})
        if isinstance(llm, dict):
            if "provider" in llm:
                flat["llm_provider"] = llm["provider"]
            if "model" in llm:
                flat["llm_model"] = llm["model"]
            if "temperature" in llm:
                flat["llm_temperature"] = llm["temperature"]

        agent = data.get("agent", {})
        if isinstance(agent, dict):
            if "max_iterations" in agent:
                flat["max_iterations"] = agent["max_iterations"]
            if "tool_timeout" in agent:
                flat["tool_timeout"] = agent["tool_timeout"]

        guardrails = data.get("guardrails", {})
        if isinstance(guardrails, dict):
            if "mode" in guardrails:
                flat["guardrail_mode"] = guardrails["mode"]
            if "blocked_commands" in guardrails:
                flat["blocked_commands"] = guardrails["blocked_commands"]

        inventory = data.get("inventory", {})
        if isinstance(inventory, dict):
            if "path" in inventory:
                flat["inventory_path"] = inventory["path"]

        return cls(**flat)

    def validate_settings(self) -> Optional[str]:
        """Return an error message if settings are invalid, or None if valid."""
        valid_providers = {"openai", "anthropic", "google", "ollama", "local"}
        if self.llm_provider not in valid_providers:
            return f"Unknown LLM provider: {self.llm_provider}. Valid: {valid_providers}"
        valid_modes = {"enforce", "warn", "disable"}
        if self.guardrail_mode not in valid_modes:
            return f"Unknown guardrail mode: {self.guardrail_mode}. Valid: {valid_modes}"
        return None
